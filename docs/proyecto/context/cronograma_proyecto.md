# Cronograma del proyecto (replanificación)

**Proyecto:** Plataforma web de monitoreo de calidad del aire con sensores de bajo costo (Rionegro) – IoT-Monitoring-System-UCO.
**Versión:** 1 (propuesta, pendiente del aval del director).
**Fecha de corte:** miércoles 2026-11-18.
**Fecha objetivo de entrega:** viernes **2027-01-08**, que cierra la primera semana de enero de 2027.
**Reemplaza a:** [documento_fundacional.md](documento_fundacional.md) §7.3 y §7.4 (entrega original `HT-09` el 2026-11-29).
**Se apoya en:** [plan_gestion_riesgos.md](plan_gestion_riesgos.md), [plan_gestion_recursos_costos.md](plan_gestion_recursos_costos.md), [riesgos_por_requisito.md](riesgos_por_requisito.md).

> **Cómo leer este documento.** Es un cronograma de **replanificación**: el plan original ya no cabe en las fechas y este reordena el trabajo restante en 8 Sprints semanales. Las fechas de los Sprints y los festivos salen del calendario; el **reparto del trabajo entre los dos estudiantes, los porcentajes de capacidad y el recorte de alcance son propuestas** que el director debe avalar.

---

## 1. Punto de partida (18 de noviembre)

### 1.1 Estado del repositorio

Lo que se ve en el código (`backend/` y `frontend/`) corresponde a un **prototipo**, no al esqueleto de la arquitectura del documento fundacional:

| Aspecto | En el repositorio | En el plan (documento fundacional) |
|---------|-------------------|-------------------------------------|
| Origen de los datos | Proveedores externos (`thingspeak_provider`, `ubidots_provider`, `mock_provider`) | Bróker MQTT propio + ingesta + PostgreSQL con TimescaleDB |
| Base de datos | No se encontró | PostgreSQL + TimescaleDB |
| Frontend | Next.js: panel, estaciones, detalle, alertas | React + Vite |
| Vistas | Panel, listado y detalle de estaciones, alertas, gráficos | 29 vistas vigentes (V-01 a V-36 con retiradas) |
| Autenticación, administración, exportación, analítica | No se encontró | V-01, V-05, V-06 a V-15, V-28, V-30, V-31, V-33 a V-36 |
| Pruebas | `backend/tests` (API, servicios, helpers) | Plan de pruebas v0.9 |

> **Esto es una lectura rápida del código, no una auditoría.** Si hay trabajo en otras ramas o fuera de `backend/` y `frontend/`, el punto de partida mejora. Conviene confirmarlo en la primera tarea del Sprint 08.

### 1.2 Consecuencia para el cronograma

El cronograma original ubicaba hoy la fase de **Release 04 (analítica) y el congelamiento del 22 de noviembre**. Con el estado actual, **faltan por construir** la ingesta MQTT, la base de datos de series de tiempo, la mayor parte de la administración, la exportación y la analítica. Con la nueva fecha de entrega quedan **ocho semanas** (incluida la actual) para todo ello, y dos de ellas con festivos y época de fin de año.

**Por eso este cronograma incluye un recorte de alcance explícito (sección 3).** Sin recorte, el riesgo `RG-07` (el alcance excede el tiempo) se materializa.

---

## 2. Supuestos y restricciones

| # | Supuesto o restricción | Estado |
|--:|------------------------|--------|
| 1 | "Primera semana de enero de 2027" se interpreta como el **viernes 8 de enero**, con desarrollo congelado antes (sección 5) | A confirmar con el director |
| 2 | Sprints de **1 semana** (lunes a domingo), como en el documento fundacional | Definido |
| 3 | Equipo: 2 estudiantes, **15 h/semana cada uno**, de las que 3 h son eventos de Scrum (12 h netas) | Del documento fundacional §7.5; por confirmar |
| 4 | **Festivos en Colombia:** martes 8 de diciembre, viernes 25 de diciembre y viernes 1 de enero. El lunes 11 de enero (Reyes) queda después de la entrega | Calendario |
| 5 | Capacidad reducida en los Sprints de fin de año (sección 4): se asume 50 % del 21 de diciembre al 3 de enero | **Supuesto; confirmar con los estudiantes y el calendario académico** |
| 6 | Se usa un solo entorno de producción y uno de pruebas en Oracle *Always Free* (escenario E1 del plan de costos) | Pendiente de `SPK-01` |
| 7 | Las estaciones reales pueden no estar listas (`RG-01`): se trabaja con el simulador y la primera estación real es un hito sin fecha (`HT-07`) | Dependiente de Electrónica |
| 8 | No hay velocidad medida en el repositorio: la estimación se hace por capacidad, no por puntos | A reemplazar con velocidad real desde el Sprint 09 |

---

## 3. Alcance priorizado (MoSCoW) y recorte propuesto

Los objetivos `OE3`, `OE4`, `OE5` y `OE6` son los que debe cumplir el producto mínimo (`documento_fundacional.md` §3.5). El resto entra según la capacidad.

| Prioridad | Qué entra | Vistas y requisitos | Sprint previsto |
|-----------|-----------|---------------------|-----------------|
| **Must 1: ingesta y datos** | Bróker, suscriptor, validación del contrato, simulador, base de datos con agregados, estados de estación | Ingesta MQTT, `RN-33` a `RN-37`, estado *NoData* | 09 y 10 |
| **Must 2: consulta pública** | Mapa, listado y detalle con gráficos de rangos largos | V-02, V-03, V-04 (`OE4`, `RQ-18`) | 10 |
| **Must 3: exportación** | Descarga CSV/JSON con *captcha* y límites | V-05 (`OE3`, `RQ-30`) | 11 |
| **Must 4: calibración mínima** | Selección de datos, emparejamiento por minuto, RLM y ANN, gráfica con R², exportación del modelo | V-30 (`OE6`, `PA-52`, `PA-54`) | 11 a 13 |
| **Must 5: acceso y administración de estaciones** | Inicio de sesión, recuperación de contraseña, crear y editar estaciones, credenciales en el bróker | V-01, V-10, V-14, V-06, V-28 (`RQ-01`, `RQ-60`) | 12 y 13 |
| **Should** | Deshabilitar, ocultar y eliminar estaciones; alertas y configuración | V-07, V-08, V-16, V-17, V-15 | 13 y 14 si hay capacidad |
| **Could** | Gestión de administradores y activación de cuenta; estaciones eliminadas; perfil y contraseña | V-33 a V-36, V-18, V-11, V-12, V-19, V-21 | Fuera de la entrega, salvo capacidad |
| **Won't (esta entrega)** | LoRa, bróker administrado, mejoras de analítica más allá del mínimo | `RQ-62`, `PA-51` | Fase posterior |

**Reglas del recorte**

1. **El primer administrador se crea con un comando de despliegue** (`RQ-125`). Eso permite entregar sin V-33 a V-36.
2. Si al cierre del Sprint 12 la velocidad real no alcanza, **primero sale lo *Should***, luego lo *Could*; solo después se discute un recorte de *Must 4* o *Must 5* con el director.
3. Todo cambio de alcance pasa por [gestion_cambios.md](gestion_cambios.md) con su impacto en fechas.

---

## 4. Capacidad disponible

| Sprint | Fechas | Factor de capacidad | Horas netas de los dos estudiantes | Observación |
|--------|--------|--------------------:|-----------------------------------:|-------------|
| 08 | 16 – 22 nov (restan 18 – 22) | 0,6 | ≈ 14 | Quedan tres días hábiles |
| 09 | 23 – 29 nov | 1,0 | 24 | |
| 10 | 30 nov – 6 dic | 1,0 | 24 | |
| 11 | 7 – 13 dic | 0,8 | ≈ 19 | Festivo martes 8 |
| 12 | 14 – 20 dic | 1,0 | 24 | |
| 13 | 21 – 27 dic | 0,5 | 12 | Festivo viernes 25; época de fin de año *(supuesto)* |
| 14 | 28 dic – 3 ene | 0,5 | 12 | Festivo viernes 1; época de fin de año *(supuesto)* |
| 15 | 4 – 10 ene | 1,0 | 24 | Entrega el viernes 8 |
| **Total** | | **6,4 semanas** | **≈ 153 h** | |

**Distribución sugerida** (`documento_fundacional.md` §7.5): 60 % desarrollo ≈ 92 h; 15 % pruebas ≈ 23 h; 15 % documentación y tesis ≈ 23 h; 10 % gestión ≈ 15 h.

**Advertencia.** ≈ 92 h de desarrollo entre dos personas es **poco** para ingesta, base de datos, tres vistas públicas, exportación, calibración con dos modelos y administración de estaciones. Por eso la sección 3 recorta y la sección 7 deja a la mitad del Sprint 15 como reserva. **Si los estudiantes pueden dedicar más horas, o si la época de fin de año no reduce su capacidad, el recorte se relaja.**

---

## 5. Cronograma por Sprint

**Pistas de trabajo (propuesta):** **A** = plataforma pública y administración (Estudiante 1); **B** = ingesta, despliegue y calibración (Estudiante 2). Cada Sprint tiene un objetivo comprobable.

| Sprint | Fechas | Objetivo | Pista A | Pista B | Entregable que se verifica |
|--------|--------|----------|---------|---------|-----------------------------|
| **08** | 18 – 22 nov | **Replanificar y decidir** | Presentar este cronograma y el MVP al director; auditar qué del prototipo se reutiliza; modelo de datos de lecturas (formato largo) | `SPK-01` y `SPK-02`: Oracle Always Free y Mosquitto; `docker-compose` con TimescaleDB y bróker | Cronograma y MVP aprobados (`HT-03r`); decisión de reutilizar o rehacer el prototipo; stack levantado en local |
| **09** | 23 – 29 nov | **Esqueleto funcional:** un dato simulado llega a la base y se ve en la web | API de lecturas sobre la base de datos; adaptar el listado actual a la BD | Suscriptor MQTT, validación del contrato (esquema), simulador, despliegue en `pruebas` | Mensaje simulado → MQTT → base de datos → pantalla (`HT-04r`) |
| **10** | 30 nov – 6 dic | **Consulta pública sobre datos reales de la BD** | V-02 mapa con color por nivel; V-04 detalle con gráficos y tabla | Estados de estación (*NoData*, *Inactive*…); agregados continuos; **prueba de carga de 2 años** (`RQ-18`); datos de prueba para la calibración | Mapa, listado y detalle sobre la BD; gráfico de 2 años dentro de `RNF-04`; **demo a los investigadores** (`HT-04b`) |
| **11** | 7 – 13 dic *(festivo martes 8)* | **Exportación y arranque de la calibración** | V-05: generación de archivos con *captcha*, límites, cola y vencimiento de 12 h (`RQ-30`, `RQ-33`) | V-30 base: selección de datos, emparejamiento por minuto (`RQ-103`), RLM, R² con división 70/30 (`RQ-104`) | Descarga funcionando; calibración con RLM sobre datos del simulador |
| **12** | 14 – 20 dic | **Acceso, administración y primera producción** | V-01 inicio de sesión, V-10 recuperación; V-14 crear estación y V-28 credenciales en el bróker (`RQ-60`, `RQ-61`) | V-30: ANN, comparación RLM contra ANN, exportación del modelo (`PA-54`, `RQ-113`); **despliegue en producción** y respaldos | Administrador crea una estación y esta publica; **producción en línea** (`HT-06r`) |
| **13** | 21 – 27 dic *(festivo viernes 25; 50 %)* | **Cerrar funcionalidades y congelar** | V-06 editar estación; V-07 deshabilitar o V-08 eliminar si hay capacidad | Alertas básicas (V-16) o la calibración restante; pruebas de seguridad (`RQ-01` en cada endpoint) | **Congelamiento de funcionalidades el jueves 24 de diciembre** (`HT-08r`) |
| **14** | 28 dic – 3 ene *(festivo viernes 1; 50 %)* | **Estabilizar y probar** | Pruebas de aceptación de las vistas; correcciones; manual de usuario | Pruebas de carga, seguridad y restauración de respaldo; plan de operación | Informe de pruebas v1; manuales v0.9 |
| **15** | 4 – 8 ene | **Entrega** | Solo corrección de defectos; informe final de pruebas | Documentación técnica y de despliegue; transferencia de cuentas y credenciales (`RG-04`) | **Entrega final del producto y la documentación el viernes 8 de enero** (`HT-09r`) |

### Diagrama de Gantt

```mermaid
gantt
    title Cronograma de replanificación (18 nov 2026 a 8 ene 2027)
    dateFormat YYYY-MM-DD
    axisFormat %d-%b

    section Gestión
    Sprint 08 Replanificar y decidir        :s08, 2026-11-18, 2026-11-22
    Sprint 09 Esqueleto funcional           :s09, 2026-11-23, 2026-11-29
    Sprint 10 Consulta pública              :s10, 2026-11-30, 2026-12-06
    Sprint 11 Exportación y calibración     :s11, 2026-12-07, 2026-12-13
    Sprint 12 Acceso y producción           :s12, 2026-12-14, 2026-12-20
    Sprint 13 Cierre y congelamiento        :s13, 2026-12-21, 2026-12-27
    Sprint 14 Estabilización                :s14, 2026-12-28, 2027-01-03
    Sprint 15 Entrega                       :s15, 2027-01-04, 2027-01-08

    section Pista A - plataforma
    Modelo de datos y API de lecturas       :a1, 2026-11-18, 2026-11-29
    Mapa, listado y detalle (V-02 a V-04)   :a2, 2026-11-30, 2026-12-06
    Exportación V-05                        :a3, 2026-12-07, 2026-12-13
    Acceso y estaciones (V-01, V-10, V-14)  :a4, 2026-12-14, 2026-12-20
    Editar y deshabilitar estaciones        :a5, 2026-12-21, 2026-12-24

    section Pista B - datos y calibración
    Decisiones de infraestructura y bróker  :b1, 2026-11-18, 2026-11-22
    Ingesta MQTT y simulador                :b2, 2026-11-23, 2026-11-29
    Estados, agregados y carga de 2 años    :b3, 2026-11-30, 2026-12-06
    Calibración base RLM                    :b4, 2026-12-07, 2026-12-13
    Calibración ANN y producción            :b5, 2026-12-14, 2026-12-20
    Alertas y pruebas de seguridad          :b6, 2026-12-21, 2026-12-24

    section Cierre
    Pruebas, manuales y plan de operación   :c1, 2026-12-28, 2027-01-05
    Corrección y entrega final              :c2, 2027-01-04, 2027-01-08

    section Hitos
    Cronograma y MVP aprobados              :milestone, h1, 2026-11-20, 0d
    Esqueleto funcional                     :milestone, h2, 2026-11-27, 0d
    Demo a investigadores                   :milestone, h3, 2026-12-04, 0d
    Producción en línea                     :milestone, h4, 2026-12-18, 0d
    Congelamiento de funcionalidades        :milestone, h5, 2026-12-24, 0d
    Entrega final                           :milestone, h6, 2027-01-08, 0d
```

---

## 6. Hitos

Los identificadores con `r` reprograman los del documento fundacional §7.4.

| ID | Fecha | Hito | Original | Criterio de cumplimiento |
|----|-------|------|----------|--------------------------|
| `HT-03r` | Vie 2026-11-20 | Cronograma y MVP aprobados por el director | 11-oct | Acta o respuesta registrada |
| `HT-04r` | Vie 2026-11-27 | Esqueleto funcional: un dato simulado llega a la base y se ve en la web | 11-oct | Prueba de extremo a extremo en `pruebas` |
| `HT-04b` | Vie 2026-12-04 | Demo a los investigadores: consulta pública sobre la base de datos | 25-oct | Demo realizada; gráfico de 2 años dentro de `RNF-04` |
| `HT-05r` | Vie 2026-12-04 | **Fecha límite** de los insumos de Ingeniería Ambiental (`PC-04`, `PA-24`, `PC-17`, `PC-19`) | 25-oct | Respuesta, o aplicación de la propuesta por defecto avalada por el director |
| `HT-06r` | Vie 2026-12-18 | Plataforma en producción con respaldo probado | 8-nov | `v0.x` en producción; restauración de respaldo probada |
| `HT-07` | Por definir (`PC-12`) | Primera estación real publicando datos | — | Lecturas reales con el mismo contrato. Ventana útil: 14 dic a 8 ene |
| `HT-08r` | **Jue 2026-12-24** | **Congelamiento de funcionalidades** | 22-nov | Todo el *Must* implementado; no entran funcionalidades nuevas |
| `HT-09r` | **Vie 2027-01-08** | **Entrega final del producto y la documentación técnica** | 29-nov | `v1.0.0`; manuales, informe de pruebas y plan de operación |
| `HT-10` | Por definir | Aval del director y presentación al comité de currículo | — | Aval registrado |

---

## 7. Colchón y ruta crítica

**Ruta crítica:** decisión de infraestructura y bróker (S08) → ingesta MQTT y base de datos (S09) → consulta pública (S10) → calibración (S11 a S12) → producción (S12) → congelamiento (S13) → pruebas (S14) → entrega (S15).

**Colchón.**
- Sprint 15 es **solo corrección y entrega**: no se planifican historias nuevas.
- Entre el congelamiento (24 dic) y la entrega (8 ene) hay **dos Sprints** con 50 % y 100 % de capacidad. Si un hito anterior se atrasa una semana, se consume este colchón antes de mover la fecha de entrega.
- Si el colchón se agota, la salida es recortar (sección 3), no mover la entrega.

**Dependencias externas sin fecha firme**

| Dependencia | Responsable | Fecha límite en este cronograma | Si no llega |
|-------------|-------------|---------------------------------|-------------|
| Frecuencia de envío y sincronización de relojes (`PC-03`) | Electrónica | 4 dic | Se asume 30 s con NTP en el simulador; se documenta (`RQ-127`, `RQ-103`) |
| Contrato MQTT validado (`PC-02`) | Electrónica | 27 nov | Se avanza con el contrato v0.1 y se aísla en V-27 (`RG-18`) |
| Umbrales e ICA (`PC-04`, `PA-24`, `PA-56`) | Ambiental | 4 dic | Propuesta por defecto (Resolución 2254 de 2017) avalada por el director |
| Modelos mínimos y exportación (`PA-52`, `PA-54`) | Director y Ambiental | 4 dic | Se entrega RLM y ANN con exportación en JSON y `.keras` |
| Primera estación real (`PC-12`, `HT-07`) | Electrónica | Sin fecha | Se entrega con el simulador y se documenta la integración pendiente |
| Titular de cuentas y pagador (`PC-06`, `PC-07`) | Director | 11 dic | El director queda como responsable provisional de la operación (`RG-04`) |

---

## 8. Cambios que este cronograma obliga a registrar

| # | Documento | Cambio |
|--:|-----------|--------|
| 1 | `gestion_cambios.md` | Nuevo `GC-xxx`: replanificación de `HT-03` a `HT-09`, con la nueva fecha de entrega |
| 2 | `documento_fundacional.md` §7.3 y §7.4 | Reemplazar por esta versión o remitir a este documento |
| 3 | `plan_gestion_riesgos.md` | Agregar riesgos nuevos (tabla siguiente); reevaluar `RG-07` como crítico |
| 4 | `plan_gestion_recursos_costos.md` | Confirmar que el inicio de los 24 meses de operación coincide con `HT-06r` (producción) o con `HT-09r` (`R-02`, `PC-07`) |

**Riesgos nuevos propuestos** (probabilidad e impacto según `plan_gestion_riesgos.md` §3):

| ID provisional | Riesgo | Prob. | Impacto | Respuesta |
|----------------|--------|:-----:|:-------:|-----------|
| `RC-01` | El estado real del código (prototipo con proveedores externos, sin base de datos ni MQTT) está lejos del plan y la reconstrucción consume la capacidad | A | A | Auditoría en el Sprint 08; decidir reutilizar o rehacer antes del 22 de nov; recorte de la sección 3 |
| `RC-02` | La capacidad de los estudiantes baja en diciembre y enero (vacaciones, evaluaciones, festivos) | A | M | Confirmar horas por Sprint; ajustar factores de la sección 4; congelar el 24 de dic |
| `RC-03` | La fecha de entrega depende de que el director y el comité estén disponibles en enero (`HT-10`) | M | M | Acordar con el director la fecha del aval antes del 11 de dic |
| `RC-04` | Los Sprints 13 y 14 con 50 % de capacidad no alcanzan para las pruebas y los manuales | M | A | Escribir manuales y plan de pruebas **durante** los Sprints 11 y 12, no al final |

---

## 9. Seguimiento

- **Sprint Review:** viernes de cada semana; incluye el estado de riesgos críticos y la desviación contra este cronograma.
- **Indicador de salud:** horas netas ejecutadas contra las del cuadro de la sección 4, y número de historias *Must* terminadas contra las previstas.
- **Punto de decisión del 11 de diciembre** (cierre del Sprint 11): con la velocidad medida en los Sprints 09 a 11, se confirma o se recorta lo *Should* y *Must 5*.
- **Punto de decisión del 24 de diciembre:** congelamiento. Todo lo que no esté hecho pasa a la lista "fase posterior" del informe final.

---

## 10. Decisiones pendientes para el director

| # | Decisión | Propuesta del equipo |
|--:|----------|----------------------|
| 1 | Fecha de entrega: viernes 8 de enero de 2027 | Aprobar |
| 2 | Recorte de alcance de la sección 3 (*Should* y *Could* fuera de la entrega salvo capacidad) | Aprobar |
| 3 | Fecha del aval del director y de la presentación al comité (`HT-10`) | Acordar antes del 11 de diciembre |
| 4 | Reutilizar el prototipo actual o rehacer la ingesta y la base de datos | Reutilizar la interfaz y rehacer la fuente de datos |
| 5 | Titular de cuentas, pagador y fecha de inicio de los 24 meses (`PC-06`, `PC-07`) | Definir antes del 11 de diciembre |
| 6 | Confirmar horas por semana de los estudiantes y la disponibilidad en diciembre y enero | Confirmar esta semana |
