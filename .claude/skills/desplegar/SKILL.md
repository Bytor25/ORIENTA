---
name: desplegar
description: Comprueba que un despliegue es seguro y lo lanza con confirmación, respetando la única ejecución de Azure.
argument-hint: "<entorno>"
disable-model-invocation: true
---

# Desplegar en: $ARGUMENTS

Si no se indicó entorno, pregúntalo.

1. **Estado**: rama principal, sin cambios locales y validación de GitHub en verde (`gh run list --branch main --limit 5`).
2. **Cola**: aplica las consultas de la skill `ci-cd`. Si hay una ejecución activa o en espera, informa y detente.
3. **Contenido**: lista commits y elementos AB# desde el último despliegue.
4. **Riesgo**: señala migraciones, variables nuevas y cambios de contrato. Comprueba que las variables existan en el destino por nombre, sin leer valores.
5. **Reversión**: indica la versión anterior y el comando. Si una migración impide volver atrás, dilo de forma destacada.
6. **Confirmación**: presenta entorno, versión, riesgos y comando exacto. Espera un sí explícito.
7. **Lanzamiento**: si el pipeline se dispara con el push a la rama principal, no encoles otro.
8. **Verificación**: salud de la API, carga del frontend y llegada de una medición nueva. Informa el resultado real. Ante un fallo, propón revertir; no encadenes correcciones en producción.
