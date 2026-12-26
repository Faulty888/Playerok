import os, json, hmac, hashlib, time, threading, uuid
from urllib.parse import parse_qsl
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

TOKEN = os.environ["BOT_TOKEN"]
ADMINS = {x.strip() for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip()}
DB = os.environ.get("DB_FILE", "db.json")
HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = threading.Lock()
db = json.load(open(DB, encoding="utf-8")) if os.path.exists(DB) else {"users": {}, "lots": {}, "orders": {}, "log": []}

def auth(init):
    d = dict(parse_qsl(init)); sign = d.pop("hash", "")
    check = "\n".join(f"{k}={d[k]}" for k in sorted(d))
    key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    good = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good, sign) or time.time() - int(d.get("auth_date", 0)) > 86400:
        raise PermissionError("Откройте приложение заново из Telegram")
    return json.loads(d["user"])

def need(ok, msg):
    if not ok: raise ValueError(msg)

def act(path, me, b):
    uid = str(me["id"])
    u = db["users"].setdefault(uid, {"id": uid, "balance": 0})
    u.update(name=(me.get("first_name", "") + " " + me.get("last_name", "")).strip(),
             username=me.get("username", ""), photo=me.get("photo_url", ""))
    if path == "/api/lot":
        lid = str(b["id"])[:60]; old = db["lots"].get(lid); price = int(b["price"])
        need(not old or old["owner"] == uid, "Это чужой лот")
        need(not (old and old.get("sold")), "Лот уже продан")
        need(0 < price <= 100000 and str(b["title"]).strip(), "Проверьте название и цену")
        lot = {k: str(b.get(k, ""))[:2000] for k in ("game", "cat", "title", "description", "delivery")}
        photo = str(b.get("photo", ""))
        lot.update(id=lid, owner=uid, price=price, active=bool(b.get("active", True)),
                   photo=photo if photo.startswith("data:image/") and len(photo) < 2_000_000 else "",
                   createdAt=old["createdAt"] if old else int(time.time() * 1000))
        db["lots"][lid] = lot
    elif path == "/api/buy":
        l = db["lots"].get(b["id"])
        need(l and l["active"], "Лот недоступен")
        need(l["owner"] != uid, "Нельзя купить свой лот")
        need(u["balance"] >= l["price"], "Недостаточно средств")
        u["balance"] -= l["price"]; l["active"] = False; l["sold"] = True
        oid = uuid.uuid4().hex[:10]
        db["orders"][oid] = {"id": oid, "title": l["title"], "price": l["price"], "buyer": uid,
                             "seller": l["owner"], "status": "waiting", "messages": []}
    elif path in ("/api/step", "/api/msg"):
        o = db["orders"].get(b["id"])
        need(o and uid in (o["buyer"], o["seller"]), "Заказ не найден")
        if path == "/api/msg":
            text = str(b.get("text", "")).strip()[:1000]
            need(text and len(o["messages"]) < 200, "Сообщение не отправлено")
            o["messages"].append({"from": uid, "text": text})
        elif uid == o["seller"] and o["status"] == "waiting":
            o["status"] = "sent"
        elif uid == o["buyer"] and o["status"] == "sent":
            o["status"] = "done"; db["users"][o["seller"]]["balance"] += o["price"]
        else:
            need(False, "Сейчас это действие недоступно")
    elif path == "/api/balance":
        need(uid in ADMINS, "Только для админа")
        t = db["users"].get(str(b["user"])); n = int(b["amount"])
        need(t and 0 < abs(n) <= 1_000_000 and t["balance"] + n >= 0, "Проверьте пользователя и сумму")
        t["balance"] += n
        db["log"].append({"admin": uid, "user": t["id"], "amount": n, "time": int(time.time())})
    else:
        need(path == "/api/state", "Неизвестный запрос")
    admin = uid in ADMINS
    pub = lambda x: {k: db["users"][x][k] for k in ("id", "name", "username", "photo")}
    return {"me": {**u, "admin": admin},
            "lots": [{**l, "seller": pub(l["owner"])} for l in db["lots"].values() if l["active"] or l["owner"] == uid],
            "orders": [{**o, "buyerUser": pub(o["buyer"]), "sellerUser": pub(o["seller"])}
                       for o in db["orders"].values() if uid in (o["buyer"], o["seller"])],
            "users": list(db["users"].values()) if admin else []}

class H(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"):
            return self.send(404, b"{}")
        self.send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html")

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0)); need(0 <= n < 3_000_000, "Слишком большой запрос")
            body = json.loads(self.rfile.read(n) or b"{}")
            me = auth(self.headers.get("X-Init-Data", ""))
            with LOCK:
                res = act(self.path, me, body)
                with open(DB + ".tmp", "w", encoding="utf-8") as f: json.dump(db, f, ensure_ascii=False)
                os.replace(DB + ".tmp", DB)
                out = json.dumps(res, ensure_ascii=False).encode()
            self.send(200, out)
        except (ValueError, KeyError, TypeError, PermissionError) as e:
            self.send(400, json.dumps({"error": str(e)}, ensure_ascii=False).encode())

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8080))), H).serve_forever()
