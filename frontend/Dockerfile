# syntax=docker/dockerfile:1.7
# Edge image: React production build + Nginx reverse proxy.
# Build context is the REPOSITORY ROOT:  docker build -f frontend/Dockerfile .

FROM node:24-alpine AS build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# mainline, not stable (1.28.x): nginx.org's own apk repo for the 1.28.x "stable" branch
# had not published a patched build for several real CVEs (incl. one CRITICAL) as of
# 2026-12-04, confirmed against their live APKINDEX - see git history and
# docs/security/security-checklist.md for the investigation. mainline (nginx 1.31.x at
# the time of this change) carries the upstream fixes already merged into current code,
# and nginx itself documents mainline as safe for production use; the client can revisit
# this decision later if a conservative "stable" branch is preferred once nginx.org
# re-patches it.
FROM nginx:mainline-alpine AS runtime
# Pull in Alpine security patches released after this base image tag was built - the
# base image tag is not repinned often enough to carry them automatically.
RUN apk update && apk upgrade --no-cache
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
