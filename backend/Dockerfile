# Imagen del backend: API, ingesta MQTT y migraciones (HU-3.7.2).
# SIN PROBAR: quien la escribió no tenía Docker. Ver docs/arquitectura/contenedores.md.
#
# El contexto de construcción es la RAÍZ del repositorio (no backend/):
#     docker build -f backend/Dockerfile -t idi-fr-05/backend .
# porque el backend lee contracts/mqtt/reading.schema.json subiendo tres carpetas desde su código,
# así que dentro de la imagen se conserva la misma estructura:  /srv/backend  y  /srv/contracts.
#
# Una sola imagen con tres usos (solo cambia el comando):
#     API         uvicorn app.main:app ...          (por defecto)
#     Ingesta     python -m app.ingestion
#     Migraciones python -m alembic upgrade head

FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Usuario sin privilegios: el proceso no corre como root.
RUN useradd --system --uid 10001 --home-dir /srv --shell /usr/sbin/nologin app

WORKDIR /srv/backend

# Primero las dependencias, para aprovechar la caché de capas cuando solo cambia el código.
COPY backend/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini ./alembic.ini
COPY contracts/mqtt/reading.schema.json /srv/contracts/mqtt/reading.schema.json

# Carpeta de los archivos de descarga (temporales, 12 h): se monta como volumen.
RUN mkdir -p /srv/backend/var/downloads && chown -R app:app /srv/backend/var
VOLUME ["/srv/backend/var/downloads"]

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"

# --proxy-headers: detrás de un proxy inverso, la IP real llega en X-Forwarded-For. Solo se confía
# en esa cabecera si el proxy está en FORWARDED_ALLOW_IPS (por defecto 127.0.0.1: se ignora). Los
# límites de inicio de sesión y de descargas dependen de la IP.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
