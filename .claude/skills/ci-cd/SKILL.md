---
name: ci-cd
description: Flujo de entrega GitHub, mirror a Azure Repos y Azure Pipelines con una sola ejecución a la vez. Usar al crear o depurar workflows, pipelines, el mirror o contenedores.
user-invocable: false
---

# CI/CD con una sola ejecución en Azure

## Reparto

1. **GitHub Actions, en cada pull request**: lint, tipos, pruebas, auditoría y build. Los trabajos de backend y frontend corren solo si cambió su carpeta.
2. **Mirror**: únicamente la rama principal y las etiquetas, y solo después de que la validación pase. Copiar todas las ramas encola ejecuciones inútiles.
3. **Azure Pipelines**: un único pipeline de despliegue. No repite las pruebas de GitHub.

## Disparador de Azure

```yaml
trigger:
  batch: true
  branches:
    include: [main]
  paths:
    exclude: [docs, .claude, .github, .githooks, "**/*.md"]
pr: none
```

Con `batch: true`, mientras hay una ejecución activa los nuevos cambios se acumulan en la siguiente. Aplica por pipeline: dos archivos de pipeline seguirían compitiendo, por eso debe haber uno solo. Una credencial o un disparador configurado en la interfaz de Azure puede anular el YAML; revísalo si se ignora.

## Pipeline único

- Detecta qué cambió respecto al último despliegue correcto y omite la etapa que no aplica. Con `batch`, comparar contra el commit anterior no basta: la ejecución puede incluir varios.
- Menos trabajos es mejor: con un solo trabajo paralelo, cada trabajo adicional espera agente de nuevo.
- Construye la imagen una vez y promueve la misma entre entornos, identificada por digest.
- Orden: migración compatible, API, comprobación de salud, frontend.
- Los entornos de producción usan aprobación y bloqueo exclusivo.

## Antes de encolar a mano

```bash
az pipelines runs list --status inProgress --query "[].{id:id,pipeline:definition.name,rama:sourceBranch}" -o table
az pipelines runs list --status notStarted --query "[].{id:id,pipeline:definition.name,rama:sourceBranch}" -o table
```

Si hay algo activo o en espera, no encoles otra: informa y espera.

## Mirror

- Usa una credencial limitada a código, distinta de la de Azure Boards.
- Nadie escribe directamente en Azure Repos: el mirror lo sobrescribiría.
- En el repositorio de Azure desactiva "Commit mention work item resolution". Los estados los maneja `scripts/ado-sync.mjs`.
- Un PAT global de Azure DevOps deja de funcionar el 27 de enero de 2027. Usa uno limitado a la organización o identidad de Entra.

## Contenedores

Imagen base fijada, construcción en varias etapas, usuario sin privilegios, `.dockerignore`, comprobación de salud. Secretos en tiempo de ejecución, nunca en capas ni en argumentos de build.
