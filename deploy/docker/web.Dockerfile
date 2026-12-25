# syntax=docker/dockerfile:1
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
# Image de l'interface (T2.3). Une seule compilation ; l'adresse de l'API est choisie au démarrage.
# Construction depuis la racine du dépôt : docker build -f deploy/docker/web.Dockerfile .
# Bases figées par empreinte (à renouveler avec la politique de mise à jour des dépendances).
ARG NODE_IMAGE=node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400
ARG NGINX_IMAGE=nginxinc/nginx-unprivileged:1.28-alpine@sha256:7377697a821c131a924a7105fafbe7414db4e9fcc77a6f08f776f33f141ec3f8

FROM ${NODE_IMAGE} AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build && rm -rf dist/.vite

FROM ${NGINX_IMAGE} AS runtime
COPY --from=build /src/dist /usr/share/nginx/html
COPY --chmod=0755 deploy/docker/web/entrypoint.sh /etc/egen/entrypoint.sh
COPY deploy/docker/web/nginx.conf.template /etc/egen/nginx.conf.template
COPY LICENSE NOTICE /usr/share/doc/egen/
USER 101
VOLUME ["/tmp"]
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s --retries=5 CMD wget -q -O /dev/null "http://127.0.0.1:${PORT:-8080}/healthz" || exit 1
ENTRYPOINT ["/etc/egen/entrypoint.sh"]
CMD []
