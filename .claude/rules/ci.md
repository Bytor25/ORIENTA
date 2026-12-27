---
paths:
  - ".github/**/*.yml"
  - "**/azure-pipelines*.yml"
  - "**/Dockerfile*"
---

# Reglas de CI/CD

- Azure ejecuta un pipeline a la vez: valida en GitHub, despliega en Azure.
- Acciones fijadas por SHA y `permissions` mínimos.
- Secretos por entorno, nunca en el YAML ni en la imagen.
- Para cambiar disparadores, mirror o etapas, carga la skill `ci-cd`.
