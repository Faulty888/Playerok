FROM nginx:alpine

RUN apk add --no-cache unzip

COPY Playerok_v28.html /tmp/site.html

RUN unzip -o /tmp/site.zip -d /tmp/site && \
    find /tmp/site -type f -name "*.html" | head -n 1 | \
    xargs -I {} cp "{}" /usr/share/nginx/html/index.html

RUN sed -i 's/listen  *80;/listen 8080;/g' /etc/nginx/conf.d/default.conf

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
