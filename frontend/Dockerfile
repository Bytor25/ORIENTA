# Imagen del frontend (Next.js) en modo "standalone" (HU-3.7.2).
# SIN PROBAR: quien la escribió no tenía Docker. Ver docs/arquitectura/contenedores.md.
#
#     docker build -t orienta/frontend --build-arg NEXT_PUBLIC_API_URL=https://dominio/api/v1 frontend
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
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_TELEMETRY_DISABLED=1 \
    NEXT_OUTPUT=standalone
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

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
