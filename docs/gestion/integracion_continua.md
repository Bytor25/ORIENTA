# Integración continua (HU-3.7.1)

**Fecha:** 2026-12-15. **Estado:** la integración continua corre en **GitHub Actions** (`.github/workflows/ci.yml`) y sus pasos pasan en local con los mismos comandos (`python scripts/ci_local.py`). `azure-pipelines.yml` se eliminó: duplicaba esos pasos y Azure ejecuta un solo pipeline a la vez, que queda reservado para el despliegue (HU-3.7.3). Si había una política *Build validation* en Azure Repos, hay que quitarla (sección 3).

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

- **En cada PR hacia `develop` o `main`:** lo dispara `.github/workflows/ci.yml` (`pull_request`). El trabajo *Contenedores* no corre en PR porque es el más largo.
- **En cada push a `develop` o `main`:** el mismo workflow (`push`), con *Contenedores* incluido. Es la base del despliegue a `pruebas` (HU-3.7.3).
- **Resultados:** cada ejecución escribe una tabla de pruebas y cobertura en su página de resumen (`scripts/ci_resumen.py`) y sube los XML como artefactos.
- **Exigirlo en los PR:** *Settings → Branches → Branch protection rules* en `develop` y `main`, *Require status checks to pass* con los trabajos de `ci.yml`.
- **En su máquina, antes de abrir el PR:** `python scripts/ci_local.py` (todo) o `python scripts/ci_local.py calidad backend` (solo esos grupos: `calidad`, `backend`, `simulador`, `frontend`). Necesita `pip install -r backend/requirements-dev.txt -r simulator/requirements-dev.txt` y `npm ci` en `frontend/`.

## 3. Lo que hay que configurar fuera del repositorio

Necesita a alguien con permisos de administrador.

1. **Quitar la política *Build validation* de Azure Repos** (en `develop` y en `main`): *Project settings → Repositories → (repositorio) → Policies → Branch Policies → (rama) → Build validation →* menú `⋯` → *Delete*. Sin esto, cada PR queda esperando un pipeline que ya no existe.
2. **Borrar el pipeline `plataforma-ci`** de *Pipelines* (ya no tiene archivo YAML).
3. **Proteger las ramas en GitHub** (sección 2) para que los PR no se puedan unir con la CI en rojo.
4. **Variable group `plataforma-comun`:** se conserva para los secretos del despliegue; hoy ningún paso lo lee.
5. Plantilla de PR: ya está en `.azuredevops/pull_request_template.md` (incluye la Definition of Done).

## 4. Decisiones y cambios que trajo

- **Una sola configuración de Ruff** (`ruff.toml` en la raíz) para todo el Python. Se ignora `E501` (longitud de línea) porque el formateador ya ajusta el código y lo que queda largo son textos en español que no se pueden partir solos (así lo recomienda Ruff); `N818` porque `AppBaseException` es el nombre base de las excepciones desde el inicio.
- **Se aplicó el formateador a todo el Python y Prettier a todo el frontend.** Fue un cambio de formato en casi todos los archivos: **conviene que los revisores lo vean como un commit aparte**, sin lógica nueva.
- **Correcciones de verdad que salieron del linter:** `raise … from None` en errores encadenados, `zip(strict=True)` en la administración del bróker, `datetime.UTC`, imports sin usar y 6 patrones de React 19 que reiniciaban estado dentro de un efecto (se rehicieron asociando el resultado a la petición que lo produjo). `npm run lint` estaba roto: `next lint` ya no existe en Next 16; ahora es `eslint .`.
- **Pruebas:** el motor SQLite en memoria de las pruebas ahora se cierra al terminar (los avisos de recursos sin cerrar bajaron de 435 a 21).

## 5. Pendiente o provisional

| Pendiente | Nota |
|-----------|------|
| **Ejecutar `ci.yml` en GitHub** y corregir lo que falle en el agente Linux | Todo se probó en Windows y macOS; las diferencias típicas son rutas y saltos de línea. Las acciones se actualizaron a v7 fijadas por SHA, sin ejecutar aún |
| Configurar lo de la sección 3 | Requiere permisos de administrador |
| **mypy** (tipos en Python, modo estricto en `ingestion`) | La norma lo pide; aún no se adoptó. Habría que anotar tipos antes |
| **Docstrings** (`D` de Ruff) y **pre-commit** | La norma los pide; pendientes |
| **Pruebas del frontend** (Vitest, Playwright) | No hay ninguna: hoy la interfaz solo se verifica compilando y con ESLint |
| **SonarQube Cloud** (`ADR-015`) | Propuesto en el contexto de Azure; pendiente verificar el límite de líneas del plan gratuito |
| Auditoría de dependencias | Informativa. `npm audit` ya reporta 6 vulnerabilidades en dependencias del prototipo que no se han revisado |
| La CI no despliega nada | El despliegue a `pruebas` y `produccion` es HU-3.7.3 y depende del servidor |
