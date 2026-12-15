---
name: actualizar-stack
description: Verifica versiones, avisos de seguridad y prácticas vigentes en fuentes oficiales, y actualiza docs/ai/stack.md y las skills del proyecto.
argument-hint: "[tecnología]"
disable-model-invocation: true
---

# Actualizar conocimiento del stack

Alcance: $ARGUMENTS (vacío significa todo `docs/ai/stack.md`).

1. Lee `docs/ai/stack.md` y las versiones instaladas en los lockfiles.
2. Consulta versiones en los registros: `npm view <paquete> version` y `uv pip compile` o PyPI. No uses tu memoria.
3. Ejecuta las auditorías: `npm audit --omit=dev` y `uv audit` o `pip-audit`.
4. Con `lector-docs`, una consulta por tecnología, revisa notas de versión y avisos oficiales desde la fecha anotada. Pide solo: seguridad, cambios incompatibles, obsolescencias y patrones nuevos que afecten al proyecto.
5. Comprueba si hay skills oficiales de las librerías y si las instaladas están al día.
6. Clasifica:
   - **Ahora**: vulnerabilidad que afecta a una versión instalada
   - **Planificar**: fin de soporte o cambio incompatible
   - **Opcional**: mejora con beneficio concreto
7. Muestra los cambios propuestos en `stack.md` y en las skills, con su fuente. Edita tras la aprobación.

No actualices dependencias en esta tarea: cada actualización es su propio cambio con pruebas. Una práctica nueva entra en una skill solo si una fuente oficial la respalda y cambia lo que haríamos. Retira lo que deje de aplicar; las skills no deben crecer sin límite.
