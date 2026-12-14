# Historias de usuario — Plataforma web IDI-FR-05

**Propósito:** lista de las User Stories que se deben crear en Azure DevOps (Boards), agrupadas por Épica y Feature según `contexto_azure_devops.md` §8.2.
**Fuentes:** `contexto_azure_devops.md`, `plataforma_web_descripcion.md` (vistas `V-xx`, `RF-xx`, `RN-xx`, `RNF-xx`) y `contextualizacion.md` (alcance, `PC-xx`, `RG-xx`).
**Última actualización:** 2026-11-19 (alineada con la especificación v6; ver la nota al final)

---

## Convenciones

- **Título en Azure:** `HU-<feature>.<n> <título>`. Ejemplo: `HU-2.3.1 Crear una estación`.
- **Descripción:** "Como `<rol>`, quiero `<acción>`, para `<beneficio>`".
- **Criterios de aceptación:** formato *Dado / Cuando / Entonces*, en el campo *Acceptance Criteria* de la historia.
- **Campo `Requisitos asociados`:** se copia de cada historia (grupo "Trazabilidad").
- **Área:** la del módulo de la Feature (§6 de `contexto_azure_devops.md`).
- **Tamaño:** cada historia debe caber en 1 Sprint y tener ≤ 8 Story Points (Fibonacci). Las historias de esta lista **no traen Story Points**: se estiman en el Sprint Planning (extensión *Estimate*). Si una resulta de más de 8, se divide.
- **Prioridad (MoSCoW):** la de su Feature (§8.2). Las historias de una Feature *Should* o *Could* heredan esa prioridad.
- **Roles:** *Visitante* (cualquier persona, sin sesión), *Administrador*, *Investigador* (PO e Ingeniería Ambiental), *Desarrollador* (estudiantes) y *Operador* (quien mantiene la plataforma tras el trabajo de grado, `PC-06`).
- **Bloqueos:** una historia con un `PA-xx` o `PC-xx` abierto no cumple la Definition of Ready (§8.4). Las que están en ese caso llevan la nota **Bloqueada por** y se vinculan al Issue correspondiente (*Predecessor*).
- **Dependencia general:** las historias de F2.3 a F2.7, F3.5 y F3.6 dependen de F3.4 (inicio de sesión).
- **Tags sugeridos:** `simulador`, `documentación`, `tesis`, `spike`, `mvp`, `dependencia-externa`.

## Resumen

| Épica | Features | Historias |
|---|---|---|
| E1. Ciclo de vida y gestión del proyecto (`OE1`) | F1.1 a F1.5 | 13 |
| E2. Integración y gestión de datos (`OE2`) | F2.1 a F2.7 | 30 |
| E3. Consulta pública, acceso y operación (`OE3`) | F3.1 a F3.9 | 37 |
| E4. Calibración y analítica (`OE4`) | F4.1 a F4.5 | 13 |
| **Total** | | **93** |

---

# E1. Ciclo de vida y gestión del proyecto (`OE1`)

Las historias de E1 son entregables con valor propio (§8.4: "User Story bajo la Feature de E1"). El rol "Desarrollador" aquí representa a los estudiantes como autores del trabajo de grado.

## F1.1 Planeación y metodología — Área: Gestión y documentación — Must

**Escenarios de validación de la Feature**
1. El PO revisa el documento fundacional y confirma que el alcance, las restricciones y la metodología coinciden con lo acordado.
2. El PO revisa el plan de riesgos y confirma que cubre los riesgos `RG-01` a `RG-17`.
3. El PO revisa el plan de costos y confirma que la proyección a 24 meses cabe en $2.000.000 COP e incluye la variación por estaciones, sensores y variables.

### HU-1.1.1 Documento fundacional y decisión de metodología
**Requisitos asociados:** `OE1`, `ADR-001`, `PC-11`
**Descripción:** Como Desarrollador, quiero documentar el alcance, la metodología Scrum adaptada y las decisiones de proceso, para justificar teóricamente el ciclo de vida del software en la sustentación.
**Criterios de aceptación:**
- Dado el documento fundacional, cuando el PO lo revisa, entonces contiene alcance, restricciones (`R-01` a `R-11`), supuestos, metodología y ADR de proceso.
- Dado cada decisión de proceso, cuando se consulta, entonces tiene un ADR en `/docs/adr` con su justificación citada.
- Dado el documento, cuando el PO lo acepta, entonces la aceptación queda registrada en el acta del Release correspondiente.

### HU-1.1.2 Plan de gestión de riesgos
**Requisitos asociados:** `OE1`, `RG-01` a `RG-17`
**Descripción:** Como Desarrollador, quiero registrar los riesgos del proyecto con probabilidad, impacto, respuesta y disparador, para anticipar lo que pueda afectar el alcance, el presupuesto o el cronograma.
**Criterios de aceptación:**
- Dado el tipo de work item `Riesgo`, cuando se revisa el plan, entonces cada `RG-xx` de `contextualizacion.md` §8 existe como work item con probabilidad, impacto, respuesta y disparador.
- Dado un riesgo materializado, cuando ocurre, entonces su estado cambia a *Materializado* y se enlaza a las historias o Issues que lo atienden.
- Dado el plan, cuando termina cada Release, entonces se revisan los riesgos y se actualiza su estado.

### HU-1.1.3 Plan de gestión de recursos y costos
**Requisitos asociados:** `OE1`, `R-01`, `RG-02`, `PC-07`, `PC-20`
**Descripción:** Como Investigador, quiero un plan de costos a 24 meses con el costo de cada servicio, para saber si la operación cabe en el presupuesto.
**Criterios de aceptación:**
- Dado el plan, cuando se revisa, entonces lista cada concepto (bróker MQTT, dominio, SSL, correo, respaldos, almacenamiento, reserva del 10–15 %) con su costo mensual y total.
- Dado el plan, cuando el PO pregunta qué pasa al agregar estaciones, sensores o variables, entonces hay una tabla con la variación de costo y de almacenamiento.
- Dado el plan, cuando la proyección supera $2.000.000 COP, entonces se señala el riesgo `RG-02` y se propone una medida.

### HU-1.1.4 Cronograma del proyecto
**Requisitos asociados:** `OE1`, `PC-12`
**Descripción:** Como Investigador, quiero un cronograma con Releases, Sprints e hitos, para conocer cuándo se entrega cada funcionalidad.
**Criterios de aceptación:**
- Dado el Delivery Plan "Roadmap IDI-FR-05", cuando se abre, entonces muestra las Features con *Start Date* y *Target Date* y los hitos (fin de cada Release, primera estación real, sustentación).
- Dado un cambio de fechas (`PC-12`), cuando se actualiza el calendario, entonces se respeta la regla de 2 Sprints por Release.
- Dado el cronograma, cuando se exporta la consulta en árbol a CSV, entonces se puede graficar como Gantt para la tesis.

## F1.2 Requisitos y diseño — Área: Requisitos y diseño — Must

**Escenarios de validación de la Feature**
1. El PO revisa la especificación funcional y confirma que las vistas y requisitos reflejan lo acordado.
2. El PO navega los mockups de las vistas principales y los aprueba.
3. El PO revisa la arquitectura y el modelo de datos y confirma que el stack elegido cabe en el presupuesto y en los límites de Oracle Always Free.

### HU-1.2.1 Especificación funcional validada
**Requisitos asociados:** DOC-03, `PC-21`
**Descripción:** Como Investigador, quiero revisar y validar la especificación funcional (vistas, requisitos y reglas de negocio), para confirmar que la plataforma hará lo que necesito.
**Criterios de aceptación:**
- Dado cada vista `V-xx`, cuando el PO la revisa, entonces tiene objetivo, estructura, estados y requisitos con ID.
- Dado un cambio a la especificación, cuando se aprueba, entonces se registra en `gestion_cambios.md` con su `GC-xxx`.
- Dado un `PA-xx` abierto, cuando bloquea una historia, entonces existe un Issue con responsable y fecha límite.

### HU-1.2.2 Mockups de las vistas
**Requisitos asociados:** DOC-07, `RNF-01`, `RNF-02`, `RNF-12`
**Descripción:** Como Investigador, quiero ver mockups de las vistas antes de que se desarrollen, para corregir el diseño antes de gastar tiempo en construirlo.
**Criterios de aceptación:**
- Dado un mockup, cuando se revisa, entonces está en español, tiene versión de escritorio y de celular, y el estado no se comunica solo con color.
- Dado un mockup de una vista pública, cuando lo lee una persona sin formación técnica, entonces lo entiende sin ayuda.
- Dado un comentario del PO, cuando se atiende, entonces el mockup se actualiza y se enlaza a la historia que lo implementa.

### HU-1.2.3 Arquitectura, modelo de datos y selección del stack
**Requisitos asociados:** DOC-09, DOC-12, `ADR-014`, `ADR-015`
**Descripción:** Como Desarrollador, quiero documentar la arquitectura, el modelo de datos y la comparación de alternativas de stack, bróker y base de datos, para elegir una tecnología que quepa en el presupuesto y en los límites de Oracle Always Free.
**Criterios de aceptación:**
- Dado el análisis comparativo, cuando se revisa, entonces compara bróker administrado frente a bróker propio y base de datos relacional frente a series de tiempo, con costo proyectado a 24 meses.
- Dado el volumen de la sección 7.2 (≈168 millones de valores en 24 meses para 5 estaciones), cuando se documenta el modelo de datos, entonces incluye la estrategia de agregación y retención.
- Dado el stack elegido, cuando se registra, entonces queda en un ADR aceptado y justificado con los criterios de `contextualizacion.md` §7.3.

## F1.3 Validación con usuarios — Área: Requisitos y diseño — Must

**Escenarios de validación de la Feature**
1. Los investigadores prueban la plataforma en el entorno `pruebas` con tareas guiadas y las completan.
2. Una persona sin formación técnica usa las vistas públicas y las entiende.

### HU-1.3.1 Pruebas de aceptación con los investigadores
**Requisitos asociados:** DOC-21, `CP-xxx`
**Descripción:** Como Investigador, quiero ejecutar los escenarios de validación de cada funcionalidad en el entorno de pruebas, para aceptar o rechazar lo entregado.
**Criterios de aceptación:**
- Dado una Feature en *Por validar*, cuando se hace la Review del Release, entonces se demuestran sus escenarios de validación en el entorno `pruebas`.
- Dado un escenario que falla, cuando el PO lo rechaza, entonces se crea un Bug o una historia nueva y la Feature sigue en *Por validar*.
- Dado un escenario aprobado, cuando todos los de la Feature pasan, entonces la Feature pasa a *Validada* y queda en el acta.

### HU-1.3.2 Evaluación de usabilidad de las vistas públicas
**Requisitos asociados:** `RNF-12`, `RNF-01`, `RNF-02`
**Descripción:** Como Desarrollador, quiero evaluar con personas externas al proyecto si las vistas públicas se entienden, para cumplir la apropiación social del conocimiento del macroproyecto.
**Criterios de aceptación:**
- Dado un grupo de personas sin formación técnica, cuando se les pide consultar la calidad del aire de una estación, entonces completan la tarea sin ayuda.
- Dado un hallazgo de usabilidad, cuando se registra, entonces se convierte en historia o Bug con prioridad.
- Dado el resultado, cuando se redacta, entonces queda documentado para la tesis (tag `tesis`).

## F1.4 Seguimiento, actas y documento del trabajo de grado — Área: Gestión y documentación — Must

**Escenarios de validación de la Feature**
1. Cada Release tiene su acta en la Wiki con la aceptación del PO y las observaciones académicas por separado.
2. El director de tesis revisa el avance del documento y lo aprueba.

### HU-1.4.1 Acta de cada Release
**Requisitos asociados:** DOC-22, `RG-19`
**Descripción:** Como Desarrollador, quiero registrar en la Wiki un acta al cierre de cada Release, para tener evidencia de lo aceptado.
**Criterios de aceptación:**
- Dado el cierre de un Release, cuando se hace la Review, entonces se crea `Actas/Release-NN` con funcionalidades demostradas, decisiones y pendientes.
- Dado el acta, cuando se redacta, entonces la aceptación del PO y las observaciones académicas están en secciones separadas.
- Dado el cierre del Release, cuando se crea el tag, entonces tiene versionado semántico (Release 01 → `v0.1.0`).

### HU-1.4.2 Redacción del documento del trabajo de grado
**Requisitos asociados:** DOC-23, tag `tesis`
**Descripción:** Como Desarrollador, quiero planear y redactar el documento de la tesis por capítulos, para entregarlo en las fechas académicas.
**Criterios de aceptación:**
- Dado cada capítulo, cuando se planea, entonces tiene su propia historia con tag `tesis`.
- Dado un capítulo terminado, cuando lo revisa el director, entonces las decisiones de configuración y de diseño tienen su referencia citada.
- Dado el avance, cuando se consulta el dashboard, entonces se ve el estado de las historias `tesis`.

## F1.5 Cierre y transferencia de conocimiento — Área: Gestión y documentación — Must

**Escenarios de validación de la Feature**
1. El Operador nombrado realiza, guiado solo por el manual, una tarea de mantenimiento (por ejemplo, restaurar un respaldo).
2. Todas las cuentas de los servicios están a nombre institucional o del proyecto.

### HU-1.5.1 Transferencia de conocimiento al Operador
**Requisitos asociados:** `RG-04`, `PC-06`
**Descripción:** Como Investigador, quiero que quien operará la plataforma reciba una capacitación y la documentación, para que pueda mantenerla en funcionamiento después del trabajo de grado.
**Criterios de aceptación:**
- Dado el Operador definido (`PC-06`), cuando se hace la capacitación, entonces ejecuta las tareas básicas (revisar el estado, registrar estaciones, restaurar un respaldo) con los manuales.
- Dado la capacitación, cuando termina, entonces queda un acta con los asistentes y las dudas pendientes.
- Dado el cierre del proyecto, cuando se entrega, entonces el Operador conoce a quién acudir ante una falla.
**Bloqueada por:** `PC-06` (quién opera la plataforma).

### HU-1.5.2 Entrega de las cuentas de los servicios
**Requisitos asociados:** `RG-17`, `PC-07`, `PC-06`
**Descripción:** Como Investigador, quiero que las cuentas de Oracle, del bróker y de los demás servicios queden a nombre de la Universidad o del proyecto, para no perder el acceso cuando los estudiantes terminen.
**Criterios de aceptación:**
- Dado cada servicio, cuando se revisa, entonces su cuenta usa un correo institucional o del proyecto.
- Dado el cierre, cuando se entrega, entonces el Operador puede iniciar sesión en cada servicio y tiene la lista de accesos y renovaciones.
- Dado la propiedad de la organización de Azure DevOps, cuando se cierra el proyecto, entonces se transfiere al Investigador 1 o a una cuenta institucional.
**Bloqueada por:** `PC-06`, `PC-07`.

---

# E2. Integración y gestión de datos de las estaciones (`OE2`)

## F2.1 Contrato de integración MQTT y simulador de estaciones — Área: Integración MQTT — Must

**Escenarios de validación de la Feature**
1. Ingeniería Electrónica revisa el contrato (tópicos, JSON de ejemplo, QoS, marca de tiempo) y lo acepta.
2. El simulador publica un mensaje cada 30 segundos de 5 estaciones y la plataforma lo recibe.
3. El simulador puede generar mensajes inválidos, marcas de tiempo erróneas y estaciones desconectadas para probar la plataforma.
4. El cambio de datos simulados a reales no exige cambios en la plataforma.

### HU-2.1.1 Especificación del contrato de integración MQTT
**Requisitos asociados:** DOC-10, `PC-02`, `PA-50`, `RN-29`, `RN-28`
**Descripción:** Como Desarrollador, quiero acordar con Ingeniería Electrónica la estructura de tópicos, el JSON de ejemplo, el QoS y el formato de la marca de tiempo, para que las estaciones y la plataforma se entiendan sin ambigüedad.
**Criterios de aceptación:**
- Dado el documento del contrato, cuando se revisa, entonces define la plantilla de tópico, el JSON con código de estación, marca de tiempo, identificador de cada sensor y valores, y el nivel de QoS.
- Dado un sensor con falla, cuando se reporta, entonces el contrato define cómo (por ejemplo `null` o un código) en lugar de `-1` (`PA-32`).
- Dado el contrato, cuando lo acepta Ingeniería Electrónica, entonces queda versionado en `/docs` y registrado en el acta.
**Bloqueada por:** `PC-02` (partes pendientes).

### HU-2.1.2 Conexión de la plataforma al bróker MQTT
**Requisitos asociados:** `R-10`, `RNF-09`, `PC-07`
**Descripción:** Como Desarrollador, quiero que la plataforma se suscriba al bróker MQTT con una conexión autenticada y cifrada, para recibir las lecturas de las estaciones.
**Criterios de aceptación:**
- Dado el bróker configurado, cuando la plataforma inicia, entonces se conecta por TLS y se suscribe a los tópicos de las estaciones.
- Dado una caída de la conexión con el bróker, cuando se restablece, entonces la plataforma se vuelve a suscribir sin intervención manual.
- Dado el código del repositorio, cuando se revisa, entonces las credenciales del bróker no están en el código, sino como variable secreta.
**Bloqueada por:** `PC-07` (proveedor del bróker).

### HU-2.1.3 Simulador de estaciones
**Requisitos asociados:** `S-03`, `PC-19`, tag `simulador`
**Descripción:** Como Desarrollador, quiero un simulador que publique datos por MQTT con el mismo contrato de las estaciones reales, para desarrollar y probar sin depender del hardware.
**Criterios de aceptación:**
- Dado el simulador configurado con 5 estaciones, cuando se ejecuta, entonces cada estación publica un mensaje cada 30 segundos con las lecturas de sus tres sensores iniciales.
- Dado el simulador, cuando se configura una variable, entonces genera valores dentro de los rangos físicos de cada sensor (y permite superar los umbrales).
- Dado el simulador, cuando se usa en pruebas, entonces publica por el mismo bróker y tópicos que una estación real, sin cambios en la plataforma.

### HU-2.1.4 Escenarios de fallo en el simulador
**Requisitos asociados:** `RG-14`, `RG-16`, `PC-02`, tag `simulador`
**Descripción:** Como Desarrollador, quiero que el simulador reproduzca fallos (estación desconectada, marca de tiempo inválida, mensaje malformado, sensor con falla), para probar las validaciones y las alertas.
**Criterios de aceptación:**
- Dado el simulador, cuando se pone una estación "sin conexión" durante más de 60 segundos, entonces deja de publicar.
- Dado el simulador, cuando se activa el modo "marca de tiempo inválida", entonces publica formatos alternos, ilegibles o en el futuro.
- Dado el simulador, cuando se activa el modo "mensaje inválido", entonces publica JSON incompleto, sensores no asignados y valores fuera de rango.

## F2.2 Recepción y validación de lecturas — Área: Integración MQTT — Must

**Escenarios de validación de la Feature**
1. Un mensaje válido de una estación se almacena y aparece en su detalle.
2. Un mensaje con la estructura incorrecta se rechaza y genera una alerta, sin afectar a las demás estaciones.
3. Una marca de tiempo mal formateada se corrige, la lectura queda marcada y se genera una sola alerta.
4. Cuando una estación deja de enviar, se ve el hueco "sin datos" y luego queda desconectada.

### HU-2.2.1 Recibir y almacenar las lecturas
**Requisitos asociados:** `RN-29`, `PC-02`, `RNF-04`
**Descripción:** Como Investigador, quiero que las lecturas de las estaciones se almacenen con su estación, sensor, variable, valor y marca de tiempo, para consultarlas y descargarlas después.
**Criterios de aceptación:**
- Dado un mensaje válido de una estación registrada, cuando llega al bróker, entonces cada valor se almacena asociado a su estación, sensor, variable y marca de tiempo.
- Dado el almacenamiento, cuando se consulta una lectura, entonces conserva el valor original recibido (`RN-32`).
- Dado un rango de 2 años de una variable, cuando se consulta, entonces la consulta usa agregaciones y responde en un tiempo razonable (valor objetivo por definir, `RNF-04`).

### HU-2.2.2 Validar la estructura y el origen del mensaje
**Requisitos asociados:** `RN-29`, `RF-263`, `RG-09`
**Descripción:** Como Administrador, quiero que se rechacen los mensajes con estructura inválida, de estaciones no registradas o con sensores no asignados, para que no lleguen datos erróneos a las consultas.
**Criterios de aceptación:**
- Dado un mensaje que no cumple el formato de la estación, cuando llega, entonces se rechaza, no se almacena y se registra el motivo.
- Dado un mensaje de una estación no registrada o deshabilitada, cuando llega, entonces se rechaza y se registra.
- Dado un mensaje con sensores no asignados a la estación, cuando llega, entonces esos valores no se almacenan.
- Dado un mensaje rechazado, cuando se registra, entonces se genera una alerta *Informative* (propuesto).

### HU-2.2.3 Validar rangos físicos y valores centinela
**Requisitos asociados:** `RN-16`, `PC-09`, `PA-32`, `PA-33`
**Descripción:** Como Investigador, quiero que se detecten los valores fuera del rango físico del sensor y los valores centinela (como `-1`), para no mostrar lecturas imposibles como si fueran reales.
**Criterios de aceptación:**
- Dado un valor fuera del rango físico del sensor, cuando llega, entonces se marca y se aplica la regla acordada (`PC-09`).
- Dado un valor centinela o código de error, cuando llega, entonces el sensor queda en *Offline* y no se grafica como medición.
- Dado una lectura marcada, cuando se descarga, entonces el archivo indica la marca.
**Bloqueada por:** `PC-09` (qué datos guardar), `PA-32`.

### HU-2.2.4 Validar y corregir la marca de tiempo
**Requisitos asociados:** `PC-02`, `PA-34`, `RG-16`, `S-02`
**Descripción:** Como Administrador, quiero que la plataforma valide la marca de tiempo de cada lectura y la corrija cuando esté mal, para que los gráficos y las descargas tengan fechas confiables y yo sepa qué estación corregir.
**Criterios de aceptación:**
- Dado una marca en ISO 8601 UTC, cuando llega, entonces se acepta tal como viene.
- Dado un formato distinto pero legible (`26/10/2026 14:30:00`), cuando llega, entonces se convierte al formato esperado y la lectura se marca como *corregida*.
- Dado una marca ilegible, en el futuro o muy atrasada, cuando llega, entonces se reemplaza por la hora de recepción y se marca como *corregida*.
- Dado un episodio de marcas inválidas, cuando continúa, entonces se genera una sola alerta que no se repite hasta que la estación vuelva a enviar marcas válidas.
**Bloqueada por:** `PC-02` (formato definitivo).

### HU-2.2.5 Detectar huecos "sin datos" y estaciones desconectadas
**Requisitos asociados:** `PA-31`, `RN-15`, `RG-14`
**Descripción:** Como Investigador, quiero que el sistema marque como "sin datos" los periodos sin lecturas y detecte las estaciones desconectadas, para no confundir la ausencia de datos con un valor cero ni interpolarla.
**Criterios de aceptación:**
- Dado una estación que pierde 2 envíos seguidos (más de 60 s), cuando se consulta su histórico, entonces ese periodo aparece como "sin datos", sin interpolar.
- Dado una estación sin mensajes durante el tiempo máximo sin mensajes (10 minutos por defecto, configurable en V-15), cuando se cumple, entonces su estado pasa a *NoData* (*Sin datos*) y se genera la alerta *Tiempo sin conexión*.
- Dado la medición de huecos y desconexión, cuando se calcula, entonces usa la hora de llegada al servidor y no la marca de tiempo de la estación.
**Bloqueada por:** `PC-02` (confirmar el tiempo exacto; el valor por defecto es de 10 minutos y se configura en V-15).

## F2.3 Administración de estaciones — Área: Estaciones y sensores — Must

**Escenarios de validación de la Feature**
1. Un administrador crea una estación con su ubicación y sensores, y aparece en el mapa público.
2. Un administrador edita los datos de una estación y el cambio se ve en el detalle público.
3. Un administrador deshabilita una estación, deja de aparecer en la consulta pública y sus datos históricos se conservan.
4. Un administrador elimina una estación tras confirmar la acción.
5. Una persona sin sesión no puede acceder a ninguna de estas acciones.

### HU-2.3.1 Crear una estación (V-14)
**Requisitos asociados:** `RF-27`, `RF-130`, `RF-131`, `RF-132`, `RF-133`, `RF-134`, `RF-135`
**Descripción:** Como Administrador, quiero registrar una estación con nombre, ubicación, descripción y sensores, para que la plataforma empiece a recibir y mostrar sus datos.
**Criterios de aceptación:**
- Dado el listado de estaciones, cuando un administrador pulsa *Crear estación*, entonces se abre el formulario con nombre, ubicación, descripción, sensores del catálogo y red de comunicación.
- Dado el formulario completo, cuando pulsa *Crear*, entonces la estación queda en estado *NoData* (*Sin datos*) hasta recibir su primer mensaje, y se muestran sus credenciales MQTT y su tópico una sola vez.
- Dado la creación, cuando termina, entonces se genera una alerta *Informative* con el administrador involucrado.
- Dado un campo obligatorio vacío, cuando pulsa *Crear*, entonces se muestra el error y no se crea la estación.

### HU-2.3.2 Definir la ubicación de una estación (dirección, coordenadas o mapa)
**Requisitos asociados:** `RF-52`, `RF-132`, `PA-45`
**Descripción:** Como Administrador, quiero definir la ubicación escribiendo la dirección, las coordenadas o marcando un punto en el mapa, para registrar la estación de la forma más cómoda.
**Criterios de aceptación:**
- Dado el formulario, cuando escribo una dirección, entonces el sistema obtiene las coordenadas y las muestra en el mapa.
- Dado el formulario, cuando escribo coordenadas válidas, entonces el sistema obtiene la dirección.
- Dado el mapa, cuando selecciono un punto, entonces se completan coordenadas y dirección.
- Dado una dirección obtenida automáticamente, cuando no es correcta, entonces puedo corregirla a mano.

### HU-2.3.3 Editar una estación (V-06)
**Requisitos asociados:** `RF-28`, `RF-50`, `RF-51`
**Descripción:** Como Administrador, quiero editar el nombre, la ubicación y la descripción de una estación, para mantener su información al día.
**Criterios de aceptación:**
- Dado el botón *Editar* del detalle o de la tarjeta, cuando lo pulso, entonces se abre la ventana con los datos actuales.
- Dado el cambio válido, cuando pulso *Guardar*, entonces se actualiza el detalle público y se genera una alerta *Informative* con el administrador.
- Dado *Cancelar*, cuando lo pulso, entonces no se guarda ningún cambio.

### HU-2.3.4 Deshabilitar, ocultar, habilitar y mostrar una estación (V-07)
**Requisitos asociados:** `RF-60` a `RF-65`, `RN-03`, `RF-14`, `RF-29`
**Descripción:** Como Administrador, quiero deshabilitar una estación (con la opción de ocultarla del mapa) y volver a habilitarla o mostrarla, para controlar qué ve el público sin perder datos.
**Criterios de aceptación:**
- Dado una estación *Active*, *Warning* o *Error*, cuando la deshabilito sin ocultar, entonces pasa a *Inactive* y sigue en el mapa.
- Dado la casilla *Ocultar del mapa*, cuando la marco al deshabilitar, entonces pasa a *Hidden* y desaparece del mapa; solo el administrador la ve en el listado, con el indicador *Oculta*.
- Dado una estación *Hidden*, cuando pulso *Mostrar*, entonces pasa a *Inactive* y reaparece; no se puede habilitar directamente.
- Dado una estación *Inactive*, cuando pulso *Habilitar*, entonces vuelve al estado automático.
- Dado cada acción, cuando se completa, entonces la etiqueta del botón cambia según el estado y se genera una alerta *Informative*.

### HU-2.3.5 Eliminar una estación (V-08)
**Requisitos asociados:** `RF-70` a `RF-73`, `RN-04`, `RN-13`
**Descripción:** Como Administrador, quiero eliminar una estación indicando el motivo y verificando mi contraseña, para retirarla de la plataforma conservando sus datos.
**Criterios de aceptación:**
- Dado la ventana de eliminación, cuando el motivo o la contraseña están vacíos, entonces el botón *Eliminar* está deshabilitado.
- Dado una contraseña incorrecta, cuando confirmo, entonces se muestra el error y no se elimina.
- Dado una eliminación válida, cuando confirmo, entonces la estación pasa a *Deleted*, desaparece del mapa y del listado, y se registran fecha, administrador y motivo.
- Dado la eliminación, cuando termina, entonces sus datos históricos se conservan y se genera una alerta *Informative*.

### HU-2.3.6 Restringir la administración a administradores
**Requisitos asociados:** `RNF-03`, `RN-06`, `RF-37`
**Descripción:** Como Investigador, quiero que solo los administradores con sesión puedan gestionar estaciones, para que nadie del público modifique la red.
**Criterios de aceptación:**
- Dado un visitante, cuando ve el detalle de una estación, entonces no ve los botones de gestión.
- Dado un visitante, cuando intenta llamar directamente a una acción de gestión, entonces el servidor la rechaza.
- Dado un administrador con sesión, cuando abre el detalle, entonces ve *Editar*, *Habilitar/Deshabilitar/Mostrar*, *Eliminar*, *Sensores* y *Regenerar credenciales*.

## F2.4 Catálogo de sensores y asignación a estaciones — Área: Estaciones y sensores — Must

**Escenarios de validación de la Feature**
1. El catálogo trae precargados los tres sensores iniciales con sus variables y unidades.
2. Un administrador registra un sensor nuevo y su variable aparece en los filtros, los archivos y los umbrales.
3. Un administrador asigna y retira sensores de una estación y el detalle público cambia.
4. No se puede eliminar un sensor asignado a una estación.

### HU-2.4.1 Consultar el catálogo con los sensores iniciales (V-25)
**Requisitos asociados:** `RF-244`, `RN-01`, `S-04`, `PC-02`
**Descripción:** Como Administrador, quiero ver el catálogo con los sensores AM2305B, Winsen ZPHS01B y Honeywell HPMA115S0-XXX ya cargados, para no tener que registrarlos manualmente.
**Criterios de aceptación:**
- Dado el catálogo recién desplegado, cuando lo abro, entonces muestra los tres sensores con sus variables, unidades y cantidad de estaciones que los usan.
- Dado la variable de un sensor, cuando se consulta, entonces muestra su unidad confirmada y su rango físico.
**Bloqueada por:** `PA-04` (registrar las unidades confirmadas).

### HU-2.4.2 Registrar y editar un sensor del catálogo
**Requisitos asociados:** `RF-240`, `RF-241`, `RF-242`, `PC-20`
**Descripción:** Como Administrador, quiero registrar y editar sensores con sus variables, unidades y rangos, para incorporar sensores futuros sin cambiar el código.
**Criterios de aceptación:**
- Dado el formulario, cuando registro un sensor con nombre, fabricante, modelo y variables con unidad, entonces aparece en el catálogo.
- Dado un nombre de sensor duplicado, cuando guardo, entonces se muestra el error.
- Dado una variable nueva, cuando se guarda, entonces queda disponible en los filtros de gráficos y tablas, en la generación de archivos, en los umbrales y en la analítica.

### HU-2.4.3 Proteger sensores asignados contra la eliminación
**Requisitos asociados:** `RF-243`
**Descripción:** Como Administrador, quiero que no se pueda eliminar un sensor asignado a una estación, para no dejar estaciones con sensores inexistentes.
**Criterios de aceptación:**
- Dado un sensor asignado a una o más estaciones, cuando intento eliminarlo, entonces se rechaza con un mensaje que indica cuántas estaciones lo usan.
- Dado un sensor sin estaciones, cuando lo elimino, entonces desaparece del catálogo.

### HU-2.4.4 Asignar y retirar sensores de una estación (V-26)
**Requisitos asociados:** `RF-250` a `RF-253`, `RN-01`
**Descripción:** Como Administrador, quiero agregar y retirar sensores de una estación, para reflejar lo que realmente tiene instalado.
**Criterios de aceptación:**
- Dado el botón *Sensores* del detalle, cuando lo pulso, entonces veo los sensores asignados y puedo agregar otros del catálogo.
- Dado un sensor retirado, cuando confirmo, entonces sus datos históricos se conservan y deja de mostrarse en la tarjeta de la estación.
- Dado un sensor agregado o retirado, cuando guardo, entonces se genera una alerta *Informative* con el administrador.
- Dado los sensores asignados, cuando llega un mensaje, entonces la plataforma espera esos sensores y variables.

## F2.5 Credenciales y formato del mensaje por estación — Área: Estaciones y sensores — Must

**Escenarios de validación de la Feature**
1. Al crear una estación se muestran sus credenciales una sola vez y no se pueden consultar de nuevo.
2. Un administrador regenera las credenciales y las anteriores dejan de funcionar de inmediato.
3. Un administrador cambia el formato del mensaje de una estación, lo prueba con un ejemplo y la plataforma interpreta los mensajes nuevos con ese formato.

### HU-2.5.1 Generar y mostrar credenciales al crear una estación (`C-12`)
**Requisitos asociados:** `RF-134`, `RN-28`, `RNF-07`, `RNF-09`
**Descripción:** Como Administrador, quiero que al crear una estación se generen sus credenciales del bróker, para configurarla en el firmware.
**Criterios de aceptación:**
- Dado una estación nueva, cuando se crea, entonces se generan usuario/clave (o certificado) y tópico propios.
- Dado las credenciales, cuando se muestran, entonces aparecen una sola vez y se pueden copiar.
- Dado las credenciales, cuando se almacenan, entonces no se pueden recuperar en texto plano.
- Dado la estación, cuando publica con sus credenciales, entonces solo puede hacerlo en su propio tópico.
**Bloqueada por:** `PC-07` (mecanismo de credenciales del bróker).

### HU-2.5.2 Regenerar credenciales de una estación (V-28)
**Requisitos asociados:** `RF-270` a `RF-273`, `RN-28`
**Descripción:** Como Administrador, quiero regenerar las credenciales de una estación verificando mi contraseña, para cortar el acceso si se expusieron.
**Criterios de aceptación:**
- Dado la ventana, cuando muestro la advertencia, entonces indica que las credenciales actuales dejarán de funcionar de inmediato.
- Dado una contraseña incorrecta, cuando confirmo, entonces no se regeneran.
- Dado una regeneración válida, cuando confirmo, entonces las anteriores se invalidan y las nuevas se muestran una sola vez.
- Dado la regeneración, cuando termina, entonces se genera una alerta *Informative* con el administrador.

### HU-2.5.3 Configurar el formato del mensaje MQTT de una estación (V-27)
**Requisitos asociados:** `RF-260`, `RF-261`, `RN-29`, `RG-13`, `PA-50`
**Descripción:** Como Administrador, quiero definir la plantilla del tópico y la ruta de cada dato dentro del JSON de una estación, para adaptar la plataforma a cambios del firmware sin tocar el código.
**Criterios de aceptación:**
- Dado el formulario, cuando defino el tópico y la correspondencia de campos (estación, marca de tiempo, valores por sensor y variable), entonces puedo guardarlos para esa estación.
- Dado un formato inválido, cuando guardo, entonces se muestra el error y no se aplica.
- Dado dos estaciones, cuando cada una tiene su formato, entonces cada mensaje se interpreta con el de su estación.
**Bloqueada por:** `PC-02` / `PA-50` (modelo del mensaje).

### HU-2.5.4 Probar un formato de mensaje antes de guardarlo
**Requisitos asociados:** `RF-262`
**Descripción:** Como Administrador, quiero pegar un mensaje JSON de ejemplo y ver cómo se interpretaría, para evitar romper la recepción con un formato erróneo.
**Criterios de aceptación:**
- Dado un JSON de ejemplo, cuando pulso *Probar*, entonces muestra estación, fecha, valores reconocidos, campos faltantes y errores.
- Dado un mensaje que no cumple el formato, cuando pruebo, entonces se indica cuál campo falla.
- Dado la prueba, cuando termina, entonces no se almacena ninguna lectura.

### HU-2.5.5 Versionar el formato del mensaje
**Requisitos asociados:** `RF-263`, `RF-264`
**Descripción:** Como Administrador, quiero que se conserve cada versión del formato con su fecha y autor, para saber qué cambió y volver atrás si algo falla.
**Criterios de aceptación:**
- Dado un formato guardado, cuando se aplica, entonces los mensajes posteriores se interpretan con él.
- Dado el historial, cuando lo consulto, entonces veo cada versión con fecha y administrador.
- Dado un mensaje que no cumple la versión vigente, cuando llega, entonces se rechaza y se registra.

## F2.6 Estados automáticos y alertas — Área: Alertas y configuración — Must (estados) / Should (alertas por umbral)

**Escenarios de validación de la Feature**
1. Una estación cambia sola de *Active* a *Warning* o *Error* según el estado de sus sensores y su conexión.
2. Una lectura que supera el umbral genera una alerta *Warning* o *Critical*, y el contador de la barra lateral sube.
3. Un administrador abre la alerta, ve la evidencia y queda marcada como vista solo para él.
4. Las acciones sobre estaciones generan alertas *Informative* con el administrador involucrado.

### HU-2.6.1 Calcular el estado de los sensores y de las estaciones
**Requisitos asociados:** `RN-15`, `RN-16`, `RF-15`
**Descripción:** Como Visitante, quiero ver el estado real de cada estación y sensor, para saber si sus datos son confiables.
**Criterios de aceptación:**
- Dado un sensor sin datos o con valor centinela, cuando se calcula, entonces queda *Offline*.
- Dado un sensor con valores sobre un umbral o anomalía, cuando se calcula, entonces queda *Warning*; en otro caso, *Ok*.
- Dado una estación, cuando algún sensor está *Offline* o está desconectada, entonces su estado es *Error*; si no, *Warning* si algún sensor lo está; si no, *Active*.
- Dado un cambio de estado, cuando se calcula, entonces se refleja según el intervalo de actualización configurado.

### HU-2.6.2 Generar alertas por umbral (Warning y Critical)
**Requisitos asociados:** `RF-150`, `RF-151`, `RN-10`, `S-05`
**Descripción:** Como Administrador, quiero recibir alertas cuando un valor supere el umbral de advertencia o el crítico, para reaccionar a una mala calidad del aire.
**Criterios de aceptación:**
- Dado un valor que supera el umbral de advertencia sin superar el crítico, cuando llega, entonces se genera una alerta *Warning*.
- Dado un valor que supera el umbral crítico, cuando llega, entonces se genera una alerta *Critical*.
- Dado una variable sin umbrales definidos, cuando llega un valor, entonces no se genera alerta.
**Bloqueada por:** `S-05` (umbrales definidos por Ambiental).

### HU-2.6.3 Generar alertas Informative por eventos
**Requisitos asociados:** `RF-152`, `RN-26`, `RNF-06`
**Descripción:** Como Administrador, quiero que las acciones y los problemas de conexión queden como alertas informativas, para tener trazabilidad de lo que pasa en la plataforma.
**Criterios de aceptación:**
- Dado una acción sobre una estación (crear, editar, habilitar, deshabilitar, mostrar, eliminar, asignar o retirar sensores, regenerar credenciales), cuando se completa, entonces genera una alerta con el administrador, la fecha y la hora.
- Dado un problema (tiempo sin conexión, mensaje inválido, marca de tiempo corregida), cuando ocurre, entonces genera una alerta sin repetirse en el mismo episodio.
- Dado una alerta *Informative*, cuando se consulta, entonces explica qué se encontró y por qué se generó.

### HU-2.6.4 Listar, filtrar y marcar alertas como vistas (V-16)
**Requisitos asociados:** `RF-153` a `RF-158`, `RF-G05`, `RN-09`, `RN-22`
**Descripción:** Como Administrador, quiero ver las alertas ordenadas, filtrarlas y marcarlas como vistas, para saber cuáles me faltan por revisar.
**Criterios de aceptación:**
- Dado la vista de alertas, cuando la abro, entonces veo una tarjeta por alerta con estado, tipo, estación, fecha y hora y usuario involucrado, de la más reciente a la más antigua.
- Dado los filtros, cuando selecciono estación, estado, vista/no vista o rango de fechas, entonces la lista se actualiza.
- Dado una alerta, cuando la marco como vista o no vista, entonces la marca solo cambia para mí.
- Dado la barra lateral, cuando hay alertas sin ver, entonces el contador de *Alertas* muestra cuántas.
- Dado una alerta, cuando se genera, entonces no se envía por correo ni *push*.

### HU-2.6.5 Consultar el detalle de una alerta (V-17)
**Requisitos asociados:** `RF-160` a `RF-164`
**Descripción:** Como Administrador, quiero ver la información y la evidencia de una alerta, para decidir qué hacer.
**Criterios de aceptación:**
- Dado una tarjeta, cuando hago clic, entonces se abre el detalle y la alerta queda como vista para mí.
- Dado una alerta *Warning* o *Critical*, cuando abro el detalle, entonces veo una tabla con los últimos 10 registros del sensor en el rango correspondiente.
- Dado una alerta *Informative*, cuando abro el detalle, entonces veo la explicación y no una tabla.
- Dado una estación eliminada, cuando la alerta la menciona, entonces el enlace lleva a V-18.

## F2.7 Estaciones eliminadas — Área: Estaciones y sensores — Could

**Escenarios de validación de la Feature**
1. Un administrador abre la lista de estaciones eliminadas y ve quién las eliminó, cuándo y por qué.

### HU-2.7.1 Consultar las estaciones eliminadas (V-18)
**Requisitos asociados:** `RF-170`, `RF-171`, `RN-04`, `PA-44`
**Descripción:** Como Administrador, quiero ver las estaciones eliminadas con su motivo y responsable, para conservar la trazabilidad.
**Criterios de aceptación:**
- Dado el botón *Estaciones eliminadas* del listado, cuando lo pulso, entonces se abre la vista.
- Dado la vista, cuando hay estaciones *Deleted*, entonces cada tarjeta muestra nombre, ID, dirección, fecha, administrador y motivo.
- Dado que no hay estaciones eliminadas, cuando abro la vista, entonces se muestra el mensaje correspondiente.
- Dado un visitante, cuando intenta abrir la vista, entonces se rechaza.

---

# E3. Consulta pública, acceso y operación de la plataforma (`OE3`)

## F3.1 Mapa de estaciones por umbrales — Área: Consulta pública — Must

**Escenarios de validación de la Feature**
1. Una persona sin sesión abre el mapa y ve las estaciones en su ubicación, con el color según el nivel de alerta de sus variables.
2. Al pasar el cursor sobre una estación se ve el resumen y al hacer clic se abre su detalle.
3. Una estación sin datos o desconectada aparece en gris y opaca.
4. El mapa se actualiza según el intervalo configurado.

### HU-3.1.1 Ver el mapa con las estaciones
**Requisitos asociados:** `RF-10`, `RF-13`, `RF-14`, `RF-G07`, `RN-27`
**Descripción:** Como Visitante, quiero ver un mapa con la ubicación de las estaciones, para saber dónde se mide la calidad del aire de Rionegro.
**Criterios de aceptación:**
- Dado que no he iniciado sesión, cuando abro el mapa, entonces veo un marcador por estación, sin registrarme.
- Dado un marcador, cuando hago clic, entonces se abre el detalle de la estación.
- Dado estaciones *Hidden* o *Deleted*, cuando abro el mapa, entonces no aparecen, ni para visitantes ni para administradores.
- Dado que no hay estaciones registradas, cuando abro el mapa, entonces veo un mensaje.

### HU-3.1.2 Color del marcador según los umbrales
**Requisitos asociados:** `RF-11`, `PC-22`, `PA-24`, `RNF-02`, `RG-06`
**Descripción:** Como Visitante, quiero que cada estación tenga un color según el nivel de alerta de sus variables, para entender de un vistazo cómo está el aire.
**Criterios de aceptación:**
- Dado una estación con variables bajo los umbrales, cuando miro el mapa, entonces su marcador tiene el color de "sin alerta".
- Dado una estación con variables en alerta, cuando miro el mapa, entonces toma el color del nivel más alto y se indican las variables en alerta.
- Dado una estación sin datos o desconectada, cuando miro el mapa, entonces aparece en gris y opaca.
- Dado el color, cuando se muestra, entonces también hay texto del nivel (no solo color) y una leyenda con un aviso de que los datos son indicativos.
**Bloqueada por:** `PC-22` (evaluación de la última lectura o promedio, color por nivel más alto, umbrales globales o por estación), `S-05`.

### HU-3.1.3 Resumen de la estación al pasar el cursor
**Requisitos asociados:** `RF-12`, `C-02`
**Descripción:** Como Visitante, quiero ver un resumen al pasar el cursor sobre una estación, para consultar lo esencial sin salir del mapa.
**Criterios de aceptación:**
- Dado un marcador, cuando paso el cursor, entonces veo nombre, ID, estado, dirección y estado de cada sensor.
- Dado una pantalla táctil, cuando toco un marcador, entonces puedo ver el resumen y acceder al detalle.

### HU-3.1.4 Actualización automática del mapa
**Requisitos asociados:** `RF-15`, `RF-141`
**Descripción:** Como Visitante, quiero que el mapa se actualice solo, para ver el estado reciente sin recargar la página.
**Criterios de aceptación:**
- Dado el intervalo configurado en V-15, cuando transcurre, entonces el mapa actualiza los estados y colores.
- Dado un fallo en la actualización, cuando ocurre, entonces se mantiene lo último mostrado y se avisa que puede estar desactualizado.

## F3.2 Listado y detalle de estaciones con gráficos y tablas — Área: Consulta pública — Must

**Escenarios de validación de la Feature**
1. Una persona sin sesión ve el listado de estaciones y compara una variable entre varias estaciones en el gráfico.
2. Abre el detalle de una estación, ve las tarjetas de cada sensor con su último valor y su gráfico histórico.
3. Compara el mismo dato medido por dos sensores en el mismo gráfico.
4. Consulta la tabla de los últimos registros filtrando por sensor y variable.

### HU-3.2.1 Listado de estaciones (V-03)
**Requisitos asociados:** `RF-20`, `RF-27`, `RF-28`, `RF-29`
**Descripción:** Como Visitante, quiero ver las estaciones en tarjetas con su estado, para encontrar la que me interesa.
**Criterios de aceptación:**
- Dado el listado, cuando lo abro, entonces cada tarjeta muestra nombre, ID, estado, dirección y estado de cada sensor.
- Dado una tarjeta, cuando hago clic, entonces se abre el detalle.
- Dado que soy administrador, cuando veo el listado, entonces veo también las estaciones ocultas con el indicador *Oculta* y los botones de gestión.
- Dado que no hay estaciones, cuando abro el listado, entonces se muestra un mensaje.

### HU-3.2.2 Gráfico histórico comparativo del listado
**Requisitos asociados:** `RF-21`, `RF-22`, `RF-23`, `RN-02`, `RNF-04`
**Descripción:** Como Investigador, quiero graficar una variable de un sensor para una, varias o todas las estaciones, para comparar su comportamiento.
**Criterios de aceptación:**
- Dado los filtros de estación, sensor, variable y rango, cuando los selecciono, entonces el gráfico muestra la serie de cada estación.
- Dado un sensor elegido, cuando abro el filtro de variable, entonces solo lista las variables de ese sensor.
- Dado un rango de 2 años, cuando lo selecciono, entonces carga en un tiempo razonable con datos agregados.
- Dado un periodo sin datos, cuando se grafica, entonces se muestra como hueco, sin interpolar.
- Dado que no hay datos para los filtros, cuando se grafica, entonces se muestra un mensaje.

### HU-3.2.3 Tabla de últimos registros del listado
**Requisitos asociados:** `RF-24`, `RF-25`, `RF-26`
**Descripción:** Como Visitante, quiero ver los últimos 10, 20, 50 o 100 registros de todas las estaciones y filtrarlos, para revisar los datos recibidos.
**Criterios de aceptación:**
- Dado la tabla, cuando elijo la cantidad de registros, entonces se muestran esos registros.
- Dado los filtros por estación, sensor y variable, cuando los aplico, entonces la tabla se actualiza.
- Dado el botón *Generar archivo de descarga*, cuando lo pulso, entonces se abre V-05 con los filtros precargados.

### HU-3.2.4 Detalle de una estación (V-04)
**Requisitos asociados:** `RF-30`, `RF-31`
**Descripción:** Como Visitante, quiero ver el detalle de una estación y el último valor de cada sensor, para entender qué mide y cómo está.
**Criterios de aceptación:**
- Dado el detalle, cuando lo abro, entonces veo ID, nombre, estado, dirección, mapa pequeño, descripción y fecha y hora del último envío.
- Dado cada sensor asignado, cuando miro el detalle, entonces hay una tarjeta con su nombre, estado y el último valor de cada variable con su unidad.
- Dado una estación sin datos, cuando abro el detalle, entonces se indica que no ha recibido datos.

### HU-3.2.5 Gráfico histórico y comparación de sensores en el detalle
**Requisitos asociados:** `RF-32`, `RF-33`, `RF-34`, `RNF-04`
**Descripción:** Como Investigador, quiero graficar una variable de un sensor, o comparar la misma variable medida por distintos sensores de la estación, para evaluar la consistencia de los sensores.
**Criterios de aceptación:**
- Dado el modo una variable, cuando elijo sensor, variable y rango, entonces se grafica su evolución.
- Dado el modo comparación, cuando elijo una variable compartida (por ejemplo PM2.5 del Winsen y del Honeywell), entonces ambas series aparecen en el mismo gráfico.
- Dado el rango, cuando elijo una de las opciones de la sección 2.7, entonces el gráfico se actualiza.
- Dado un periodo sin datos, cuando se grafica, entonces se muestra como hueco.

### HU-3.2.6 Tabla de últimos registros del detalle
**Requisitos asociados:** `RF-35`, `RF-36`
**Descripción:** Como Visitante, quiero ver los últimos registros de una estación y descargarlos, para revisar lo que envió.
**Criterios de aceptación:**
- Dado la tabla, cuando elijo 10, 20, 50 o 100 registros y filtro por sensor y variable, entonces se muestran los datos correspondientes.
- Dado el botón *Generar archivo de descarga*, cuando lo pulso, entonces se abre V-05 con la estación ya seleccionada.

### HU-3.2.7 Lenguaje claro, aviso de datos indicativos y diseño adaptable
**Requisitos asociados:** `RNF-01`, `RNF-02`, `RNF-05`, `RNF-12`, `R-07`, `RG-06`, `RF-G01`, `RF-G02`, `RF-G06`
**Descripción:** Como Visitante, quiero que la plataforma use un lenguaje comprensible, funcione en mi celular y me advierta que los datos son indicativos, para no confundirlos con mediciones oficiales.
**Criterios de aceptación:**
- Dado cualquier vista pública, cuando la abro en celular, tableta o computador, entonces se adapta y la barra lateral se contrae en un botón de menú en el celular.
- Dado un estado, cuando se muestra, entonces también hay texto, no solo color.
- Dado los datos, cuando se muestran, entonces hay un aviso visible de que provienen de sensores de bajo costo y son indicativos.
- Dado una fecha, cuando se muestra, entonces usa la zona horaria de Colombia (UTC−5) y un formato uniforme.
- Dado cualquier página, cuando la abro, entonces el pie de página muestra el correo de contacto.

## F3.3 Descarga de datos — Área: Descargas — Must

**Escenarios de validación de la Feature**
1. Una persona sin sesión elige estaciones, variables y fechas, genera un CSV y lo descarga.
2. Hace lo mismo con JSON.
3. Cancela una generación en curso.
4. Con fechas inválidas, el sistema no inicia la generación.
5. Al superar el límite de solicitudes, el sistema lo informa.

### HU-3.3.1 Generar un archivo CSV o JSON (V-05)
**Requisitos asociados:** `RF-40`, `RF-41`, `RF-49`, `RN-27`
**Descripción:** Como Visitante, quiero elegir estaciones, sensores, variables y un rango de fechas y generar un archivo CSV o JSON, para usar los datos en mi propio análisis.
**Criterios de aceptación:**
- Dado el formulario, cuando elijo tipo, estaciones, datos y fechas y pulso *Generar archivo*, entonces inicia la generación.
- Dado filtros incompletos o fecha inicial posterior a la final, cuando pulso *Generar archivo*, entonces se muestra el error y no inicia.
- Dado que llego desde una tabla con filtros, cuando abro V-05, entonces los filtros llegan precargados.
- Dado el archivo, cuando se genera, entonces incluye la cita del macroproyecto.
**Bloqueada por:** `PC-14` (texto de la cita y licencia, antes del despliegue).

### HU-3.3.2 Seguimiento, cancelación y descarga del archivo
**Requisitos asociados:** `RF-43`, `RF-44`, `RF-45`, `RF-46`
**Descripción:** Como Visitante, quiero ver el estado y el avance de la generación, cancelarla y descargar el archivo cuando esté listo, para saber qué está pasando.
**Criterios de aceptación:**
- Dado una generación en curso, cuando miro el panel, entonces veo el estado y el porcentaje de avance.
- Dado el estado *Validando* o *Generando*, cuando miro el panel, entonces aparece *Cancelar*; en otros estados no.
- Dado el estado *Generado*, cuando miro el panel, entonces veo el tamaño y el botón *Descargar*; antes no se puede descargar.
- Dado una cancelación, cuando la confirmo, entonces se detiene y puedo generar otra.

### HU-3.3.3 Archivos temporales y límites de uso
**Requisitos asociados:** `RF-48`, `RNF-10`, `RG-12`, `PA-46`
**Descripción:** Como Operador, quiero que los archivos sean temporales y que haya límites por IP, rango de fechas y tamaño, para evitar abusos que afecten el rendimiento o el costo.
**Criterios de aceptación:**
- Dado un archivo descargado o vencido, cuando pasa el tiempo de retención, entonces se elimina del servidor y no hay historial.
- Dado una IP que supera el límite de solicitudes, cuando genera otro archivo, entonces se rechaza con un mensaje claro.
- Dado un rango de fechas o tamaño por encima del máximo, cuando lo solicito, entonces se rechaza antes de generar.
- Dado que salgo de la vista antes de descargar, cuando vuelvo, entonces debo generar el archivo de nuevo.
**Bloqueada por:** `PA-46` (valores de los límites).

## F3.4 Inicio de sesión y recuperación de contraseña — Área: Acceso y cuentas — Must

**Escenarios de validación de la Feature**
1. Un administrador inicia sesión con su correo y contraseña y llega al mapa con las opciones de administrador.
2. Una cuenta eliminada o credenciales incorrectas no permiten entrar.
3. Un administrador olvida su contraseña, recibe un enlace por correo, la restablece e inicia sesión.
4. Un administrador con sesión cambia su contraseña desde el menú de perfil.
5. Un visitante no puede abrir ninguna vista de administrador.

### HU-3.4.1 Iniciar sesión (V-01)
**Requisitos asociados:** `RF-02`, `RF-03`, `RF-04`, `RF-06`, `RF-07`, `RF-09`
**Descripción:** Como Administrador, quiero iniciar sesión con mi correo y contraseña, para acceder a las funciones de administración.
**Criterios de aceptación:**
- Dado el botón *Iniciar sesión* de la barra lateral, cuando lo pulso, entonces se abre V-01.
- Dado credenciales válidas, cuando inicio sesión, entonces llego al mapa con las opciones de administrador.
- Dado credenciales inválidas o una cuenta *Deleted*, cuando intento iniciar, entonces se muestra un error y no se entra.
- Dado V-01, cuando la abro, entonces tiene los enlaces *¿Olvidó su contraseña?* y *Volver al mapa*.

### HU-3.4.2 Cerrar sesión y proteger las vistas de administrador
**Requisitos asociados:** `RF-05`, `RF-G03`, `RF-G04`, `RNF-03`, `RN-06`
**Descripción:** Como Administrador, quiero cerrar sesión desde cualquier vista y que las vistas de administración estén protegidas, para que nadie sin cuenta las use.
**Criterios de aceptación:**
- Dado el menú de perfil, cuando pulso *Cerrar sesión*, entonces sigo navegando como visitante.
- Dado un visitante, cuando abre la dirección de una vista de administrador, entonces se redirige a V-01.
- Dado una acción de administrador, cuando se llama sin sesión, entonces el servidor la rechaza.
- Dado un administrador con sesión, cuando veo la barra lateral, entonces aparecen las opciones de administración y no *Iniciar sesión*.

### HU-3.4.3 Solicitar la recuperación de contraseña (V-10, paso 1)
**Requisitos asociados:** `RF-90`, `RF-91`, `RF-94`, `RN-24`, `RNF-07`, `PA-29`
**Descripción:** Como Administrador, quiero pedir un enlace de recuperación con mi correo, para volver a entrar si olvidé mi contraseña.
**Criterios de aceptación:**
- Dado cualquier correo, cuando pulso *Enviar enlace*, entonces siempre veo el mismo mensaje neutro, exista o no la cuenta.
- Dado una cuenta activa, cuando envío el correo, entonces recibo un enlace de restablecimiento.
- Dado el botón *Reenviar enlace*, cuando lo uso, entonces hay una espera entre reenvíos y un máximo de solicitudes por hora.
**Bloqueada por:** `PA-29` (valores de reenvío), y servicio de correo (`PC-07`).

### HU-3.4.4 Restablecer la contraseña desde el enlace (V-10, paso 2)
**Requisitos asociados:** `RF-92`, `RF-93`, `RF-95`, `RN-07`, `RN-14`
**Descripción:** Como Administrador, quiero definir una nueva contraseña desde el enlace que recibí, para recuperar el acceso.
**Criterios de aceptación:**
- Dado un enlace válido, cuando lo abro, entonces veo el formulario de nueva contraseña y confirmación.
- Dado una contraseña que incumple la política o es igual a la anterior, cuando guardo, entonces se muestra el error.
- Dado un enlace vencido, usado o invalidado por uno más reciente, cuando lo abro, entonces se informa que no es válido.
- Dado un restablecimiento exitoso, cuando termina, entonces veo el mensaje de éxito y voy al inicio de sesión.

### HU-3.4.5 Cambiar la contraseña con la sesión iniciada (V-21)
**Requisitos asociados:** `RF-200`, `RF-202`, `RN-07`, `RN-14`
**Descripción:** Como Administrador, quiero cambiar mi contraseña verificando la actual, para mantener mi cuenta segura.
**Criterios de aceptación:**
- Dado la ventana, cuando ingreso una contraseña actual incorrecta, entonces se muestra el error.
- Dado una nueva contraseña igual a la anterior o que incumple la política, cuando guardo, entonces se rechaza.
- Dado datos válidos, cuando guardo, entonces la contraseña cambia.
- Dado el enlace *Olvidé mi contraseña*, cuando lo pulso, entonces se abre V-10.

### HU-3.4.6 Almacenar contraseñas de forma segura
**Requisitos asociados:** `RNF-07`, `RNF-08`, `RG-09`
**Descripción:** Como Investigador, quiero que las contraseñas se almacenen cifradas con un algoritmo de *hash*, para que no puedan leerse si se filtra la base de datos.
**Criterios de aceptación:**
- Dado la base de datos, cuando se revisa un administrador, entonces la contraseña es un *hash* con sal, no el texto.
- Dado el código, cuando se revisa, entonces no hay contraseñas ni secretos escritos en él.
- Dado el inicio de sesión, cuando hay intentos repetidos fallidos, entonces se aplica un límite de frecuencia.

## F3.5 Gestión de administradores y perfil — Área: Acceso y cuentas — Should / Could

**Escenarios de validación de la Feature**
1. Un administrador registra a otro y el nuevo puede iniciar sesión.
2. Un administrador consulta y edita su nombre.
3. Un administrador elimina su cuenta y sus datos personales quedan anonimizados.

### HU-3.5.1 Registrar a otro administrador (V-13)
**Requisitos asociados:** `RF-120`, `RF-121`, `RF-122`, `RF-125`, `RF-322`, `RF-332`, `RF-350` a `RF-353`, `RN-11`, `RN-12`, `RN-19`, `PA-48`
**Descripción:** Como Administrador, quiero registrar a un nuevo administrador con nombre y correo, para que otra persona pueda ayudar a operar la plataforma sin que yo conozca su contraseña.
**Criterios de aceptación:**
- Dado el formulario, cuando ingreso nombre y correo válidos, entonces la cuenta queda *New* con rol `admin` y se envía el enlace de activación a ese correo.
- Dado un correo ya registrado, cuando registro, entonces se muestra el error.
- Dado una cuenta *New*, cuando intenta iniciar sesión, entonces se rechaza con el mismo mensaje que cualquier credencial incorrecta.
- Dado un enlace de activación vigente (V-36), cuando la persona define una contraseña que cumple `RN-14`, entonces la cuenta pasa a *Active* y puede iniciar sesión.
- Dado un enlace usado, vencido (24 h) o reemplazado, cuando se abre, entonces se indica que no es válido.
- Dado una cuenta *New*, cuando reenvío el enlace desde V-33, entonces el anterior deja de servir.
- Dado un visitante, cuando intenta abrir V-13, entonces se rechaza (no hay registro público).
**Por validar:** `PA-48` (vigencia del enlace de 24 horas y reenvío: propuestos).

### HU-3.5.2 Consultar y editar mi perfil (V-11, V-12)
**Requisitos asociados:** `RF-100`, `RF-101`, `RF-110`
**Descripción:** Como Administrador, quiero ver mi nombre, correo y rol y editar mi nombre, para mantener mis datos al día.
**Criterios de aceptación:**
- Dado el perfil, cuando lo abro, entonces veo nombre, correo y rol y los botones *Editar perfil* y *Eliminar cuenta*.
- Dado la edición, cuando cambio el nombre y guardo, entonces se actualiza; el correo no es editable.
- Dado un nombre vacío, cuando guardo, entonces se muestra el error.

### HU-3.5.3 Eliminar mi cuenta (V-19)
**Requisitos asociados:** `RF-180`, `RF-181`, `RF-183`, `RN-20`, `PA-40`, `RNF-08`
**Descripción:** Como Administrador, quiero eliminar mi cuenta verificando mi contraseña, para que mis datos personales dejen de estar en la plataforma.
**Criterios de aceptación:**
- Dado la ventana, cuando muestro la advertencia, entonces indica que la acción es irreversible.
- Dado una contraseña incorrecta, cuando confirmo, entonces no se elimina.
- Dado una eliminación válida, cuando confirmo, entonces la cuenta pasa a *Deleted*, se cierra la sesión, se conserva el ID y se reemplazan nombre ("Usuario no disponible"), correo ficticio y contraseña (`NULL`).
- Dado una cuenta eliminada, cuando se intenta reactivar, entonces no es posible.
- Dado el último administrador activo, cuando intenta eliminarse, entonces se aplica la regla acordada.
**Bloqueada por:** `PA-40`.

## F3.6 Configuración de umbrales y del sistema — Área: Alertas y configuración — Should

**Escenarios de validación de la Feature**
1. Un administrador define los umbrales de una variable y el mapa y las alertas los usan.
2. El sistema impide guardar un umbral de advertencia mayor o igual que el crítico.
3. Un administrador cambia el intervalo de actualización y la plataforma lo respeta.

### HU-3.6.1 Configurar los umbrales de las variables (V-15)
**Requisitos asociados:** `RF-140`, `RF-144`, `S-05`, `PA-24`, `PC-22`
**Descripción:** Como Administrador, quiero definir para cada variable un umbral de advertencia y uno crítico, para que el mapa y las alertas reflejen los criterios de Ambiental.
**Criterios de aceptación:**
- Dado la tabla de variables del catálogo, cuando defino los umbrales de una variable, entonces se guardan con su unidad.
- Dado un umbral de advertencia mayor o igual que el crítico, cuando guardo, entonces se muestra el error y no se guarda.
- Dado un umbral guardado, cuando llega un valor nuevo, entonces las alertas y el color del mapa lo usan.
- Dado una variable nueva del catálogo, cuando abro la tabla, entonces aparece para definir sus umbrales.
**Bloqueada por:** `PA-24` (umbrales globales o por estación) y `S-05`.

### HU-3.6.2 Configurar el intervalo de actualización y los parámetros de conexión
**Requisitos asociados:** `RF-141`, `RF-142`, `RF-143`, `PA-25`, `PA-49`
**Descripción:** Como Administrador, quiero definir el intervalo de actualización de la página y los parámetros de conexión con las estaciones, para ajustar el comportamiento sin cambiar el código.
**Criterios de aceptación:**
- Dado el campo de intervalo, cuando elijo un valor permitido, entonces las vistas se actualizan con esa frecuencia.
- Dado el timeout y los reintentos, cuando los defino con valores válidos, entonces se guardan.
- Dado un valor inválido, cuando guardo, entonces se muestra el error y se conserva el anterior.
- Dado *Cancelar*, cuando lo pulso, entonces no se guardan cambios.
**Bloqueada por:** `PA-25`, `PA-49`.

## F3.7 Entornos, CI/CD y despliegue en producción — Área: Infraestructura y DevOps — Must

**Escenarios de validación de la Feature**
1. Un cambio fusionado en `develop` se compila, se prueba y se despliega automáticamente en `pruebas`.
2. Un despliegue a `produccion` solo ocurre tras la aprobación manual.
3. La plataforma está disponible en el dominio acordado con HTTPS.
4. Una persona sin sesión abre el mapa en producción.

### HU-3.7.1 Pipeline de integración continua
**Requisitos asociados:** `ADR-015`, `RNF-03`, sección 10
**Descripción:** Como Desarrollador, quiero un pipeline que compile, ejecute las pruebas y los linters en cada PR, para detectar errores antes de fusionar.
**Criterios de aceptación:**
- Dado un PR hacia `develop` o `main`, cuando se abre, entonces el pipeline compila, ejecuta las pruebas unitarias y los linters.
- Dado un fallo del pipeline, cuando ocurre, entonces el PR no se puede fusionar.
- Dado el pipeline, cuando se revisa, entonces no hay secretos en el repositorio y usa el variable group `plataforma-comun`.

### HU-3.7.2 Empaquetado reproducible de la plataforma
**Requisitos asociados:** `RG-08`, `RG-15`, `R-11`
**Descripción:** Como Operador, quiero que la plataforma se empaquete en contenedores, para poder restaurarla en otra instancia o proveedor.
**Criterios de aceptación:**
- Dado el repositorio, cuando se construye, entonces genera las imágenes del backend, el frontend y los servicios necesarios.
- Dado una máquina nueva, cuando se sigue el manual, entonces la plataforma se levanta con la misma configuración.
- Dado los límites de Oracle Always Free, cuando se ejecuta, entonces los contenedores caben en la memoria y el CPU disponibles.

### HU-3.7.3 Entornos `pruebas` y `produccion`
**Requisitos asociados:** sección 10, `S-09`, `PC-07`
**Descripción:** Como Desarrollador, quiero despliegue automático en `pruebas` y con aprobación manual en `produccion`, para validar con el PO antes de publicar.
**Criterios de aceptación:**
- Dado un merge en `develop`, cuando termina el pipeline, entonces se despliega en `pruebas`.
- Dado un despliegue a `produccion`, cuando se solicita, entonces requiere la aprobación del Estudiante 1 o del Investigador 1.
- Dado un despliegue fallido, cuando ocurre, entonces se puede volver a la versión anterior.

### HU-3.7.4 Publicar la plataforma en el dominio con HTTPS
**Requisitos asociados:** `R-11`, `PC-07`, `RNF-09`
**Descripción:** Como Visitante, quiero entrar a la plataforma desde una dirección web segura, para consultar los datos con confianza.
**Criterios de aceptación:**
- Dado el subdominio acordado con el propietario del dominio, cuando abro la dirección, entonces carga la plataforma por HTTPS con certificado válido.
- Dado una dirección con HTTP, cuando se abre, entonces se redirige a HTTPS.
- Dado el certificado, cuando está por vencer, entonces se renueva sin intervención o hay una alerta previa.
**Bloqueada por:** `PC-07` (reunión con Juan Camilo para subdominio y DNS).

### HU-3.7.5 Verificar los límites de Oracle Always Free
**Requisitos asociados:** `RG-15`, `S-09`, tag `spike`
**Descripción:** Como Desarrollador, quiero medir si el plan Always Free alcanza para la aplicación y la base de datos con el volumen real, para decidir el stack con evidencia.
**Criterios de aceptación:**
- Dado el simulador con 5 estaciones durante varios días, cuando se mide el uso, entonces se registran CPU, memoria, disco y transferencia.
- Dado el crecimiento proyectado a 24 meses, cuando se compara con el almacenamiento disponible, entonces se documenta si alcanza o qué política de agregación y retención se necesita.
- Dado el riesgo de que Oracle recupere instancias inactivas, cuando se documenta, entonces se define cómo se evita o se mitiga.

## F3.8 Seguridad, respaldos y monitoreo — Área: Infraestructura y DevOps — Must

**Escenarios de validación de la Feature**
1. Se restaura un respaldo en una instancia nueva y la plataforma recupera sus datos.
2. El Operador recibe un aviso cuando la plataforma o el bróker dejan de responder.
3. Un intento de enviar datos con credenciales falsas o a un tópico ajeno es rechazado.

### HU-3.8.1 Respaldos automáticos de la base de datos
**Requisitos asociados:** `RG-05`, `RG-15`, `R-02`
**Descripción:** Como Operador, quiero respaldos automáticos fuera del servidor principal, para no perder los datos si falla la máquina.
**Criterios de aceptación:**
- Dado la programación, cuando llega la hora, entonces se genera una copia de la base de datos en un almacenamiento externo a Oracle.
- Dado un respaldo, cuando falla, entonces se avisa al Operador.
- Dado la política de retención, cuando se aplica, entonces los respaldos antiguos se depuran sin exceder el almacenamiento.

### HU-3.8.2 Prueba de restauración de un respaldo
**Requisitos asociados:** `RG-05`, criterio de éxito del objetivo 3
**Descripción:** Como Operador, quiero probar periódicamente que un respaldo se puede restaurar, para confiar en él cuando haga falta.
**Criterios de aceptación:**
- Dado un respaldo reciente, cuando se restaura en una instancia de prueba, entonces los datos y las estaciones coinciden con el original.
- Dado la prueba, cuando termina, entonces queda un registro con fecha, resultado y duración.

### HU-3.8.3 Seguridad de la plataforma y del bróker
**Requisitos asociados:** `RG-09`, `RNF-03`, `RNF-09`, `RNF-10`
**Descripción:** Como Operador, quiero firewall, actualizaciones, límites de frecuencia y control de acceso por tópico, para reducir el riesgo de ataques o de datos falsos.
**Criterios de aceptación:**
- Dado el servidor, cuando se revisa, entonces solo expone los puertos necesarios y tiene el firewall configurado.
- Dado una estación con credenciales válidas, cuando intenta publicar en el tópico de otra estación, entonces el bróker lo rechaza.
- Dado un formulario con entrada maliciosa (por ejemplo, inyección de consultas), cuando se envía, entonces se rechaza y no se ejecuta.
- Dado las dependencias, cuando se ejecuta la auditoría en el pipeline, entonces se reportan las vulnerabilidades conocidas.
- Dado una IP con muchas solicitudes, cuando supera el límite, entonces se limita.

### HU-3.8.4 Monitoreo básico y alertas de operación
**Requisitos asociados:** `RG-02`, `RG-15`, `R-01`
**Descripción:** Como Operador, quiero que se me avise si la plataforma, el bróker o el almacenamiento fallan o se acercan a un límite, para actuar antes de que afecte a los usuarios.
**Criterios de aceptación:**
- Dado la plataforma caída, cuando pasa el tiempo definido, entonces se envía un aviso al Operador.
- Dado el uso de disco por encima de un porcentaje definido, cuando se detecta, entonces se avisa.
- Dado el costo mensual de los servicios, cuando se acerca al presupuesto, entonces se configuran alertas de facturación.

## F3.9 Manuales y plan de operación a 24 meses — Área: Infraestructura y DevOps — Must

**Escenarios de validación de la Feature**
1. El PO revisa el plan de operación y confirma la proyección de costos, la estrategia y los riesgos.
2. Una persona nueva sigue el manual de despliegue y levanta la plataforma.
3. Un administrador nuevo usa el manual de usuario para registrar una estación.

### HU-3.9.1 Manual de despliegue
**Requisitos asociados:** DOC-18, `RG-15`
**Descripción:** Como Operador, quiero un manual paso a paso de despliegue y recuperación, para reconstruir la plataforma si hace falta.
**Criterios de aceptación:**
- Dado el manual, cuando una persona que no participó en el desarrollo lo sigue, entonces levanta la plataforma en una máquina nueva.
- Dado el manual, cuando se revisa, entonces cubre el despliegue, las variables y secretos, los respaldos, la restauración y el cambio de proveedor.

### HU-3.9.2 Manual de usuario y manual técnico
**Requisitos asociados:** DOC-19, DOC-20
**Descripción:** Como Administrador, quiero un manual de usuario y uno técnico, para operar y mantener la plataforma sin depender de los estudiantes.
**Criterios de aceptación:**
- Dado el manual de usuario, cuando lo sigo, entonces puedo crear una estación, asignar sensores, regenerar credenciales, configurar umbrales y exportar datos.
- Dado el manual técnico, cuando lo reviso, entonces explica la arquitectura, el modelo de datos, el contrato MQTT y las convenciones del código.

### HU-3.9.3 Plan de operación a 24 meses
**Requisitos asociados:** `OE3`, `R-01`, `R-02`, `PC-06`, `PC-15`
**Descripción:** Como Investigador, quiero un documento de operación a 24 meses con costos, estrategia, riesgos y mitigaciones, para mantener la plataforma cuando los estudiantes se hayan ido.
**Criterios de aceptación:**
- Dado el documento, cuando se revisa, entonces tiene la proyección de costos dentro de $2.000.000 COP, incluida la variación al agregar estaciones, sensores o variables.
- Dado el documento, cuando se revisa, entonces define el responsable, la estrategia de mantenimiento, las renovaciones (dominio, certificado, créditos) y los riesgos con su mitigación.
- Dado la retención de datos, cuando se documenta, entonces refleja la decisión sobre qué pasa con la plataforma y los datos al terminar los 24 meses.
**Bloqueada por:** `PC-06`, `PC-15`.

---

# E4. Calibración y analítica de datos (`OE4`)

> **Nota general:** toda la Feature E4 es preliminar y está en espera del documento de analítica (`PC-17`). Las historias fijan la base común (estaciones de referencia, entrenamiento y comparación de RLM y ANN, `RG-10`); sus criterios se afinan cuando lleguen los requisitos de los investigadores. Hasta entonces se prueban con datos simulados (`PC-19`).

## F4.1 Diseño de la metodología de calibración — Área: Analítica y calibración — Must

**Escenarios de validación de la Feature**
1. Ambiental y los estudiantes revisan el diseño experimental y lo aprueban.
2. El documento define las métricas y los valores de aceptación.

### HU-4.1.1 Diseño experimental de la calibración
**Requisitos asociados:** DOC-17, `PC-17`, `PC-19`, `PC-10`, `RG-11`
**Descripción:** Como Investigador, quiero un diseño experimental de la calibración (datos, variables, modelos, periodo de co-ubicación y métricas), para que los resultados sean válidos y reproducibles.
**Criterios de aceptación:**
- Dado el diseño, cuando se revisa, entonces define las variables prioritarias, los modelos a comparar (RLM y ANN como mínimo), el periodo de co-ubicación y la alineación de series.
- Dado la estación de referencia, cuando se describe, entonces documenta su precisión y aclara si el resultado es una intercalibración.
- Dado el diseño, cuando Ambiental lo aprueba, entonces queda registrado en el acta.
**Bloqueada por:** `PC-17`, `PC-19`, `PC-10`.

### HU-4.1.2 Métricas y valores de aceptación
**Requisitos asociados:** `PC-17`, `RN-31`, `RF-293`
**Descripción:** Como Investigador, quiero acordar las métricas de precisión y de costo computacional y sus valores de aceptación, para decidir cuándo un modelo es suficientemente bueno.
**Criterios de aceptación:**
- Dado el documento, cuando se revisa, entonces lista las métricas (por ejemplo, error y coeficiente de determinación) y el costo computacional (tiempo y memoria).
- Dado los valores de aceptación, cuando se acuerdan, entonces quedan documentados y se enlazan con los criterios de éxito del objetivo 4.
**Bloqueada por:** `PC-17`.

## F4.2 Estaciones de referencia — Área: Analítica y calibración — Should

**Escenarios de validación de la Feature**
1. ~~Un administrador registra una estación de la plataforma como referencia.~~ *(Retirado: V-29 se retiró; en cada calibración se elige directamente cualquier estación registrada, `RN-36`.)*
2. El sistema alinea en el tiempo las lecturas de la estación a calibrar y la referencia.

> **Aclaración de alcance:** la especificación v6 **retiró V-29** (fuentes de referencia): no se usan fuentes externas ni se marca ninguna estación como referencia; en cada calibración el administrador elige, en V-30, cualquier estación registrada (`RN-36`). Se retiran `RF-280` a `RF-284`.

### HU-4.2.1 Registrar una estación como referencia (V-29) — *Retirada*

> **Retirada** (especificación v6): V-29 y `RF-280` a `RF-284` ya no existen; las estaciones caseras se registran como cualquier otra (V-14) y la referencia se elige en V-30. Se conserva el texto y el identificador por trazabilidad: **no se crea en Azure Boards**.

**Requisitos asociados:** `RF-280`, `RF-283`, `PC-10`, `S-11`
**Descripción:** Como Administrador, quiero marcar una estación registrada como fuente de referencia, para compararla con otra al calibrar.
**Criterios de aceptación:**
- Dado el listado de estaciones, cuando selecciono una como referencia, entonces queda disponible en el módulo de calibración.
- Dado una referencia, cuando la edito, deshabilito o elimino, entonces se aplica sin afectar los datos ya almacenados.
- Dado que la referencia sea una estación casera, cuando la registro, entonces puedo indicar si se oculta del público.
**Bloqueada por:** `PC-10` (si se marca como "de referencia" y si se oculta).

### HU-4.2.2 Alinear en el tiempo las lecturas de dos estaciones
**Requisitos asociados:** `RF-291`, `PC-10`
**Descripción:** Como Administrador, quiero que las lecturas de la estación y de la referencia se promedien en un intervalo común, para compararlas aunque no coincidan los segundos.
**Criterios de aceptación:**
- Dado dos series, cuando se alinean con el intervalo común (propuesto: promedios por minuto), entonces cada punto comparado tiene datos de ambas.
- Dado un periodo sin datos en alguna estación, cuando se alinea, entonces ese periodo se excluye y no se interpola.
**Bloqueada por:** `PC-10`.

## F4.3 Entrenamiento y comparación de modelos — Área: Analítica y calibración — Must

**Escenarios de validación de la Feature**
1. Un administrador configura una calibración (estación, sensor, variable, referencia, periodo) y entrena RLM y ANN con los mismos datos.
2. Ve la comparación de ambos modelos por precisión y costo computacional.
3. El entrenamiento corre en segundo plano y la consulta de datos sigue funcionando.
4. Descarga el modelo elegido. Los resultados no se guardan en la plataforma.

### HU-4.3.1 Configurar una calibración (V-30)
**Requisitos asociados:** `RF-290`, `RF-296`, `RN-31`, `RNF-06`
**Descripción:** Como Administrador, quiero configurar una calibración eligiendo estación, sensor, variable, referencia, periodo, variables auxiliares y modelos, para entrenar con los datos adecuados.
**Criterios de aceptación:**
- Dado el formulario, cuando elijo los parámetros y pulso *Entrenar*, entonces se valida que el periodo tenga datos suficientes de la estación y de la referencia.
- Dado un periodo sin datos suficientes o sin coincidencia temporal, cuando intento entrenar, entonces se muestra el motivo y no inicia.
- Dado los modelos, cuando los elijo, entonces RLM y ANN siempre se entrenan con los mismos datos.

### HU-4.3.2 Entrenar modelos de regresión lineal múltiple y ANN
**Requisitos asociados:** `RF-292`, `RN-31`, `RNF-11`, `S-12`
**Descripción:** Como Administrador, quiero entrenar un modelo RLM y una ANN con los mismos datos, para compararlos.
**Criterios de aceptación:**
- Dado una configuración válida, cuando entreno, entonces los datos se dividen en entrenamiento y prueba en orden temporal (propuesto: 70 % / 30 %).
- Dado el entrenamiento, cuando se ejecuta, entonces corre en segundo plano, con un límite de entrenamientos simultáneos, sin afectar la consulta de datos.
- Dado el entrenamiento en curso, cuando miro el estado, entonces veo el avance y puedo cancelarlo.
- Dado un error en el entrenamiento, cuando ocurre, entonces se informa y no se guarda ningún modelo.

### HU-4.3.3 Comparar los resultados de los modelos (`C-11`)
**Requisitos asociados:** `RF-293`, `RF-294`, `RF-295`, `PC-17`
**Descripción:** Como Investigador, quiero ver las métricas de precisión y de costo computacional de cada modelo y los gráficos de valor estimado frente a referencia, para elegir el mejor equilibrio.
**Criterios de aceptación:**
- Dado un entrenamiento terminado, cuando veo los resultados, entonces cada modelo muestra sus métricas de precisión y de costo computacional.
- Dado los resultados, cuando miro los gráficos, entonces veo valor estimado frente a referencia y las series original, calibrada y de referencia.
- Dado el modelo recomendado, cuando se destaca, entonces es el de mejor equilibrio según los valores de aceptación.
- Dado el modelo elegido, cuando pulso *Descargar modelo*, entonces se descarga (`.keras` para las redes neuronales; el formato de los demás está por definir, `PA-54`). Los resultados no se guardan: al salir de la vista se pierden (`RN-35`, `PCAL-13`).
**Bloqueada por:** `PC-17` (métricas y valores de aceptación).

### HU-4.3.4 Validar los modelos con datos separados
**Requisitos asociados:** `RN-32`, criterio de éxito del objetivo 4, DOC-17
**Descripción:** Como Investigador, quiero un informe de validación de los modelos con datos de prueba separados de los de entrenamiento, para confiar en los resultados.
**Criterios de aceptación:**
- Dado un modelo, cuando se valida, entonces las métricas se calculan solo con datos que no se usaron para entrenar.
- Dado el informe, cuando se revisa, entonces documenta datos usados, modelos, métricas y resultados.
- Dado los datos originales, cuando se calibra, entonces nunca se reemplazan por los calibrados.

## F4.4 Exportación de modelos — Área: Analítica y calibración — Must

**Escenarios de validación de la Feature**
1. ~~Un administrador lista los modelos, abre uno y ve su configuración y métricas.~~ *(Retirado: V-32 se retiró; los modelos no se guardan.)*
2. Descarga el modelo elegido desde V-30 y el archivo incluye sus metadatos.

### HU-4.4.1 Listar y consultar modelos (V-32) — *Retirada*

> **Retirada** (especificación v6): V-32 y `RF-310` a `RF-314` ya no existen porque los modelos no se guardan en la plataforma (`PCAL-01`, `PCAL-03`, `PCAL-13`). Se conserva el texto y el identificador por trazabilidad: **no se crea en Azure Boards**.

**Requisitos asociados:** `RF-310`, `RF-311`, `RF-313`
**Descripción:** Como Administrador, quiero ver los modelos guardados con su detalle y poder eliminarlos, para gestionar los que me sirven.
**Criterios de aceptación:**
- Dado la vista, cuando la abro, entonces veo tipo, algoritmo, estación, variables, métricas, fecha y autor de cada modelo.
- Dado los filtros por tipo, estación, variable y algoritmo, cuando los aplico, entonces la lista se actualiza.
- Dado un modelo, cuando hago clic, entonces veo configuración, periodo, métricas y gráficos.
- Dado un modelo, cuando lo elimino y confirmo, entonces desaparece de la lista.

### HU-4.4.2 Descargar el modelo elegido
**Requisitos asociados:** `RF-295`, `PA-54`, `PC-18`
**Descripción:** Como Administrador, quiero descargar el modelo que elegí en los resultados de la calibración, con sus metadatos, para usarlo fuera de la plataforma.
**Criterios de aceptación:**
- Dado el modelo elegido en V-30, cuando pulso *Descargar modelo*, entonces descargo un archivo en el formato acordado.
- Dado el archivo, cuando lo reviso, entonces incluye variables de entrada con unidades, periodo de entrenamiento y métricas.
- Dado el modelo exportado, cuando se carga en una herramienta externa, entonces produce el mismo resultado que en la plataforma.
**Bloqueada por:** `PA-54` / `PC-18` (formato y uso).

### HU-4.4.3 Aplicar un modelo a una estación (propuesto) — *Retirada*

> **Retirada** (especificación v6): `RF-297` establece que el sistema no aplica los modelos a los datos de la plataforma (`RN-35`). Se conserva el texto y el identificador por trazabilidad: **no se crea en Azure Boards**.

**Requisitos asociados:** `RF-314`, `RN-32`, `PA-53`
**Descripción:** Como Administrador, quiero aplicar un modelo de calibración a las lecturas de una estación, para ver los valores calibrados.
**Criterios de aceptación:**
- Dado un modelo aplicado, cuando se consulta la estación, entonces se pueden ver los valores originales, los calibrados o ambos (según lo decidido en `PA-53`).
- Dado un modelo aplicado, cuando se consultan los datos, entonces los originales siguen almacenados sin alteración.
**Bloqueada por:** `PA-53`. Se recomienda crearla solo si el PO lo confirma.

## F4.5 Estimación de variables — Área: Analítica y calibración — Could

**Escenarios de validación de la Feature**
1. Un administrador estima una variable (por ejemplo, temperatura) a partir de otras (por ejemplo, humedad) y ve las métricas.

### HU-4.5.1 Configurar una estimación de variables (V-31)
**Requisitos asociados:** `RF-300`, `RF-301`, `RF-302`
**Descripción:** Como Administrador, quiero elegir las variables de entrada, la variable a estimar, el origen de datos y el modelo, para estimar una variable a partir de otras correlacionadas.
**Criterios de aceptación:**
- Dado el formulario, cuando elijo una variable a estimar que también está entre las de entrada, entonces se muestra el error.
- Dado las variables elegidas, cuando consulto la matriz de correlación, entonces me ayuda a decidir cuáles usar.
- Dado datos insuficientes en el periodo, cuando intento entrenar, entonces se informa y no inicia.

### HU-4.5.2 Entrenar y descargar un modelo de estimación
**Requisitos asociados:** `RF-303`, `RF-304`, `RNF-11`
**Descripción:** Como Administrador, quiero ver los resultados de la estimación y descargar el modelo, para descargarlo y usarlo fuera de la plataforma.
**Criterios de aceptación:**
- Dado un entrenamiento terminado, cuando veo los resultados, entonces hay métricas y gráficos.
- Dado el modelo elegido, cuando pulso *Descargar modelo*, entonces se descarga. Los resultados no se guardan en la plataforma (`RN-35`).
**Bloqueada por:** `PC-17` (casos de estimación).

---

# Observaciones para el equipo

1. **Inconsistencias entre documentos que afectan las historias:**
   - `RF-11` y V-02 de la especificación todavía dicen que el color del marcador es el estado de la estación; `contextualizacion.md` (`PC-22`) lo cambia a los umbrales de las variables. **HU-3.1.2** sigue `contextualizacion.md`; hay que actualizar la especificación.
   - V-27 y `RN-29` de la especificación hablan de un formato único; el contexto establece **un formato por estación**. **HU-2.5.3** sigue el contexto.
   - ~~V-29 incluye fuentes externas~~ **Resuelto en la especificación v6 (`GC-009`):** V-29 y V-32 se retiraron; ver las historias HU-4.2.1, HU-4.4.1 y HU-4.4.3.
   - `RF-47`, `RF-42`, `RF-01`, `RF-08` y otros números no existen en la especificación (se omitieron): no se asocian a historias.
2. **No cubierto por una historia de usuario:** las alertas por correo y *push* (`RN-22`), el ICA (`PC-04`), los informes (`PC-13`), los microplásticos (`PC-08`) y el firmware/LoRa. Están fuera de alcance.
3. **Bugs y tareas:** los Bugs se gestionan en el backlog con los requisitos (§6). Las Tasks (≤ 1 día) se crean al planear cada Sprint, no aquí.
4. **Issues que desbloquean historias:** crear un Issue por cada `PA-xx`/`PC-xx` citado en **Bloqueada por** y vincularlo como *Predecessor*. Los más críticos para el MVP son `PC-02`, `PC-07`, `PC-22`, `S-05`, `PA-24`, `PA-29` y `PA-46`.
5. **Orden sugerido de creación** (prioridad del documento de contexto, sección 5): F2.1 → F2.2 → F3.1 y F3.2 → F3.3 → F3.4 → F2.3 a F2.5 → F4.x → F2.6 y F3.6 → F3.5 y F2.7. F3.7 a F3.9 y E1 se reparten durante todos los Sprints.

---

# Nota de alineación (2026-11-19)

Este documento había quedado en la versión del 26 de octubre, antes de `GC-009` (27 de octubre). Se alinearon con la especificación v6: una estación nueva queda en *NoData* y no en *Active* (HU-2.3.1); el tiempo máximo sin mensajes es de **10 minutos** por defecto y se configura en V-15 (HU-2.2.5); y en la Épica 4 **no se guardan modelos ni resultados**: se retiraron V-29, V-32 y las historias **HU-4.2.1, HU-4.4.1 y HU-4.4.3** (se conservan marcadas como retiradas y **no se crean en Azure Boards**), y *Guardar modelo* pasó a *Descargar modelo* (HU-4.3.3, HU-4.4.2 y HU-4.5.2). Las historias no son un documento controlado en `gestion_cambios.md`; los cambios de fondo ya están registrados allí.
