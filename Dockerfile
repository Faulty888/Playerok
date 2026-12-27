FROM node:24-alpine
WORKDIR /app
ENV NODE_ENV=production DATA_DIR=/data

COPY PMarket_Telegram_v3_5_OneHTML.zip /tmp/app.zip
RUN apk add --no-cache unzip && unzip /tmp/app.zip -d /app

EXPOSE 8080
CMD ["node", "server.js"]
