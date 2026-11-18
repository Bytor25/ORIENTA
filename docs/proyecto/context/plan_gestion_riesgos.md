# Plan de gestión de riesgos

**Proyecto:** Plataforma web de monitoreo de calidad del aire con sensores de bajo costo (Rionegro) – IoT-Monitoring-System-UCO.
**Versión:** 1 (propuesta, pendiente del aval del director).
**Fecha:** 2026-11-18.
**Documentos de los que depende:**
- [contextualizacion.md](contextualizacion.md) §8: riesgos `RG-01` a `RG-14`.
- [documento_fundacional.md](documento_fundacional.md) §1 (roles), §7 (cronograma) y §9: riesgos `RG-15` a `RG-19`.
- [riesgos_por_requisito.md](riesgos_por_requisito.md): matriz de riesgos por requisito (`RQ-xx`), que es el **registro detallado** de este plan.
- [contexto_azure_devops.md](contexto_azure_devops.md): tipo de work item `Riesgo`.
- [gestion_cambios.md](gestion_cambios.md): control de cambios de los documentos.

> **Marcas de este documento.** Lo que figura como *Propuesta* son decisiones que este plan toma por defecto y que el director debe avalar. Los valores con *(por confirmar)* no están definidos en ningún otro documento del repositorio.

---

## 1. Propósito y alcance

Este plan define **cómo** se identifican, evalúan, responden, vigilan y cierran los riesgos del proyecto hasta la entrega del producto (`HT-09`, 29 de noviembre de 2026) y **cómo se transfieren** a quien opere la plataforma durante los 24 meses posteriores (`RG-04`, `R-02`).

Cubre tres familias de riesgos, que viven en documentos distintos:

| Familia | Qué cubre | Dónde está el detalle | Prefijo |
|---------|-----------|-----------------------|---------|
| **Riesgos de proyecto** | Alcance, cronograma, costos, equipo, dependencias de terceros | `contextualizacion.md` §8 y `documento_fundacional.md` §9 | `RG-xx` |
| **Riesgos de producto o requisito** | Seguridad, rendimiento, datos, usabilidad por vista y requisito funcional | `riesgos_por_requisito.md` | `RQ-xx` |
| **Riesgos de operación** | Costos, continuidad y propiedad de cuentas durante los 24 meses | `RG-02`, `RG-04`, `RG-05`, `RG-08` y el plan de operación | `RG-xx` |

Este plan **no repite** las tablas de esos documentos. Define las reglas comunes y mantiene la lista corta de riesgos críticos (sección 8).

---

## 2. Metodología

### 2.1 Proceso

```
Identificar -> Evaluar -> Elegir respuesta -> Registrar -> Vigilar -> Cerrar o transferir
     ^                                                         |
     +---------------- revisión en cada Sprint ----------------+
```

| Paso | Qué se hace | Cuándo | Herramienta |
|------|-------------|--------|-------------|
| Identificar | Revisar cada requisito, decisión de arquitectura, dependencia externa y cambio de alcance | Refinamiento de cada historia; Sprint Planning; reuniones con el director | Lista de verificación (sección 2.2) |
| Evaluar | Asignar probabilidad e impacto y calcular la exposición | Al registrar y en cada revisión | Escala de la sección 3 |
| Elegir respuesta | Decidir entre evitar, mitigar, transferir o aceptar | Al evaluar | Sección 5 |
| Registrar | Crear o actualizar el work item `Riesgo` | Mismo día | Azure Boards (`RG-xx`); matriz `RQ-xx` en el repositorio |
| Vigilar | Revisar disparadores y estado | Cada Sprint (sección 7) | Consulta "Riesgos activos por impacto" |
| Cerrar o transferir | Cerrar si dejó de aplicar; transferir los vigentes al plan de operación | Al cerrar el Sprint o el Release; entrega final | Estados de la sección 6 |

### 2.2 Técnicas de identificación

1. **Revisión por requisito:** cada `RF` se revisa contra las categorías de la sección 4. Es la técnica que produjo `riesgos_por_requisito.md`.
2. **Revisión de dependencias externas:** Ingeniería Electrónica (contrato MQTT, frecuencia de envío, relojes), Ingeniería Ambiental (umbrales, ICA, calibración), proveedores de nube y correo.
3. **Revisión de cambios:** todo cambio de alcance o requisito aprobado según [gestion_cambios.md](gestion_cambios.md) pasa por la pregunta: *¿crea, modifica o retira algún riesgo?* Si sí, se actualiza la matriz y se anota en la columna *Cambio*.
4. **Revisión retrospectiva:** en cada Retrospectiva se pregunta qué estuvo a punto de fallar y no estaba registrado.
5. **Spikes de validación técnica (`SPK-xx`):** cada uno se justifica con un riesgo y debe cerrarlo o reducirlo.

---

## 3. Escala de evaluación

Se conserva la escala de tres niveles de `riesgos_por_requisito.md` y se le **agrega una puntuación numérica** para ordenar riesgos del mismo nivel.

### 3.1 Probabilidad e impacto

| Nivel | Valor | Probabilidad | Impacto |
|-------|:-----:|--------------|---------|
| Alta (A) | 3 | Es muy probable que ocurra durante el desarrollo u operación | Compromete un objetivo específico, la seguridad, los datos o el presupuesto |
| Media (M) | 2 | Puede ocurrir | Degrada una funcionalidad o exige retrabajo importante |
| Baja (B) | 1 | Poco probable | Molestia o corrección menor |

### 3.2 Exposición y zonas

**Exposición = valor de probabilidad × valor de impacto** (de 1 a 9).

| Exposición | Combinaciones | Zona | Regla de gestión |
|:----------:|---------------|------|------------------|
| 9 | A × A | **Crítica** | Respuesta y responsable obligatorios desde que se identifica; se informa al director en la siguiente Review; revisión semanal |
| 6 | A × M, M × A | **Alta** | Respuesta obligatoria antes de que termine el Sprint siguiente; revisión en cada Sprint |
| 3 a 4 | M × M, A × B, B × A | **Media** | Respuesta registrada; revisión en cada Release |
| 1 a 2 | M × B, B × M, B × B | **Baja** | Se acepta o se cubre con prácticas normales; revisión al cierre del proyecto |

*(Propuesta.)* La zona crítica y la alta no se pueden aceptar sin decisión escrita del director.

### 3.3 Apetito de riesgo

Por la naturaleza del proyecto (criticidad baja, presupuesto fijo, tiempo cerrado) se proponen estos umbrales:

| Dimensión | Postura | Razón |
|-----------|---------|-------|
| Seguridad y datos personales | **Baja tolerancia** | Ley 1581 de 2012; administración de estaciones y credenciales |
| Presupuesto | **Baja tolerancia** | $2.000.000 COP en 24 meses, con reserva del 15 % (`R-01`) |
| Alcance y cronograma | **Tolerancia media:** se recorta alcance antes que fecha | Fecha de entrega y calendario académico (`R-03`) |
| Disponibilidad de la plataforma | **Tolerancia alta** | Criticidad baja; no es un sistema de seguridad |
| Pérdida de datos por desconexión de una estación | **Aceptada** (`RG-14`, `RN-34`) | Decisión de diseño documentada |

---

## 4. Categorías de riesgo

Para clasificar y buscar. Cada riesgo nuevo se marca con una categoría principal.

| Categoría | Ejemplos en el proyecto |
|-----------|-------------------------|
| Alcance y requisitos | `RG-03`, `RG-07`, `RQ-102`, `RQ-110` |
| Cronograma y capacidad | `RG-07`, `RG-15` (fundacional) |
| Costos e infraestructura | `RG-02`, `RG-08`, `RQ-04`, `RQ-30` |
| Dependencia de terceros | `RG-01`, `RG-17` (fundacional), `RG-18`, `RQ-127` |
| Seguridad | `RQ-01`, `RQ-05`, `RQ-55`, `RQ-125`, `RQ-129` |
| Datos y privacidad | `RG-05`, `RQ-15`, `RQ-52`, `RQ-121` |
| Rendimiento | `RQ-18`, `RQ-146` |
| Calidad y validez científica | `RG-06`, `RG-11`, `RQ-103`, `RQ-104`, `RQ-133` |
| Operación y continuidad | `RG-04`, `RG-17` (contextualización), `RQ-35` |
| Equipo y gobierno | `RG-19` |

---

## 5. Estrategias de respuesta

Cada riesgo debe declarar **una** estrategia principal. Hasta ahora la matriz las deja implícitas; desde esta versión se hacen explícitas.

| Estrategia | Cuándo usarla | Ejemplo del proyecto |
|------------|---------------|----------------------|
| **Evitar** | Se elimina la causa cambiando el alcance o el diseño | Retirar V-29 (fuentes de referencia) y V-32 (modelos) eliminó `RQ-95` a `RQ-101` y `RQ-112`, `RQ-114`, `RQ-115` |
| **Mitigar** | Se reduce probabilidad o impacto | Filtro único por estado y rol en el servidor para `RQ-15`, `RQ-23`, `RQ-36` |
| **Transferir** | Otra parte asume el riesgo o la decisión | Elección de la referencia y los datos de calibración, que asume el investigador (`RG-11`); servicios administrados para correo y *captcha* |
| **Aceptar** | Costo de responder mayor que el impacto, o no hay alternativa | Pérdida de datos durante desconexiones (`RG-14`, `RQ-145`) |

**Respuesta de contingencia:** para cada riesgo de zona crítica o alta se define además qué se hace **si ocurre** y qué señal lo activa (*disparador*). Está en la sección 8.

**Riesgo residual:** lo que queda después de aplicar la respuesta. Se estima con los mismos niveles A/M/B, en la columna *Residual* de la sección 8.

---

## 6. Registro y estados

### 6.1 Dónde se registra

| Registro | Contenido | Fuente de verdad |
|----------|-----------|------------------|
| Work item `Riesgo` en Azure Boards | Un riesgo por item, con `Probabilidad`, `Impacto`, `Respuesta`, `Disparador` | Para los `RG-xx` y para los `RQ-xx` de zona crítica o alta |
| `riesgos_por_requisito.md` | Matriz completa por requisito | Para todos los `RQ-xx`; es el texto de referencia |
| Este plan | Reglas, roles y lista de riesgos críticos | Reglas de gestión |

*(Propuesta.)* Los `RQ-xx` de zona media o baja se quedan solo en la matriz. Los `RQ-xx` de zona crítica o alta se cargan como work item y reciben un `RG-xx` a partir de `RG-20`, como ya prevé la matriz.

### 6.2 Estados

Los de Azure DevOps (`contexto_azure_devops.md`): **Identificado → Monitoreado → Materializado → Cerrado**. Reglas de transición:

| Estado | Significado | Se pasa al siguiente cuando |
|--------|-------------|-----------------------------|
| Identificado | Registrado y evaluado; la respuesta puede estar pendiente | Hay respuesta aprobada, responsable asignado y disparador definido |
| Monitoreado | Respuesta aplicada o en curso; se vigila el disparador | El disparador se cumple (**Materializado**) o el riesgo deja de aplicar (**Cerrado**) |
| Materializado | El riesgo ocurrió; se ejecuta la contingencia | Se resuelve el efecto (pasa a **Cerrado**) o se convierte en una decisión de alcance o plan |
| Cerrado | Ya no aplica, se resolvió o se transfirió | Se registra el motivo y la fecha; el identificador no se reutiliza |

### 6.3 Campos mínimos por riesgo

`ID`, `Riesgo`, `Categoría`, `Probabilidad`, `Impacto`, `Exposición`, `Estrategia`, `Respuesta`, `Disparador`, `Contingencia`, `Responsable`, `Estado`, `Fecha de última revisión`, `Residual`, `Relacionado`.

> **Pendiente de alineación.** La matriz actual tiene `ID`, `Cambio`, `RF`, `Riesgo`, `Prob.`, `Impacto`, `Consecuencia`, `Solución posible` y `Relacionado`. Faltan en la matriz: `Categoría`, `Exposición`, `Estrategia`, `Responsable`, `Estado`, `Última revisión` y `Residual`. Se proponen solo para los riesgos de zona crítica y alta (sección 8) para no inflar el mantenimiento de la matriz.

---

## 7. Roles, responsabilidades y seguimiento

### 7.1 Roles

Los roles son los de [documento_fundacional.md](documento_fundacional.md) §1.

| Rol | Responsabilidad en la gestión de riesgos |
|-----|-------------------------------------------|
| **Estudiante 1** (Developer / Tester / Scrum Master) | Facilita la revisión de riesgos en cada Sprint; mantiene el work item `Riesgo` y la consulta "Riesgos activos por impacto"; actualiza este plan |
| **Estudiante 2** (Developer / Tester) | Identifica y evalúa riesgos técnicos; mantiene `riesgos_por_requisito.md` en cada cambio de requisitos |
| **Director** (Product Owner y evaluador académico) | Avala el apetito de riesgo y las respuestas de zona crítica y alta; decide aceptar riesgos y recortes de alcance; separa su decisión como PO de la académica (`RG-19`) |
| **Investigador de Ingeniería Ambiental** | Responde por Issues con fecha límite los insumos de dominio (`PC-04`, `PA-24`, `PA-33`, `PC-17`, `PC-19`); si no responde se aplica la propuesta por defecto (`RG-17` fundacional) |
| **Ingeniería Electrónica** | Valida el contrato MQTT, la frecuencia de envío y la sincronización de relojes (`PC-02`, `PC-03`) |
| **Responsable de operación** (por definir, `PC-06`) | Recibe los riesgos vigentes y su seguimiento al terminar el trabajo de grado (`RG-04`) |

**Responsable de cada riesgo (*dueño*).** *(Propuesta.)* Se asigna con esta regla: riesgos técnicos y de seguridad al Estudiante 2; de proceso, alcance y cronograma al Estudiante 1; los que dependen de terceros al estudiante que lleva el Issue correspondiente, con el director como escalamiento. Cada riesgo de zona crítica o alta tiene **un solo** dueño nominal.

### 7.2 Calendario de seguimiento

| Evento | Actividad de riesgos | Entrada | Salida |
|--------|----------------------|---------|--------|
| Sprint Planning | Revisar riesgos que afectan las historias del Sprint; agregar tareas de mitigación al backlog | Lista de riesgos de zona crítica y alta | Tareas de mitigación en el Sprint |
| Daily (si aplica) | Reportar si se cumple algún disparador | Disparadores de la sección 8 | Escalamiento al Scrum Master |
| Sprint Review | Informar al director estado de riesgos críticos y cambios de exposición | Registro actualizado | Decisiones del director en el acta |
| Retrospectiva | Identificar riesgos que no estaban registrados | Incidentes del Sprint | Riesgos nuevos o ajustes |
| Cierre de Release | Revisar toda la matriz y reevaluar las zonas | `riesgos_por_requisito.md` | Nueva versión de la matriz y de este plan |

**Frecuencia mínima:** riesgos críticos, cada semana; altos, cada Sprint; medios, cada Release; bajos, al cierre. *(Por confirmar con el director.)*

### 7.3 Escalamiento

| Situación | Quién decide | Plazo |
|-----------|--------------|-------|
| Un riesgo pasa a zona crítica | Estudiantes lo comunican al director | En la misma semana |
| Un disparador se cumple | Dueño del riesgo ejecuta la contingencia y avisa al Scrum Master | Mismo día |
| La contingencia exige recortar alcance o mover fecha | Director (como PO), con propuesta de los estudiantes | En la Review siguiente o antes si bloquea el Sprint |
| Se supera el techo de costo (sección 9) | Director | Inmediato |

---

## 8. Riesgos críticos y altos con plan de respuesta

Lista corta de riesgos de exposición **9** (críticos) y los de exposición **6** más relevantes para el cierre del proyecto. La puntuación sale de `riesgos_por_requisito.md` (v6) y de los `RG-xx` de los documentos citados. El resto se gestiona en la matriz.

> **Nota sobre identificadores.** `RG-15` a `RG-17` existen **con significados distintos** en [contextualizacion.md](contextualizacion.md) (Oracle Always Free, desajuste del reloj, pérdida de acceso a las cuentas) y en [documento_fundacional.md](documento_fundacional.md) (Fase 1 sin todos los entregables, VM de Oracle, insumos de Ambiental). En este plan se distinguen como `RG-15 (ctx)` y `RG-15 (fund)`. **Hay que renumerar uno de los dos grupos** antes de cargarlos en Azure Boards; se sugiere registrarlo en `gestion_cambios.md`.

### 8.1 Riesgos críticos (A × A = 9)

| ID | Categoría | Riesgo | Estrategia | Respuesta | Disparador | Contingencia | Residual |
|----|-----------|--------|------------|-----------|------------|--------------|:--------:|
| `RQ-18` | Rendimiento | Gráficos de 2 años con varias estaciones cargan millones de puntos | Mitigar | Agregados continuos de TimescaleDB, agregación según el rango, submuestreo en el frontend, límite de series (`SPK-03`, `SPK-04`) | Gráfico de rango largo tarda más del límite de `RNF-04` en la prueba de carga | Limitar el rango máximo de consulta y mostrar solo agregados diarios | M |
| `RQ-64` / `RQ-116` | Alcance y requisitos | Umbrales y reglas del color del mapa sin definir | Mitigar (propuesta por defecto) | Aplicar Resolución 2254 de 2017 avalada por el director; resolver `PA-24` y `PA-56` | Pasa `HT-05` (25-oct) sin respuesta de Ambiental | Mantener la propuesta por defecto con aviso de datos indicativos y marcarla pendiente de validación | M |
| `RQ-68` | Calidad | Una alerta por cada lectura sobre el umbral genera miles | Mitigar | Una alerta por episodio (abre al cruzar y cierra al normalizarse) | Más de un número de alertas abiertas por estación definido en `PA-34` (por confirmar) | Agrupar y filtrar por defecto en V-16 | B |
| `RQ-70` | Calidad | Criterios de anomalía sin definir | Mitigar | Resolver `PA-33`; usar rangos físicos del catálogo; probar con el simulador | Falsos positivos reportados en las pruebas con el simulador | Desactivar las anomalías sin criterio claro y dejar solo las de estado (sin datos, fuera de rango) | M |
| `RQ-102` | Alcance y requisitos | Requisitos de analítica incompletos | Mitigar | Cerrar `PA-52`; construir la base común y acordar el mínimo con el director | Pasa `HT-08` (22-nov) con `PA-52` abierto | Entregar la base común (RLM y ANN) y documentar el resto como trabajo futuro | M |
| `RQ-103` | Calidad científica | Promedios por minuto exigen datos simultáneos y relojes sincronizados | Mitigar | NTP en firmware; medir desfase; avisar minutos válidos; probar con simulador | Menos de un número mínimo de pares válidos por minuto (por confirmar con Electrónica, `PC-03`) | Calibrar con ventanas de tiempo más amplias y documentar la limitación | M |
| `RQ-104` | Calidad científica | R² sin conjunto de prueba; sobreajuste | Mitigar | División temporal 70/30; mínimo de datos; mostrar R² de prueba y de entrenamiento | R² de prueba muy inferior al de entrenamiento | Reportar solo el de prueba y limitar las conclusiones en la tesis | B |
| `RQ-113` | Calidad científica | Formato de exportación solo para redes neuronales | Mitigar | Cerrar `PA-54`; RLM en JSON, ANN en `.keras` u ONNX, el resto en `joblib`; probar la importación | Prueba de importación en el microcontrolador falla (`SPK-06`) | Entregar RLM como coeficientes JSON y el resto solo como referencia | M |
| `RQ-133` | Calidad científica | Calibración con estaciones en lugares distintos o referencia de bajo costo | Transferir | El investigador decide los datos de calibración (`RG-11`); advertencia en V-30 | Calibración con estaciones sin co-ubicación | Dejar la advertencia en el módulo y en la tesis | A |
| `RQ-75` | Operación | Alertas críticas sin notificación externa pasan desapercibidas | Mitigar o evitar (decidir) | Revisión periódica asignada; correo solo para alertas críticas si el director lo aprueba | Alerta crítica abierta sin atender por un tiempo definido (por confirmar) | El dueño revisa V-16 a diario durante el primer mes y se avisa por correo manual | M |

### 8.2 Riesgos altos que condicionan el cierre (exposición 6)

| ID | Categoría | Riesgo | Estrategia | Respuesta | Disparador | Contingencia |
|----|-----------|--------|------------|-----------|------------|--------------|
| `RG-01` | Dependencia de terceros | Las estaciones reales no están listas durante el trabajo de grado | Mitigar | Desarrollar y probar con el simulador; validar el contrato con Electrónica | `HT-07` sin fecha al llegar `HT-09` | Entregar con datos simulados y documentar la integración pendiente |
| `RG-02` | Costos | Costos de operación superan el presupuesto antes de 24 meses | Mitigar | Proyección de costos, alertas de facturación, retención y agregación de datos, reserva del 15 % | Costo mensual real supera $70.000 COP | Pasar a la opción B de infraestructura o reducir retención |
| `RG-03` | Alcance | Requisitos cambian o siguen abiertos | Mitigar | Control de cambios (`gestion_cambios.md`) | Un cambio entra después del congelamiento `HT-08` | El director decide qué sale a cambio |
| `RG-07` | Cronograma | El alcance excede el tiempo | Mitigar | MVP acordado con el director; priorización MoSCoW | El *forecast* de velocidad no alcanza el MVP | Recorte propuesto en Review |
| `RG-17 (fund)` | Dependencia de terceros | Ambiental no entrega los insumos | Mitigar | Issues con fecha límite; propuesta por defecto | Pasa `HT-05` sin respuesta | Aplicar la propuesta por defecto avalada |
| `RG-18` | Dependencia de terceros | Electrónica no valida el contrato MQTT a tiempo | Mitigar | Contrato versionado, validación por esquema, formato configurable por estación | Pasa `HT-02` sin respuesta | Avanzar con el contrato v0.1 y aislar los cambios en V-27 |
| `RG-04` | Operación | No hay responsable de la plataforma al terminar | Mitigar | Definir responsable (`PC-06`); plan de operación; transferencia de conocimiento | `HT-09` sin responsable nombrado | Entregar al director como responsable provisional con el documento de operación |
| `RQ-01` | Seguridad | Permisos solo en la interfaz | Mitigar | Control por rol en cada endpoint; pruebas automáticas de autorización | Un endpoint de administración responde 200 sin sesión | Bloquear el despliegue hasta corregir |
| `RQ-30` / `RQ-118` | Seguridad y costos | Abuso de descargas públicas y límites por IP que bloquean a usuarios legítimos | Mitigar | Límites, *captcha*, cola de trabajos, cookie de cliente (`PA-46`) | Consumo de CPU o disco por encima de lo planeado; quejas de bloqueo | Reducir el tamaño máximo y el rango de fechas |
| `RQ-55` / `RQ-125` | Seguridad | Activación de administradores por correo; primer administrador | Mitigar | Vigencia de 24 h, un solo uso, alerta informativa al activar, comando de despliegue sin contraseña por defecto | Cuenta activada que nadie reconoce | Desactivar la cuenta, revocar sesiones y revisar la lista |

---

## 9. Reserva y presupuesto de la gestión de riesgos

| Concepto | Valor | Fuente | Estado |
|----------|-------|--------|--------|
| Presupuesto operativo | $2.000.000 COP a 24 meses (≈ $83.000 COP/mes) | `R-01` | Definido |
| Reserva para imprevistos | 15 % (≈ $300.000 COP) | `documento_fundacional.md` §8 | Definido |
| Techo operativo mensual | ≈ $70.000 COP | `documento_fundacional.md` §8 | Definido |
| Reserva de tiempo para riesgos | Sprint 09 (23–29 de noviembre) solo estabilización | `documento_fundacional.md` §7.3 | Definido |
| Horas de gestión de riesgos | Dentro del 10 % de gestión de la capacidad | `documento_fundacional.md` §7.5 | Por confirmar |

La reserva de dinero se usa **solo** para contingencias de riesgos de costos o de infraestructura. Todo uso lo aprueba el director y se registra en el riesgo correspondiente.

---

## 10. Transferencia a la operación (24 meses)

Al entregar el producto (`HT-09`) los riesgos no se cierran: **los que siguen vigentes pasan al plan de operación**.

| Riesgo vigente | Responsable de operación debe |
|----------------|-------------------------------|
| `RG-02`, `RG-08` (costos y cambios de planes de proveedores) | Revisar la factura cada mes y los planes gratuitos cada trimestre |
| `RG-05` (pérdida de datos) | Mantener los respaldos y probar la restauración con la frecuencia que se defina |
| `RG-15 (ctx)` / `RG-16 (fund)` (Oracle Always Free) | Vigilar el uso y mantener el despliegue reproducible |
| `RG-17 (ctx)` (cuentas de servicios) | Custodiar las credenciales y la recuperación de la cuenta del proyecto |
| `RQ-35` (disco lleno por archivos de exportación) | Vigilar la tarea de limpieza y la cuota de disco |
| `RQ-46` (correo) | Vigilar la entrega de correos de activación y recuperación |
| `RG-06` (datos indicativos interpretados como oficiales) | Mantener el aviso visible en el mapa y la descarga |

Los riesgos de proyecto (cronograma, capacidad del equipo) se cierran al entregar.

---

## 11. Revisión y mantenimiento de este plan

- Se revisa al **cerrar cada Release** y cuando entra un cambio de alcance aprobado.
- Toda modificación se registra en [gestion_cambios.md](gestion_cambios.md) como cambio a un documento controlado.
- Al cierre del proyecto se agrega una sección **Lecciones aprendidas** con los riesgos que se materializaron, los que no y los que no estaban identificados. *(Insumo directo para la memoria del trabajo de grado.)*

---

## 12. Decisiones pendientes para el director

| # | Decisión | Propuesta del equipo |
|---|----------|----------------------|
| 1 | Aprobar la escala numérica y las zonas de la sección 3 | Aprobar |
| 2 | Aprobar el apetito de riesgo (sección 3.3) | Aprobar |
| 3 | Frecuencia mínima de revisión (sección 7.2) | Semanal, por Sprint, por Release y al cierre |
| 4 | Dueños de riesgos (sección 7.1) | Regla propuesta |
| 5 | `RQ-75`: ¿el correo para alertas críticas entra en el alcance? | Decidir antes de `HT-08` |
| 6 | Renumerar `RG-15` a `RG-17`, que están duplicados con distinto significado | Renumerar los de la contextualización |
| 7 | Responsable de operación (`PC-06`) | Definir antes de `HT-09` |
