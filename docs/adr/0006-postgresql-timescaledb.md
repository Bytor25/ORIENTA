# ADR-0006: PostgreSQL con TimescaleDB autoalojado y modelo de lecturas en formato largo

- Estado: Propuesta (validar en `SPK-03`)
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `R-01`, `R-11`, `RNF-04`, `RN-39`, `RQ-18`, `RQ-82`, `RG-02`, criterios C1, C2 y C3

## Contexto

- Es el recurso que más crece: ≈ 168 millones de valores en 24 meses para 5 estaciones (`contextualizacion.md` §7.2).
- Hay que servir **gráficos de 2 años** (`RNF-04`) y conservar el histórico 24 meses.
- El presupuesto es de $2.000.000 COP y el servidor, de capa gratuita (`R-01`, `R-11`).
- Los sensores y variables deben poder ampliarse sin cambiar el código (`S-04`).
- Los datos de estaciones ocultas o eliminadas deben quedar fuera de toda consulta (`RN-39`).

## Opciones consideradas

Comparación detallada y costos en [`analisis_comparativo_stack.md`](../arquitectura/analisis_comparativo_stack.md) §4.

| Opción | Costo a 24 meses | Resumen |
|--------|-----------------:|---------|
| **A. PostgreSQL + TimescaleDB** (*Community*, autoalojado) | $0 | Compresión y agregados continuos nativos; una sola base |
| **B. PostgreSQL puro** con particiones y vistas materializadas | $0 | Funciona; hay que programar particiones, agregados y retención a mano |
| **C. PostgreSQL administrado** | > $2.880.000 | Excede el presupuesto y solo ofrece la edición Apache (sin compresión ni agregados continuos) |
| **D. Base de series de tiempo dedicada + base relacional** | $0 autoalojado | Dos sistemas que operar y respaldar |

## Decisión

**PostgreSQL con TimescaleDB** autoalojado (opción A), con las lecturas en una **hypertable en formato largo** (`estacion_id`, `sensor_id`, `variable_id`, `tiempo`, `valor`), agregados continuos por hora y por día, compresión de trozos de más de 7 días y retención de los datos crudos durante los 24 meses. El diseño completo está en [`modelo_datos.md`](../arquitectura/datos/modelo_datos.md).

## Justificación y fuentes

1. **Criterio C3:** series de tiempo y agregaciones eficientes por estación, variable y fecha (`contextualizacion.md` §7.3). Los agregados continuos y la compresión de TimescaleDB responden a ese criterio con una sola base.
2. **Criterio C1 y C2:** costo cero y ≈ 3,4 GB comprimidos (conservador, 5×) frente a hasta 200 GB de bloque *(por verificar)*.
3. **Formato largo:** agregar sensores o variables no cambia el esquema (`S-04`, `RQ-82`).
4. **Licencia:** la compresión y los agregados continuos son funciones de la *Timescale License*, disponibles en la edición *Community* autoalojada pero no en los servicios administrados de los grandes proveedores (`documento_fundacional.md` §8.1); por eso se autoaloja.

## Consecuencias

**Positivas:** una sola base de datos relacional y de series de tiempo; gráficos de 2 años con ≈ 730 puntos por serie; sin costo de licencia.

**Negativas / pendientes**
- Hay que operar y respaldar la base (`RG-05`); la restauración debe probarse antes de producción.
- **Falta validar con datos:** `SPK-03` debe cargar 168 millones de valores simulados y medir tamaño y tiempos.
- **Plan alterno:** si `SPK-03` falla, usar la opción B (mismo PostgreSQL con agregados a mano), que cabe en el almacenamiento.
- Las cifras de tamaño por valor y compresión son supuestos hasta medirlas.

## Aceptación

Pendiente de registrar en el acta del Release.
