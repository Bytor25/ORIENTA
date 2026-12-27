# Contenedores (HU-3.7.2)

**Fecha:** 2026-11-19. **Estado:** `Dockerfile`s y `docker-compose.yml` escritos, **sin ejecutar nunca con Docker** (el entorno donde se escribieron no lo tiene). Lo que sí se verificó sin Docker está en la sección 2. La primera verificación real puede ser el trabajo *Contenedores* del pipeline de Azure (sección 5) o la guía de la sección 4 en una máquina con Docker.

## 1. Qué hay

| Archivo | Para qué |
|---------|----------|
| `backend/Dockerfile` | Una imagen con tres usos: API (por defecto), ingesta (`python -m app.ingestion`) y migraciones (`python -m alembic upgrade head`). Usuario sin privilegios, comprobación de salud |
| `frontend/Dockerfile` | Next.js en modo *standalone* (imagen pequeña), con usuario sin privilegios y comprobación de salud |
| `docker-compose.yml` | `db` (PostgreSQL + TimescaleDB) → `migrate` (una vez) → `api` e `ingestion` → `web`. Más `mosquitto` solo con el perfil `broker-dev` |
| `.env.example` | Variables del compose; se copia a `.env` (ignorado por Git) |
| `.dockerignore`, `frontend/.dockerignore` | Qué no se envía al construir |

Decisiones:

- **El backend se construye con la raíz del repositorio como contexto** (`docker build -f backend/Dockerfile .`): el código lee `contracts/mqtt/reading.schema.json` subiendo tres carpetas, y la imagen conserva la misma estructura (`/srv/backend`, `/srv/contracts`) para no tocar el código.
- **Una sola imagen de backend** para API, ingesta y migraciones: menos que construir y mantener, y todo sale de la misma versión.
- **Puertos solo en `127.0.0.1`**: para publicar la plataforma hace falta un proxy con HTTPS (HU-3.7.4).
- **`NEXT_PUBLIC_API_URL` se incrusta al compilar** el frontend: cambiarla exige reconstruir la imagen (`docker compose build web`).
- **`--proxy-headers` en uvicorn:** detrás de un proxy, los límites de inicio de sesión y de descargas verían una sola IP. Con `FORWARDED_ALLOW_IPS` (la IP del proxy) se lee la real. Por defecto se ignora la cabecera.
- Límites de memoria iniciales (`mem_limit`): db 1 GB, api 512 MB, ingesta 256 MB, web 512 MB. Son un punto de partida, no una medición (HU-3.7.5).

## 2. Qué se verificó sin Docker

| Verificado | Cómo |
|------------|------|
| **`argon2-cffi` faltaba en `requirements.txt`** | Un entorno limpio lo reveló: habría roto el pipeline de Azure y cualquier contenedor. Ya está agregado; `pytest` y `pytest-asyncio` pasaron a `requirements-dev.txt` |
| Las dependencias alcanzan | En un entorno vacío: 738 pruebas del backend y 78 del simulador pasan con `requirements-dev.txt` |
| La imagen de producción arrancaría | Con solo `requirements.txt` se importan la API, la ingesta y argon2, y las migraciones se aplican; `pytest` no está |
| El frontend *standalone* funciona | Compilado con `NEXT_OUTPUT=standalone` y ejecutado aparte: sirve las páginas y los estáticos, con `server.js` en la raíz y la URL de la API incrustada |
| El `docker-compose.yml` es coherente | Se parseó: las dependencias existen, los volúmenes están declarados y las variables obligatorias están en `.env.example`. **No** se validó con `docker compose config` |

**No se verificó nada de lo que depende de Docker:** que las imágenes se construyan, que los contenedores arranquen, que PostgreSQL con TimescaleDB acepte las migraciones, las comprobaciones de salud, el consumo de memoria y la compatibilidad con ARM (Oracle Always Free).

## 3. Riesgos conocidos

| Riesgo | Efecto |
|--------|--------|
| La migración `0001` con TimescaleDB nunca se probó (`SPK-03`) | Es la parte más probable de fallar al primer arranque real |
| `timescale/timescaledb:latest-pg16` no está fijada | Fijar la versión exacta tras `SPK-03` |
| La contraseña de la base va dentro de una URL | Debe tener solo letras y números (`openssl rand -hex 24`) |
| `mosquitto` del compose no tiene autenticación ni TLS | Solo desarrollo. El bróker real (TLS, un usuario por estación) es `SPK-02` |
| Sin HTTPS ni proxy | HU-3.7.4 |
| Imágenes en ARM | Las oficiales son multiarquitectura, pero construir para ARM desde x86 exige `docker buildx` |

## 4. Guía para probarlo cuando tenga Docker

Desde la raíz del repositorio. **Después de cada paso, si algo falla, copie el mensaje completo y compártalo.**

1. **Instalar Docker Desktop** (Windows 11 Pro). Pedirá activar WSL 2 (`wsl --install`) y reiniciar. Compruebe: `docker --version`, `docker compose version` y `docker run --rm hello-world`.
2. **Configurar:** `copy .env.example .env`, y en `.env` escriba `POSTGRES_PASSWORD=` con el resultado de `python -c "import secrets; print(secrets.token_hex(24))"`.
3. **Construir:** `docker compose build` (la primera vez tarda varios minutos). *Esperado:* termina sin errores.
4. **Base de datos y migraciones:**
   - `docker compose up -d --wait db`
   - `docker compose run --rm migrate` → *esperado:* una línea `Running upgrade … 0008` por migración y sin errores. **Esta es la primera prueba real con TimescaleDB.**
   - `docker compose exec db psql -U idi -d idi_fr_05 -c "SELECT hypertable_name FROM timescaledb_information.hypertables;"` → *esperado:* aparece `lectura`.
5. **API y web:** `docker compose up -d api web` y `docker compose ps` → *esperado:* `api` y `web` en estado `healthy`. Abra `http://localhost:3000`.
6. **Primer administrador:** `docker compose run --rm api python -m app.auth.create_admin --name "Su Nombre" --email su@correo.org` (pide la contraseña). Inicie sesión en `/login`.
7. **Datos de prueba:** `docker compose --profile broker-dev up -d mosquitto ingestion`; cree una estación desde la interfaz (anote su código) y, en otra terminal, ejecute el simulador del repositorio contra `127.0.0.1:1883` (`python -m idi_simulator --host 127.0.0.1 --port 1883 --station-codes <código> --ticks 20`). *Esperado:* la estación recibe lecturas y aparece en el mapa.
8. **Memoria:** `docker stats --no-stream` (compare con los límites de la sección 1).
9. **Apagar:** `docker compose down` conserva los datos; `docker compose down -v` los borra.

## 5. Verificación en el pipeline de Azure

El trabajo *Contenedores* de `.github/workflows/ci.yml` (solo en pushes a `develop` y `main`) hace los pasos 2 a 5 con un agente que sí trae Docker: construye las imágenes, levanta la base de datos, corre las migraciones, arranca API y web y consulta `/health`, `/api/v1/public/stations` y la página principal. Está en modo **informativo** (`continue-on-error`) hasta que pase una vez; entonces se quita para que sea obligatorio. No arranca la ingesta (necesita bróker).

## 6. Pendiente

| Pendiente | Nota |
|-----------|------|
| Ejecutar la guía de la sección 4 o el trabajo del pipeline | Hasta entonces, todo es una hipótesis razonable |
| Criterio de HU-3.7.2 "una máquina nueva levanta la plataforma con el manual" | Falta el manual de despliegue (HU-3.9.1) |
| Criterio "caben en Oracle Always Free" | Falta medir (HU-3.7.5) |
| Respaldos del volumen `db-data` | HU-3.8.1 |
