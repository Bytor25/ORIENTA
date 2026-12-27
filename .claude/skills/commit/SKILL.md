---
name: commit
description: Crea commits atómicos cuyo mensaje actualiza Azure Boards (avances, estados y cierres).
argument-hint: "[AB#id ...] [nota]"
disable-model-invocation: true
allowed-tools: Bash(git status *), Bash(git diff *), Bash(git log *), Bash(git add *), Bash(git commit *)
---

# Commit con trazabilidad

Indicaciones del usuario: $ARGUMENTS

Estado actual:

!`git status --short --branch`

## Pasos

1. Revisa el diff. Detente si hay secretos, archivos generados o cambios ajenos a la tarea.
2. Agrupa por propósito. Si hay propósitos distintos, propón varios commits y agrega archivos por ruta, nunca con `git add .`.
3. Determina los elementos AB# por lo que indicó el usuario, el nombre de la rama o los commits previos. Si no puedes determinarlos, pregunta. Nunca inventes un ID.
4. Elige la acción por lo que el diff demuestra, no por la intención.
5. Crea el commit. El hook `commit-msg` valida el formato; si lo rechaza, corrige el mensaje y no lo omitas.
6. Muestra el mensaje y di qué cambiará en Azure Boards al hacer push. No hagas push.

## Formato

```
tipo(ámbito): qué cambia, en imperativo y minúscula

Por qué se hizo y consecuencias que el diff no muestra.

ADO: AB#123 avance | La API rechaza PM2.5 fuera de rango; falta la alerta
ADO: AB#124 cerrar | Validación implementada y probada
```

Tipos: feat, fix, refactor, perf, test, docs, build, ci, chore, style, revert.
El texto tras `|` se publica como comentario: escríbelo para quien sigue el tablero, en una línea.

## Acciones

- `iniciar`: pasa a en curso si estaba pendiente
- `avance`: comenta; si estaba pendiente, pasa a en curso
- `resolver`: pasa a resuelto, al llegar a la rama principal
- `cerrar`: pasa a terminado, al llegar a la rama principal y sin hijos abiertos
- `reabrir`: vuelve a en curso

Usa `cerrar` solo si los criterios de aceptación están cumplidos y las pruebas pasaron en esta sesión. Ante la duda, `avance`.
Si cierras hijos y padre en el mismo commit, escribe primero los hijos.
Las épicas y features pasan a en curso con su primer hijo; no hace falta mencionarlas.
Si el cambio no corresponde a ningún elemento, usa `ADO: sin-item`.
No escribas "Fixes AB#": activaría también la integración nativa.
