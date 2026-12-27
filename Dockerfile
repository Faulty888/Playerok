FROM node:24-alpine
ENV NODE_ENV=production DATA_DIR=/data
WORKDIR /app
COPY PMarket_v2.js ./
EXPOSE 8080
CMD ["node", "PMarket_v2.js"]
