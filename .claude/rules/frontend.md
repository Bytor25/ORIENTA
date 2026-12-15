---
paths:
  - "frontend/**/*.{ts,tsx,css}"
---

# Reglas de frontend

- Componente de servidor salvo que necesite interacción.
- Sin `any`; tipos de API en `frontend/src` (aún sin generador desde OpenAPI).
- Server Actions: valida entrada y permisos dentro de la acción.
- Cubre carga, vacío, error y dato desactualizado.
- Tokens del tema de Tailwind 3 (`tailwind.config.ts`), clases completas y accesibles.
- Para rutas, caché o gráficos, carga la skill `frontend-next`.
