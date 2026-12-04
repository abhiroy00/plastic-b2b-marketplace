# syntax=docker/dockerfile:1.7
# Edge image: React production build + Nginx reverse proxy.
# Build context is the REPOSITORY ROOT:  docker build -f frontend/Dockerfile .

FROM node:24-alpine AS build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM nginx:1.28-alpine AS runtime
# Pull in Alpine security patches released after this base image tag was built (openssl,
# curl, libxml2, busybox, zlib, etc. - the Trivy CI scan catches these) - the base image
# tag is not repinned often enough to carry them automatically. nginx itself is named
# explicitly: the official image pins it to an exact version/release in /etc/apk/world,
# which a blanket "apk upgrade" does not override.
RUN apk update && apk upgrade --no-cache && apk add --no-cache --upgrade nginx
# Remove the default site; our templates are rendered by the stock envsubst entrypoint.
RUN rm -f /etc/nginx/conf.d/default.conf
COPY infrastructure/nginx/nginx.conf /etc/nginx/nginx.conf
COPY infrastructure/nginx/snippets /etc/nginx/snippets
COPY infrastructure/nginx/templates-available /etc/nginx/templates-available
COPY infrastructure/nginx/19-select-config.sh /docker-entrypoint.d/19-select-config.sh
RUN chmod +x /docker-entrypoint.d/19-select-config.sh
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80 443
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1/nginx-health || exit 1
