---
name: adaptar-kit
description: Ajusta este kit de agentes al repositorio real. Ejecutar una vez tras instalarlo o cuando cambie la estructura.
disable-model-invocation: true
---

# Adaptar el kit al repositorio

El kit supone carpetas `backend/` y `frontend/`, `uv` y `npm`. Compruébalo contra la realidad.

1. Inspecciona estructura, lockfiles, scripts, workflows, pipelines y documentación. No leas archivos `.env`.
2. Lista las diferencias: rutas, gestor de paquetes, comandos, rama principal, proveedor de despliegue, mirror.
3. Propón cambios en:
   - `CLAUDE.md`: estructura y comandos reales
   - `.claude/rules/*.md`: patrones de `paths`
   - `.claude/hooks/recortar-salida.mjs`: comandos de prueba usados
   - `docs/ai/stack.md`: versiones instaladas
   - Skills: solo lo que contradiga una convención deliberada del código
4. Revisa el mirror y los pipelines con la skill `ci-cd`. Indica qué ramas encolan ejecuciones en Azure y propone el cambio mínimo.
5. Si no existe validación en GitHub Actions, propón un workflow con los comandos reales.
6. Espera aprobación antes de editar.
7. Verifica: ejecuta cada comando que quedó en `CLAUDE.md` y `claude plugin validate .claude`.

Si el código actual contradice una práctica del kit, muéstralo como deuda. No refactorices.
