# Análisis comparativo de stack, bróker y base de datos

**Proyecto:** Plataforma web de monitoreo de calidad del aire (IDI-FR-05).
**Historia:** HU-1.2.3 *Arquitectura, modelo de datos y selección del stack*.
**Versión:** 1 (propuesta, pendiente de aceptación del PO).
**Fecha:** 2026-11-18.
**Insumos:** `contextualizacion.md` §7 (costos, volumen y criterios del stack), `documento_fundacional.md` §8, `plan_gestion_recursos_costos.md` (precios de referencia y escenarios) y el estado del repositorio al 2026-11-18.
**Decisiones que sustenta:** [`ADR-0004`](../adr/0004-backend-python-fastapi.md), [`ADR-0005`](../adr/0005-frontend-nextjs-reutilizacion.md), [`ADR-0006`](../adr/0006-postgresql-timescaledb.md), [`ADR-0007`](../adr/0007-broker-mqtt-mosquitto-propio.md), [`ADR-0008`](../adr/0008-visualizacion-recharts.md), [`ADR-0009`](../adr/0009-despliegue-oracle-always-free.md), [`ADR-0010`](../adr/0010-tareas-en-segundo-plano.md), [`ADR-0016`](../adr/0016-monolito-modular.md).

> **Cómo leer las cifras.** Los precios unitarios son los **supuestos de referencia** de `plan_gestion_recursos_costos.md` (USD 1 = $4.000 COP, por verificar). **Ninguna alternativa se ha medido todavía**: los spikes `SPK-01` a `SPK-04` siguen sin ejecutarse. Este análisis es documental; la sección 8 dice qué falta validar y qué criterio hace cambiar la decisión.

---

## 1. Método

1. Se parte de los **criterios de `contextualizacion.md` §7.3**, que son los que debe cumplir el stack.
2. Para cada decisión se listan las alternativas, se proyecta el **costo a 24 meses** y se evalúa contra los criterios.
3. Se elige la alternativa que cumple los criterios con el menor costo operativo y de mantenimiento para un equipo de dos personas.
4. Cada elección queda en un ADR con su justificación.

**Criterios (§7.3)**

| ID | Criterio |
|----|----------|
| C1 | Costo mensual predecible y compatible con `R-01`, incluido el crecimiento de la base de datos |
| C2 | Funciona dentro de los límites de las máquinas virtuales de Oracle Cloud *Always Free* (`R-11`) |
| C3 | Soporte para series de tiempo o, al menos, índices y agregaciones eficientes por estación, variable y fecha |
| C4 | Bróker MQTT con autenticación por estación y control de acceso por tópico (`RNF-09`) |
| C5 | Bibliotecas de aprendizaje automático compatibles con la máquina de Oracle y exportación de modelos |
| C6 | Mantenible por un equipo pequeño y por quien herede la plataforma |
| C7 | Conocimiento previo del equipo en las tecnologías |

---

## 2. Datos de entrada

| Dato | Valor | Fuente |
|------|-------|--------|
| Estaciones (primera fase) | 5, con un mensaje cada 30 s y 16 valores por mensaje | `contextualizacion.md` §7.2 (intervalo por confirmar, `PC-03`) |
| Mensajes al mes | 432.000 | ídem |
| Valores en 24 meses | ≈ 168,2 millones | 5 × 2.880 × 16 × 730 |
| Almacenamiento sin comprimir | ≈ 16,8 GB | 100 bytes por valor *(supuesto)* |
| Almacenamiento comprimido (conservador, 5×) | ≈ 3,4 GB | *(supuesto; medir en `SPK-03`)* |
| Presupuesto | $2.000.000 COP a 24 meses; techo operativo $1.700.000 con reserva del 15 % | `R-01` |
| Plan gratuito de Oracle | Hasta 4 OCPU y 24 GB de RAM; hasta 200 GB de bloque *(verificar)* | `documento_fundacional.md` §8.3 |

---

## 3. Bróker MQTT: administrado frente a propio (`ADR-0007`)

El bróker es el punto de entrada de los datos (`R-10`). Debe **crear, regenerar e invalidar credenciales** de estaciones desde la plataforma (`RF-134`, `RF-270` a `RF-272`) y restringir a cada estación a su tópico (`RNF-09`).

### 3.1 Costo proyectado a 24 meses

| Opción | Costo mensual | Total a 24 meses | Condición |
|--------|--------------:|-----------------:|-----------|
| **A. Mosquitto 2 propio**, con *dynamic security*, en la VM de Oracle | $0 | **$0** | Consume CPU y RAM de la VM; hay que operarlo y respaldarlo |
| **B. EMQX propio** | $0 | **$0** | Más consumo de memoria *(supuesto)*; tablero propio; autenticación contra PostgreSQL |
| **C. Bróker administrado, con 12 meses gratis** | $0 en meses 1–12; $40.000 en 13–24 | **$480.000** | USD 10 por cada 432.000 mensajes al mes, lineal *(supuesto)*; la capa gratuita "suele durar 12 meses" (`contextualizacion.md` §7.1) |
| **D. Bróker administrado, todo pagado** | $40.000 | **$960.000** | Caso conservador sin capa gratuita |
| D con 10 estaciones | $80.000 | $1.920.000 | Supera el techo operativo de $1.700.000 |

### 3.2 Evaluación contra los criterios

| Criterio | A. Mosquitto propio | B. EMQX propio | C/D. Administrado |
|----------|:-------------------:|:--------------:|:-----------------:|
| C1 costo predecible | ✔ ($0 y no crece con los mensajes) | ✔ | ◐ (crece con los mensajes; capa gratuita temporal) |
| C2 límites de Oracle | ✔ (ligero) | ◐ (más memoria) | ✔ (no usa la VM) |
| C4 credenciales y ACL por estación desde la plataforma | ✔ (*dynamic security* por mensajes de control) | ✔ (ACL contra PostgreSQL) | ◐ (depende de la API del proveedor) |
| C6 mantenimiento | ◐ (se opera y se respalda) | ◐ (más piezas) | ✔ (lo opera el proveedor) |
| Dependencia de un proveedor (`RG-08`) | Ninguna | Ninguna | Alta |

**Resultado:** **A. Mosquitto propio.** Es el único que no crece con las estaciones y que mantiene el control de las credenciales dentro de la plataforma. **Qué lo invalida:** si `SPK-02` muestra que *dynamic security* no permite crear, regenerar e invalidar credenciales de forma fiable desde la API, se pasa a EMQX (B) y, como último recurso, a un administrado (C), con el costo de la sección 3.1. El mismo criterio ya está en `RQ-60` y `RQ-94` de la matriz de riesgos.

> **Diferencia con `R-10`.** `contextualizacion.md` dice que el bróker es "administrado". Esta elección lo cambia; `R-10` debe actualizarse si el PO acepta el `ADR-0007`.

---

## 4. Base de datos: relacional frente a series de tiempo (`ADR-0006`)

Es el recurso que más crece con el tiempo (§7.1). Hay que servir **gráficos de hasta 2 años** (`RNF-04`, `RQ-18`) y conservar el histórico durante 24 meses.

### 4.1 Costo y almacenamiento proyectados a 24 meses

| Opción | Costo a 24 meses | Almacenamiento a 24 meses (5 estaciones) | Observaciones |
|--------|-----------------:|-----------------------------------------:|---------------|
| **A. PostgreSQL + TimescaleDB** (edición *Community*, autoalojada) | **$0** | ≈ 3,4 GB comprimido | Compresión, agregados continuos y retención con políticas; sigue siendo PostgreSQL para el modelo relacional |
| **B. PostgreSQL sin extensión** (relacional puro), con particiones nativas y vistas materializadas | **$0** | ≈ 16,8 GB sin comprimir | Hay que programar a mano la creación de particiones, los agregados y la retención |
| **C. PostgreSQL administrado** en un proveedor grande | **> $2.880.000** (más de USD 30 al mes × 24) | Variable | **Excede el presupuesto** (`documento_fundacional.md` §8.3, opción D) y **solo ofrece la edición Apache** de TimescaleDB, sin compresión ni agregados continuos |
| **D. Base de series de tiempo dedicada** (por ejemplo InfluxDB) + base relacional aparte | $0 autoalojado | Similar a A | **Dos sistemas** que operar, respaldar y consultar; los datos de estaciones, alertas y cuentas siguen necesitando una base relacional |

> El costo de TimescaleDB como servicio en la nube no está cotizado en el repositorio; no se incluye como alternativa. Sería necesario cotizarlo si Oracle no concede la VM.

### 4.2 Evaluación contra los criterios

| Criterio | A. PostgreSQL + TimescaleDB | B. PostgreSQL puro | C. Administrado | D. Series de tiempo + relacional |
|----------|:---------------------------:|:------------------:|:---------------:|:--------------------------------:|
| C1 costo predecible | ✔ | ✔ | ✘ | ✔ |
| C2 límites de Oracle | ✔ (3,4 GB frente a 200 GB) | ✔ (16,8 GB) | ✔ (no usa la VM) | ◐ (dos procesos) |
| C3 series de tiempo y agregaciones | ✔ (agregados continuos y compresión nativos) | ◐ (agregados a mano) | ◐ (sin compresión ni agregados continuos) | ✔ |
| C6 mantenimiento | ✔ (una sola base) | ✔ (una sola base) | ✔ | ✘ (dos bases) |
| Modelo relacional de estaciones, cuentas y alertas | ✔ | ✔ | ✔ | ✘ (requiere otra base) |

**Resultado:** **A. PostgreSQL + TimescaleDB autoalojado**, con modelo de lecturas en **formato largo** (`ADR-0006`). Cumple C3 sin pagar y sin añadir un segundo sistema. **Qué lo invalida:** si `SPK-03` muestra que la compresión o los agregados continuos no cumplen `RNF-04` con 168 millones de valores, la alternativa de menor cambio es **B** (mismo PostgreSQL, agregados a mano), que cabe en el almacenamiento aunque dé más trabajo de mantenimiento. La estrategia de agregación y retención está en [`datos/modelo_datos.md`](datos/modelo_datos.md) §6.

---

## 5. Frontend: reutilizar Next.js frente a rehacer con Vite (`ADR-0005`)

El repositorio contiene un **prototipo en Next.js 16 con React 19, Tailwind y Recharts**, con panel, listado y detalle de estaciones, alertas y gráficos. El plan original proponía React + Vite.

| Opción | A favor | En contra | Costo a 24 meses |
|--------|---------|-----------|------------------|
| **A. Reutilizar Next.js** | Ya existen pantallas y componentes; ahorra horas en un cronograma con unas 153 h netas (`cronograma_proyecto.md` §4) | Un proceso Node más en producción; las vistas públicas se renderizan en servidor o en el cliente según el caso; hay código duplicado por reorganizar | $0 (usa la VM; memoria *a medir*) |
| **B. Rehacer con React + Vite** (plan original) | Archivos estáticos sin proceso Node; estructura documentada en `frontend_estructura.md` | Rehacer lo ya construido; consume horas que el cronograma no tiene | $0 |

**Resultado:** **A. Reutilizar Next.js** (decisión del equipo del 2026-11-18). Los requisitos no piden posicionamiento en buscadores, pero Next.js no lo impide. **Condiciones:** se ejecuta como contenedor `standalone` detrás del proxy; se mantiene TypeScript estricto; se reorganiza el código duplicado (ver [`arquitectura.md`](arquitectura.md) §9). **Qué lo invalida:** si el contenedor de Next.js consume más memoria de la prevista en la VM de producción o complica el despliegue, se evalúa exportarlo como sitio estático.

---

## 6. Otras elecciones del stack

| Elección | Alternativas | Resultado | ADR |
|----------|--------------|-----------|-----|
| **Backend** | Python con FastAPI (ya en el repositorio); Node.js (NestJS); Django | **Python 3.12 + FastAPI**: ya existe el prototipo con pruebas; un solo lenguaje para API, ingesta MQTT, simulador y aprendizaje automático (scikit-learn); Pydantic valida los mensajes y FastAPI genera el OpenAPI | `ADR-0004` |
| **Gráficas** | Recharts (ya en el prototipo); Apache ECharts; Grafana; Matplotlib | **Recharts** en el frontend para el MVP, detrás de un componente propio. La API entrega series agregadas (máximo ≈ 1.500 puntos por serie), un volumen con el que un gráfico SVG es adecuado. Se cambia a ECharts si `SPK-04` muestra lentitud | `ADR-0008` |
| **Despliegue** | Oracle *Always Free* (A1); VPS x86; infraestructura UCO; PaaS | **Oracle *Always Free*** como principal y VPS como respaldo, todo en contenedores | `ADR-0009` |
| **Tareas en segundo plano** | Cola sobre PostgreSQL (*procrastinate*); Celery o Dramatiq con Redis; proceso propio | **Cola sobre PostgreSQL** con un proceso *worker*: evita un servicio más (Redis). Se reevalúa si `SPK-05` no cumple | `ADR-0010` |
| **Estilo de arquitectura** | Monolito modular; microservicios | **Monolito modular** con procesos separados (API, ingesta, *worker*) | `ADR-0016` |

---

## 7. Evaluación del stack elegido frente a los criterios de `contextualizacion.md` §7.3

| Criterio | Stack elegido | Evaluación | Evidencia o pendiente |
|----------|---------------|:----------:|-----------------------|
| C1 Costo predecible | Todo autoalojado en Oracle *Always Free* | ✔ | $0 a 24 meses en el escenario base; hasta $144.000 con dominio propio y respaldo externo (`plan_gestion_recursos_costos.md` §4, E1 y E2) |
| C2 Límites de Oracle | Mosquitto, TimescaleDB, API, Next.js y *worker* en la VM | ◐ | Almacenamiento: 3,4 GB frente a 200 GB. Memoria estimada en [`arquitectura.md`](arquitectura.md) §8. **Pendiente: `SPK-01` (verificar límites vigentes y capacidad de crear la VM)** |
| C3 Series de tiempo | TimescaleDB | ✔ (por diseño) | **Pendiente: `SPK-03` y prueba de carga de 2 años** |
| C4 Credenciales por estación | Mosquitto con *dynamic security* | ◐ | **Pendiente: `SPK-02`** |
| C5 Aprendizaje automático | scikit-learn (RLM y ANN), PyTorch solo si hace falta | ◐ | Exportación (`.keras` y formato de los demás modelos) sin cerrar (`PA-54`, `SPK-06`) |
| C6 Mantenimiento | Monolito modular, contenedores, una sola base de datos | ✔ | Documentación en `docs/` y manual de operación |
| C7 Conocimiento previo | Python y React/TypeScript | ◐ | Confirmado por el prototipo existente (FastAPI, Next.js, Recharts). **No hay evidencia en el repositorio del conocimiento del equipo en MQTT ni TimescaleDB: confirmar con el equipo** |

**Resumen de costo del stack elegido a 24 meses**

| Escenario | Total | Holgura frente al techo de $1.700.000 |
|-----------|------:|--------------------------------------:|
| E1: Oracle gratuito + Mosquitto | $0 | $1.700.000 |
| E2: E1 + dominio propio + respaldo externo | $144.000 | $1.556.000 |
| E3: respaldo (VPS + Mosquitto) | $768.000 | $932.000 |

La operación **cabe en el presupuesto** en los tres escenarios.

---

## 8. Lo que no está validado

| Pendiente | Spike | Qué se valida | Si falla |
|-----------|-------|---------------|----------|
| Oracle concede la VM y los límites son los esperados | `SPK-01` | Crear la VM A1, medir CPU, memoria y disco | Pasar al VPS (E3) |
| Credenciales por estación en Mosquitto | `SPK-02` | Crear, regenerar e invalidar credenciales y ACL por mensajes de control | EMQX o bróker administrado |
| TimescaleDB con el volumen del proyecto | `SPK-03` | Cargar 168 M de valores simulados; medir tamaño comprimido y tiempo de las consultas de 2 años | PostgreSQL puro con agregados a mano |
| Recharts con las series agregadas | `SPK-04` | Gráfico de 2 años y comparación de sensores en celular | Cambiar a ECharts |
| Tareas en segundo plano | `SPK-05` | Exportación cancelable y entrenamiento con límites | Celery con Redis |
| Exportación de modelos | `SPK-06` | RLM en JSON, ANN en `.keras` u ONNX, importación | Reducir la lista de modelos (`PA-54`) |

Los spikes deben ejecutarse en el Sprint 08 y el Sprint 09 del cronograma de replanificación (`cronograma_proyecto.md` §5).
