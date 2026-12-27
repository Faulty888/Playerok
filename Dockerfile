FROM node:24-alpine
WORKDIR /app

RUN apk add --no-cache unzip
COPY PMarket_Telegram_v3_6_2_Commission.zip /tmp/app.zip
RUN unzip /tmp/app.zip -d /app

ENV NODE_ENV=production
ENV DATA_DIR=/data

EXPOSE 8080
CMD ["node", "server.js"]
