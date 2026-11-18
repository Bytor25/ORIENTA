# Integración continua (HU-3.7.1)

**Fecha:** 2026-11-19. **Estado:** el pipeline está escrito (`azure-pipelines.yml`) y **todos sus pasos pasan en local** con los mismos comandos (`python scripts/ci_local.py`). **Todavía no se ha ejecutado en Azure DevOps** ni en un agente Linux: hay que crear el pipeline, autorizar el variable group y activar la política de rama (sección 3).

## 1. Qué verifica

| Trabajo | Paso | Qué evita |
|---------|------|-----------|
| **Calidad** | Detector de secretos (`scripts/check_secrets.py`) | Subir contraseñas, claves, tokens, archivos `.env` o llaves privadas. Nunca imprime el valor encontrado |
| | Ruff, linter | Errores probables, imports desordenados, sintaxis vieja, riesgos de seguridad (reglas `E F W I N UP B S SIM ASYNC`) |
| | Ruff, formato | Código sin el formato acordado (100 columnas) |
| **Backend** | Migraciones: subir, `alembic check` y bajar | Una migración que falla, o **tablas del código y migraciones que no coinciden** (olvidar crear la migración) |
| | Pruebas con cobertura mínima de 85 % | Cambios sin pruebas. La norma pide 70 %; hoy es 94 % y se exige 85 % para que no se degrade sin que se note |
| | Auditoría de dependencias (informativa) | Vulnerabilidades conocidas; avisa, no bloquea |
| **Simulador** | Pruebas | Romper el contrato MQTT con el que se prueba todo |
| **Contenedores** | Construye las imágenes, levanta PostgreSQL + TimescaleDB, corre las migraciones y arranca API y web | Dockerfile roto o migración que falla con TimescaleDB. **Informativo** (no bloquea) hasta que pase una vez: ver `docs/arquitectura/contenedores.md` |
| **Frontend** | ESLint (Next.js, `react-hooks`, accesibilidad) | Errores de React y de accesibilidad (`RNF-02`) |
| | Prettier | Formato inconsistente |
| | Verificación de tipos (TypeScript) | Errores de tipos |
| | Compilar (`next build`) | Que la aplicación no compile |
| | Auditoría de dependencias (informativa) | Igual que en el backend |

Las pruebas del propio detector de secretos viven en `backend/tests/test_check_secrets.py` (incluyen los casos reales: clave de WiFi y de ThingSpeak).

## 2. Cómo se dispara

- **En cada PR hacia `develop` o `main`:** lo dispara la política de rama *Build validation* (sección 3). En Azure Repos Git el bloque `pr:` del YAML **no** se usa, por eso el archivo dice `pr: none`.
- **En cada push a `develop` o `main`:** es la base del despliegue a `pruebas` (HU-3.7.3).
- **En su máquina, antes de abrir el PR:** `python scripts/ci_local.py` (todo) o `python scripts/ci_local.py calidad backend` (solo esos grupos: `calidad`, `backend`, `simulador`, `frontend`). Necesita `pip install -r backend/requirements-dev.txt -r simulator/requirements-dev.txt` y `npm ci` en `frontend/`.

## 3. Lo que hay que configurar en Azure DevOps (no se puede hacer desde el repositorio)

Esto cierra los criterios 2 y 3 de la historia y necesita a alguien con permisos de administrador del proyecto:

1. **Crear el pipeline:** *Pipelines → New pipeline → Azure Repos Git → Existing Azure Pipelines YAML file →* `/azure-pipelines.yml`. Nombre sugerido: `plataforma-ci`.
2. **Variable group `plataforma-comun`:** el YAML lo referencia. Debe existir en *Pipelines → Library*, y el pipeline debe tener **permiso de uso** (la primera ejecución pide "Permit"). Si no existe, la ejecución falla al arrancar con "variable group not found". Hoy el pipeline no lee ninguna variable de ese grupo, pero queda listo para los secretos del despliegue (marcarlos como *secret*).
3. **Agentes:** el pipeline usa `ubuntu-latest` hospedado por Microsoft. Un proyecto privado necesita el *grant* gratuito de trabajos en paralelo (`contexto_azure_devops.md` §10: "se solicitó o debe solicitarse"). Sin él, los trabajos no arrancan.
4. **Política de rama (*Build validation*)** en `develop` **y** en `main`: *Repos → Branches → … → Branch policies → Build validation → Add*, pipeline `plataforma-ci`, *Trigger: Automatic*, *Policy requirement: **Required***, *Build expiration: Immediately when the source branch is updated*. Con *Required*, **un PR cuyo pipeline falla no se puede completar**.
5. Plantilla de PR: ya está en `.azuredevops/pull_request_template.md` (incluye la Definition of Done).

## 4. Decisiones y cambios que trajo

- **Una sola configuración de Ruff** (`ruff.toml` en la raíz) para todo el Python. Se ignora `E501` (longitud de línea) porque el formateador ya ajusta el código y lo que queda largo son textos en español que no se pueden partir solos (así lo recomienda Ruff); `N818` porque `AppBaseException` es el nombre base de las excepciones desde el inicio.
- **Se aplicó el formateador a todo el Python y Prettier a todo el frontend.** Fue un cambio de formato en casi todos los archivos: **conviene que los revisores lo vean como un commit aparte**, sin lógica nueva.
- **Correcciones de verdad que salieron del linter:** `raise … from None` en errores encadenados, `zip(strict=True)` en la administración del bróker, `datetime.UTC`, imports sin usar y 6 patrones de React 19 que reiniciaban estado dentro de un efecto (se rehicieron asociando el resultado a la petición que lo produjo). `npm run lint` estaba roto: `next lint` ya no existe en Next 16; ahora es `eslint .`.
- **Pruebas:** el motor SQLite en memoria de las pruebas ahora se cierra al terminar (los avisos de recursos sin cerrar bajaron de 435 a 21).

## 5. Pendiente o provisional

| Pendiente | Nota |
|-----------|------|
| **Ejecutar el pipeline en Azure** y corregir lo que falle en el agente Linux | Todo se probó en Windows; las diferencias típicas son rutas y saltos de línea |
| Configurar las 4 cosas de la sección 3 | Requiere permisos de administrador del proyecto |
| **mypy** (tipos en Python, modo estricto en `ingestion`) | La norma lo pide; aún no se adoptó. Habría que anotar tipos antes |
| **Docstrings** (`D` de Ruff) y **pre-commit** | La norma los pide; pendientes |
| **Pruebas del frontend** (Vitest, Playwright) | No hay ninguna: hoy la interfaz solo se verifica compilando y con ESLint |
| **SonarQube Cloud** (`ADR-015`) | Propuesto en el contexto de Azure; pendiente verificar el límite de líneas del plan gratuito |
| Auditoría de dependencias | Informativa. `npm audit` ya reporta 6 vulnerabilidades en dependencias del prototipo que no se han revisado |
| El pipeline no despliega nada | El despliegue a `pruebas` y `produccion` es HU-3.7.3 y depende del servidor |
