FROM node:24-alpine

WORKDIR /app

ENV NODE_ENV=production
ENV DATA_DIR=/data

RUN apk add --no-cache unzip

COPY PMarket_Telegram_v3_1_OneHTML.zip /tmp/project.zip

RUN unzip -o /tmp/project.zip -d /app && rm /tmp/project.zip

EXPOSE 8080

CMD ["node", "server.js"]
