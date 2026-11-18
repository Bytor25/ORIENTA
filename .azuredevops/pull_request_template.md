## Qué cambia

<!-- Resumen corto: qué se hizo y por qué. Enlace la historia o tarea (work item). -->

## Cómo se probó

<!-- Pruebas automáticas que se agregaron y qué se verificó a mano. -->

## Definition of Done (ADR-0020)

- [ ] El pipeline pasa: Ruff, ESLint, Prettier, tipos, compilación y pruebas
- [ ] Hay pruebas automáticas y todas pasan
- [ ] Si cambia el esquema de la base de datos: hay migración de Alembic (`alembic check` pasa)
- [ ] Si cambia la API: el esquema de la API y el cliente del frontend están al día
- [ ] No hay secretos en el repositorio (contraseñas, claves, tokens)
- [ ] La documentación afectada está actualizada
- [ ] Revisado por el otro developer

## Lo que NO está probado o queda pendiente

<!-- Sea honesto: infraestructura real sin probar, decisiones por confirmar, límites conocidos. -->
