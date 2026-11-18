# ADR-0003: GitFlow simplificado

- Estado: Propuesta (en uso: el repositorio ya tiene las ramas `main`, `develop` y `feature/*`)
- Fecha: 2026-10-01
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0002`, `ADR-0014`, `ADR-0020`

## Contexto

- Dos developers que integran trabajo en paralelo.
- Cada historia debe revisarse por el otro developer antes de integrarse (`ADR-0020`).
- Hay un entorno `pruebas` y uno `produccion`, y entregas por Release.
- El equipo trabaja en Windows (`.gitattributes` con `eol=lf`).

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. GitFlow completo** (`main`, `develop`, `feature/*`, `release/*`, `hotfix/*`) | Separa trabajo en curso de lo liberado; ramas de estabilización | Demasiadas ramas para dos personas |
| **B. GitFlow simplificado** (`main`, `develop`, `feature/*`, `hotfix/*`; `release/*` solo si hace falta estabilizar) | Equilibrio entre orden y simpleza; encaja con Releases cada 2 Sprints y tags | Exige disciplina para no trabajar directo sobre `develop` |
| **C. Desarrollo sobre el tronco** (*trunk-based*) | Integración continua muy frecuente; menos ramas | Exige una batería de pruebas automática madura y *feature flags*; el equipo aún no la tiene |

## Decisión

Se adopta **GitFlow simplificado**:

- `main`: lo liberado; cada Release lleva un tag SemVer.
- `develop`: integración; se despliega en `pruebas`.
- `feature/*`: una por historia o tarea; se fusiona con PR hacia `develop`.
- `hotfix/*`: correcciones urgentes sobre `main`, que se fusionan también en `develop`.
- `release/*`: solo si se necesita estabilizar antes de un Release.

Políticas de rama en `main` y `develop`: PR obligatorio, aprobación del otro developer y *pipeline* en verde. Los *commits* siguen *Conventional Commits* y los tags, *Semantic Versioning*.

## Justificación y fuentes

1. **Modelo de ramas:** Driessen (2010), *A successful Git branching model*, del que se deriva GitFlow.
2. **Integración y entrega:** Humble y Farley (2010) defienden integrar con frecuencia y mantener siempre una rama desplegable; la simplificación conserva esa propiedad en `main`.
3. **Versionado:** Preston-Werner, *Semantic Versioning*; *Keep a Changelog* para el `CHANGELOG.md`.

## Consecuencias

**Positivas:** el estado liberado está claro; la revisión de PR queda impuesta por la plataforma; los Releases tienen tag.

**Negativas / pendientes**
- Si el equipo madura sus pruebas automáticas, se podría pasar a *trunk-based* mediante un ADR nuevo.
- Conviene verificar que las políticas de rama estén activas en Azure Repos.

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
