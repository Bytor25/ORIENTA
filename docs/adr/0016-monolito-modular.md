# ADR-0016: Monolito modular con procesos separados

- Estado: Propuesta
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0004`, `ADR-0010`, `ADR-0014`, `R-01`, `R-04`, `RG-04`, `RG-08`, `RNF-11`

## Contexto

- Dos desarrolladores, un servidor y un presupuesto fijo de $2.000.000 COP a 24 meses.
- La ingesta de datos, la API pública y el entrenamiento de modelos tienen cargas muy distintas: una descarga o un entrenamiento no debe afectar la recepción de lecturas.
- Quien herede la plataforma debe poder operarla (`RG-04`).

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Monolito modular** (un solo código, varios procesos) | Un solo repositorio y base de código; un solo despliegue; separa cargas por proceso | Hay que respetar los límites entre módulos por disciplina |
| **B. Monolito en un solo proceso** | Lo más simple | Una exportación o un entrenamiento puede degradar la ingesta |
| **C. Microservicios** | Escalado y despliegue independientes | Más contenedores, memoria, *pipelines* y costo; complejidad operativa que dos personas no pueden sostener |

## Decisión

**Monolito modular**: un solo código de backend organizado por módulos de dominio (`estaciones`, `lecturas`, `alertas`, `cuentas`, `catalogo`, `formatos`, `exportacion`, `calibracion`, `configuracion`), **desplegado como tres procesos**: API, ingestor MQTT y *worker*. Reglas de dependencia: los routers no acceden a la base de datos; las consultas de lecturas pasan solo por el módulo `lecturas`; el control de rol es una dependencia de la API.

## Justificación y fuentes

1. **Escala del equipo y del producto:** la complejidad operativa de los microservicios no se justifica para dos personas y un servidor (`documento_fundacional.md` §8.5; `frontend_estructura.md` §0).
2. **Aislamiento de cargas** sin pagar el costo de los microservicios (`RNF-11`).
3. **Portabilidad (`RG-08`):** un solo `docker compose` con pocos contenedores se traslada de proveedor en horas.

## Consecuencias

**Positivas:** costo y complejidad mínimos; una sola base de código; trazabilidad simple (`ADR-0014`).

**Negativas / pendientes**
- Si el producto crece con otros equipos, habría que reevaluarlo con un ADR nuevo que reemplace a este y actualizar `RG-08` y el plan de costos.
- Las pruebas deben verificar los límites entre módulos (por ejemplo, que ningún router llame al repositorio directamente).

## Aceptación

Pendiente de registrar en el acta del Release.
