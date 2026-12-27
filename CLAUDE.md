# Plataforma web para estaciones IoT

Recibe, valida, guarda y muestra datos de estaciones de monitoreo ambiental.

- `backend/`: API en Python + FastAPI, con PostgreSQL + TimescaleDB
- `frontend/`: Next.js (App Router) + React + Tailwind 3
- `docs/ai/stack.md`: versiones y prácticas verificadas, con fecha
- `docs/negocio/`: reglas de negocio. `docs/adr/`: decisiones de arquitectura

## Comandos

- Backend (pip + `requirements*.txt`): desde `backend/`, `python -m pytest`; desde la raíz, `ruff check .` y `ruff format --check .`
- Frontend, desde `frontend/`: `npm run lint`, `npm run typecheck`, `npm run format:check`, `npm run build`
- Sin configurar aún: pyright y pruebas de frontend (deuda)

## Cuándo delegar

Haz tú mismo los cambios pequeños (uno o dos archivos). Delega cuando el trabajo sea
amplio, genere mucha salida o necesite una revisión independiente:

- Regla de negocio dudosa o historia sin criterios de aceptación: `product-owner`
- Contrato nuevo entre módulos, esquema de datos o servicio nuevo: `arquitecto`
- Implementación amplia: `backend`, `frontend`
- AWS, broker MQTT, base gestionada, correo u otro proveedor: `servicios-externos`
- Suite de pruebas o fallos largos: `tester`
- Antes de integrar: `health-reviewer`
- Pipelines, contenedores e infraestructura: `despliegues`
- Consultar documentación extensa, interna o de librerías: `lector-docs`
- README, ADR, guías y docs de API: `documentador`

Al delegar, indica objetivo, rutas, contrato y criterio de terminado: el subagente no ve
esta conversación. `backend` y `frontend` pueden ir en paralelo solo con el contrato ya definido.

## Reglas fijas

- Las versiones instaladas mandan: consulta el lockfile antes de usar una API de librería.
- No agregues dependencias sin decir qué resuelven y qué alternativa descartaste.
- Nunca pongas secretos en código, pruebas, logs ni documentación.
- Los commits los crea el usuario con `/commit`. No hagas push sin que lo pida.
- Di qué verificaste y qué no. No declares algo terminado sin haber ejecutado sus pruebas.

## Ramas y elementos de trabajo

- Ramas desde `develop`: `feature/AB123-descripcion-corta` (también `docs/`; `hotfix/` sale de `main`).
  `AB123` es el elemento de Azure Boards; `/commit` lo toma del nombre de la rama.
- Si la rama no tiene ID y no se indicó uno, pregunta. `ADO: sin-item` es solo para trabajo sin elemento.
- Convenciones completas: `documentos/Trabajo_Grado_Documentacion/00-gobierno/convenciones-desarrollo.md`

## Al compactar

Conserva: historia activa (AB#), contrato acordado, archivos modificados, pruebas que fallan.
