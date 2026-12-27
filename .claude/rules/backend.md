---
paths:
  - "backend/**/*.py"
---

# Reglas de backend

- Tipado completo; sin `Any` salvo en una frontera externa.
- `Annotated` para dependencias; Pydantic v2 y SQLAlchemy 2.
- Nada bloqueante dentro de `async def`.
- Fechas con zona, en UTC.
- Toda consulta de mediciones lleva rango de tiempo y límite.
- Comprueba permisos sobre el objeto solicitado.
- Para diseño de endpoints, ingesta o migraciones, carga la skill `backend-fastapi`.
