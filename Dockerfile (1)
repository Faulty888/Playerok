FROM python:3.12-slim
WORKDIR /app
COPY index.html server.py ./
ENV DB_FILE=/data/db.json PYTHONUNBUFFERED=1
RUN mkdir -p /data
CMD ["python", "server.py"]
