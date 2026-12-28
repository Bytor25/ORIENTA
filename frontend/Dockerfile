# syntax=docker/dockerfile:1
# Imagen del frontend (Next.js) en modo "standalone" (HU-3.7.2).
# SIN PROBAR: quien la escribió no tenía Docker. Ver docs/arquitectura/contenedores.md.
#
#     docker build -t orienta/frontend --build-arg NEXT_PUBLIC_API_URL=https://dominio/api/v1 frontend
#
# Source maps en Sentry (opcional): agregue  --secret id=sentry_auth_token,env=SENTRY_AUTH_TOKEN
#
# IMPORTANTE: NEXT_PUBLIC_API_URL se incrusta en el código del navegador al COMPILAR. Cambiarla
# exige construir la imagen de nuevo; no se puede cambiar con una variable al arrancar.

FROM node:22-bookworm-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:22-bookworm-slim AS build
WORKDIR /app
ARG NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
# Sentry: el DSN se incrusta al compilar; vacío = desactivado.
ARG NEXT_PUBLIC_SENTRY_DSN=
ARG SENTRY_RELEASE=
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_PUBLIC_SENTRY_DSN=$NEXT_PUBLIC_SENTRY_DSN \
    SENTRY_RELEASE=$SENTRY_RELEASE \
    NEXT_TELEMETRY_DISABLED=1 \
    NEXT_OUTPUT=standalone
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# El token de Sentry (opcional) llega como secreto: no queda en ninguna capa de la imagen.
RUN --mount=type=secret,id=sentry_auth_token \
    SENTRY_AUTH_TOKEN="$(cat /run/secrets/sentry_auth_token 2>/dev/null)" npm run build

FROM node:22-bookworm-slim AS run
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0
# El resultado "standalone" trae solo lo necesario para ejecutar (sin el resto de node_modules).
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
# Archivos estáticos (logos en /brand): el modo standalone no los incluye por sí solo.
COPY --from=build --chown=node:node /app/public ./public
USER node
EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD node -e "fetch('http://127.0.0.1:3000/').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"

CMD ["node", "server.js"]
