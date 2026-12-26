# Dockerfile для фронтенда Component Hunter (статические файлы + nginx)
FROM nginx:alpine

# Копирование статических файлов
COPY index.html /usr/share/nginx/html/
COPY css/ /usr/share/nginx/html/css/
COPY js/ /usr/share/nginx/html/js/
COPY vendor/ /usr/share/nginx/html/vendor/

# Конфигурация nginx для SPA (перенаправление всех запросов на index.html)
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]