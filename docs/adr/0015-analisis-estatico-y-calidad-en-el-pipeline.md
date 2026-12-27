# ADR-0015: Análisis estático y calidad en el pipeline (Ruff, ESLint, Prettier y detector de secretos)

- Estado: Propuesta (implementada en `.github/workflows/ci.yml`; SonarQube Cloud sigue por decidir)
- Fecha: 2026-11-19
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `R-01`, `RNF-02`, `ADR-0020` (Definition of Done), HU-3.7.1, documento fundacional §5.7 y §5.8

## Contexto

- El repositorio es privado, en Azure Repos. **CodeQL en Azure DevOps exige *GitHub Advanced Security for Azure DevOps*, que es de pago:** se descarta por `R-01`.
- La Definition of Done (`ADR-0020`) exige linter, formateador y verificación de tipos en el pipeline.
- Dos desarrolladores y Sprints de una semana: no hay tiempo para revisar a mano el estilo ni los errores comunes.
- Ya se tuvo un incidente real que justifica un control: una clave de WiFi y una clave de ThingSpeak en un archivo de firmware dentro de un repositorio.

## Opciones consideradas

| Opción | Costo | Resumen |
|--------|-------|---------|
| **A. Herramientas del lenguaje en el pipeline** (Ruff, ESLint, Prettier, TypeScript, `alembic check`, detector de secretos propio) | $0 | Rápidas, sin cuentas, bajo control del equipo |
| B. A + **SonarQube Cloud** (plan gratuito) | $0 con límite de líneas | Más análisis (olores de código, duplicados); hay que verificar si el límite alcanza |
| C. CodeQL con *GitHub Advanced Security for Azure DevOps* | De pago | Descartada por costo |

## Decisión

**Opción A ahora; la B queda como posible ampliación.** El pipeline ejecuta y bloquea con:

- **Python:** Ruff como linter y formateador (reglas `E F W I N UP B S SIM ASYNC`, línea de 100 caracteres; `E501` ignorada porque el formateador la gobierna), cobertura mínima de **85 %** (la norma pide 70 %; hoy es 94 %).
- **Base de datos:** las migraciones suben, bajan y **coinciden con las tablas del código** (`alembic check`).
- **Frontend:** ESLint (configuración *flat*, `eslint-config-next` con `react-hooks` y accesibilidad), Prettier, TypeScript y compilación.
- **Secretos:** un script propio (`scripts/check_secrets.py`) sin dependencias que busca credenciales, llaves privadas y archivos `.env`, **sin imprimir nunca el valor**.
- **Informativo, sin bloquear:** `pip-audit` y `npm audit`.
- Los mismos pasos corren en local con `python scripts/ci_local.py`.

## Justificación y fuentes

1. **Costo (`R-01`):** todo es gratuito y sin cuentas externas.
2. **Velocidad:** Ruff y ESLint tardan segundos.
3. **Se encontró un defecto real al adoptarlo:** el pipeline detectó que `argon2-cffi` faltaba en `requirements.txt`, y el linter detectó seis patrones de React 19 que reiniciaban estado dentro de un efecto.

## Consecuencias

**Positivas:** un PR con un error de estilo, una migración sin crear o un secreto no se puede unir (cuando la política de rama esté activa).

**Negativas / pendientes**
- **mypy** (tipos en Python, estricto en `ingestion`), los *docstrings* (`D` de Ruff), `pre-commit` y las pruebas del frontend (Vitest, Playwright) que pide la norma **no están adoptados**.
- El detector de secretos es una red de seguridad sencilla, no reemplaza una herramienta especializada.
- Decidir si se agrega SonarQube Cloud tras verificar el límite de líneas de su plan gratuito.
- **El pipeline todavía no se ha ejecutado en Azure** (falta la facturación para los agentes).
- Adoptar el formateador cambió casi todos los archivos: se hizo en un commit aparte (`df21897`).

## Aceptación

Pendiente de registrar en el acta del Release.
