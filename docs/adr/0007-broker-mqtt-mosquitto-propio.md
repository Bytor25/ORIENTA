# ADR-0007: Bróker MQTT propio (Mosquitto 2 con *dynamic security*)

- Estado: Propuesta (validar en `SPK-02`)
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `R-01`, `R-10`, `RNF-09`, `RN-28`, `RG-08`, `RQ-60`, `RQ-94`, `RQ-129`, criterios C1, C4 y C6

> **Cambia `R-10`.** `contextualizacion.md` §3.4 dice que la recepción se hace "mediante un bróker administrado". Si el PO acepta este ADR, `R-10` debe actualizarse y registrarse en `gestion_cambios.md`.

## Contexto

- El bróker es el punto de entrada de los datos de las estaciones.
- La plataforma debe **crear, regenerar e invalidar credenciales** de estaciones desde la interfaz (`RF-134`, `RF-270` a `RF-272`) y restringir a cada estación a su propio tópico, con TLS (`RNF-09`).
- La primera fase genera ≈ 432.000 mensajes al mes.
- Un bróker administrado probablemente tiene costo por mensaje o conexión, y su capa gratuita "suele durar 12 meses" (`contextualizacion.md` §7.1).

## Opciones consideradas

Comparación detallada y costos en [`analisis_comparativo_stack.md`](../arquitectura/analisis_comparativo_stack.md) §3.

| Opción | Total a 24 meses | Resumen |
|--------|-----------------:|---------|
| **A. Mosquitto 2 propio** con *dynamic security* | $0 | Ligero; credenciales y ACL administrables por mensajes de control |
| **B. EMQX propio** | $0 | Autenticación y ACL contra PostgreSQL; más memoria |
| **C. Administrado, con 12 meses gratis** | $480.000 | Menos operación; dependencia del proveedor |
| **D. Administrado, todo pagado** | $960.000 (con 10 estaciones, $1.920.000) | Crece con los mensajes; supera el techo con unas 8 estaciones |

## Decisión

**Mosquitto 2 propio** en la VM de producción, con el plugin *dynamic security* y TLS en el puerto 8883. La API crea, regenera e invalida el usuario y la ACL de cada estación mediante los mensajes de control del bróker (`RQ-60`, `RQ-94`). La identidad de la estación se valida contra el usuario del bróker y no solo contra el tópico (`RQ-129`).

## Justificación y fuentes

1. **Criterio C1:** costo predecible y que no crece con los mensajes: $0 frente a $480.000 a $960.000 (plan de costos, `R-01`).
2. **Criterio C4:** autenticación y control de acceso por tópico por estación (`RNF-09`), con control de las credenciales dentro de la plataforma.
3. **Portabilidad (`RG-08`):** evita la dependencia de un proveedor y de los cambios de su plan gratuito.
4. **`documento_fundacional.md` §8.4:** Mosquitto con *dynamic security* es el candidato principal.

## Consecuencias

**Positivas:** costo fijo en $0; control de credenciales y ACL; funciona igual con datos simulados y reales.

**Negativas / pendientes**
- Hay que operar, monitorear y respaldar el bróker; la desconexión entre la API y el bróker debe detectarse (`PA-49`, `RQ-128`).
- **Falta validar** que *dynamic security* permita crear, regenerar e invalidar credenciales de forma fiable (`SPK-02`).
- **Plan alterno:** EMQX (B) y, como último recurso, un bróker administrado (C o D).
- Actualizar `R-10`.

## Aceptación

Pendiente de registrar en el acta del Release.
