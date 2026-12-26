FROM python:3.12-slim
WORKDIR /app
COPY GamePort_Railway_Test.tar.gz /tmp/gameport-source.tar.gz
RUN tar -xzf /tmp/gameport-source.tar.gz -C /app && rm /tmp/gameport-source.tar.gz && python -m pip install --no-cache-dir "gunicorn>=23,<25"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["gunicorn","-c","gunicorn.conf.py","timeweb_app:application"]
