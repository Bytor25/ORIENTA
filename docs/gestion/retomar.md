# Cómo retomar el trabajo

**Fecha:** 2026-11-19. Esta nota existe para que cualquier persona (o una sesión nueva de Claude Code) retome sin depender de una conversación anterior. Lo que cambia con el tiempo vive en [`pendientes.md`](pendientes.md) y [`estado_historias.md`](estado_historias.md); aquí solo hay lo estable.

## Dónde está cada cosa

| Qué | Dónde |
|-----|-------|
| Lista viva de pendientes, con prioridad y dependencias | [`pendientes.md`](pendientes.md) |
| Estado propuesto de las 93 historias | [`estado_historias.md`](estado_historias.md) |
| Decisiones de arquitectura | [`../adr/`](../adr/README.md) |
| Cómo funciona cada módulo | `../arquitectura/` |
| Pipeline de integración continua | [`integracion_continua.md`](integracion_continua.md) |
| Historias de usuario (alineadas con la especificación v6) | `../proyecto/context/historias_usuario.md` |

## Flujo de trabajo acordado

- Todo se hace en la rama `feature/juanda`. Los PR hacia `develop` los abre una persona a mano.
- Antes de dar algo por terminado: `python scripts/ci_local.py` (secretos, ruff, migraciones, pruebas con cobertura mínima de 85 %, ESLint, Prettier, tipos y compilación). Debe terminar en "Todo bien".
- No se commitea `.idea/`, `documentos/` ni bases `*.db`.
- Ninguna historia pasa a *Hecho* hasta estar desplegada en `pruebas` y aceptada por el PO.

## Levantar la aplicación en local (Windows, sin Docker)

Desde la raíz del repositorio, con el entorno virtual `.venv` creado (`pip install -r backend/requirements-dev.txt`) y `npm ci` hecho en `frontend/`.

```powershell
# Base de desarrollo en SQLite (solo la primera vez)
cd backend
$env:DATABASE_URL = "sqlite:///C:/ruta/al/repo/backend/dev.db"
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m app.auth.create_admin --name "Su Nombre" --email usted@ejemplo.org   # pide la contraseña

# Backend (puerto 8000)
$env:SESSION_COOKIE_SECURE = "false"      # solo con http en local
..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000 --reload

# Frontend (puerto 3000), en otra terminal
cd frontend
npm run dev            # o: npm run build; npm run start -- -p 3000
```

La API queda en `http://127.0.0.1:8000/api/v1` y la interfaz en `http://localhost:3000`. No hay contraseña de administrador por defecto: cada quien crea la suya con `create_admin`.

## Qué no se ha probado nunca

Los Dockerfile y `docker-compose.yml`, la migración 0001 con TimescaleDB, Mosquitto con TLS y *dynamic security*, y el pipeline en Azure (primera ejecución pendiente de la facturación). Ver las secciones A y C de `pendientes.md`.

## Qué sigue

1. Quitar los bloqueos de la sección D de `pendientes.md` (decisiones del director) y la facturación de Azure (A-01).
2. Épica 4 (calibración): conversar primero con el director. Lo que se puede adelantar sin él es un borrador de HU-4.1.1 y HU-4.1.2 y la alineación temporal de series (HU-4.2.2).
3. Revisión en celular de lo ya construido (F-02) y ajuste a los mockups (F-01).
