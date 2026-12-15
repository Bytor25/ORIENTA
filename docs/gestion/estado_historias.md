# Estado de las historias de usuario

**Fecha:** 2026-11-19. **Para qué sirve:** proponer en qué columna de Azure Boards poner cada historia (`pendientes.md`, A-10). El estado lo decide quien mueve la tarjeta; esto es el punto de partida, con lo que falta en cada caso. Los códigos entre paréntesis (A-01, C-02, D-05…) remiten a [`pendientes.md`](pendientes.md).

## Cómo leerlo

| Estado propuesto | Columna del tablero | Significa |
|------------------|---------------------|-----------|
| **Validación PO** | Validación PO (*Resolved*) | Implementada, con pruebas y unida a `develop`: el PO puede revisarla. La columna *Hecho* la mueve el PO, no el equipo |
| **En desarrollo** | En desarrollo (*Active*) | Hay algo concreto que falta (se indica) |
| **Nuevo** | Nuevo o Listo (*New*) | No iniciada |
| **Retirada** | No se crea | La especificación v6 la eliminó; se conserva solo por trazabilidad |

**Ninguna historia debe pasar a *Hecho* todavía.** La Definition of Done (`ADR-0020`) pide además que esté **desplegada en `pruebas`** y **aceptada por el PO**, y el entorno `pruebas` aún no existe (H-01). Mientras tanto, *Validación PO* significa "lista para revisar en una demostración local".

Una nota general para todas las historias de interfaz: **ninguna se ha visto en celular ni se ha ajustado a los mockups** (F-01, F-02).

## Resumen

| Estado | Historias |
|--------|:---------:|
| Validación PO | 51 |
| En desarrollo | 14 |
| Nuevo | 25 |
| Retirada | 3 |
| **Total** | **93** |

## Por Feature

Una Feature pasa a *Por validar* solo cuando **todas** sus historias están cerradas por el PO; hoy ninguna lo está.

| Feature | Validación PO | En desarrollo | Nuevo | Retirada | Columna de la Feature |
|---------|:-------------:|:-------------:|:-----:|:--------:|-----------------------|
| F1.1 Planeación y metodología | 4 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F1.2 Requisitos y diseño | 2 | 1 | 0 | 0 | En construcción |
| F1.3 Validación con usuarios | 0 | 0 | 2 | 0 | Nuevo |
| F1.4 Seguimiento, actas y documento del trabajo de grado | 0 | 1 | 1 | 0 | En construcción |
| F1.5 Cierre y transferencia de conocimiento | 0 | 0 | 2 | 0 | Nuevo |
| F2.1 Contrato de integración MQTT y simulador de estaciones | 2 | 2 | 0 | 0 | En construcción |
| F2.2 Recepción y validación de lecturas | 3 | 2 | 0 | 0 | En construcción |
| F2.3 Administración de estaciones | 5 | 1 | 0 | 0 | En construcción |
| F2.4 Catálogo de sensores y asignación a estaciones | 4 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F2.5 Credenciales y formato del mensaje por estación | 3 | 2 | 0 | 0 | En construcción |
| F2.6 Estados automáticos y alertas | 5 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F2.7 Estaciones eliminadas | 1 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F3.1 Mapa de estaciones por umbrales | 4 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F3.2 Listado y detalle de estaciones con gráficos y tablas | 4 | 3 | 0 | 0 | En construcción |
| F3.3 Descarga de datos | 3 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F3.4 Inicio de sesión y recuperación de contraseña | 6 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F3.5 Gestión de administradores y perfil | 3 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F3.6 Configuración de umbrales y del sistema | 2 | 0 | 0 | 0 | En construcción (todas en Validación PO) |
| F3.7 Entornos, CI/CD y despliegue en producción | 0 | 2 | 3 | 0 | En construcción |
| F3.8 Seguridad, respaldos y monitoreo | 0 | 0 | 4 | 0 | Nuevo |
| F3.9 Manuales y plan de operación a 24 meses | 0 | 0 | 3 | 0 | Nuevo |
| F4.1 Diseño de la metodología de calibración | 0 | 0 | 2 | 0 | Nuevo |
| F4.2 Estaciones de referencia | 0 | 0 | 1 | 1 | Nuevo |
| F4.3 Entrenamiento y comparación de modelos | 0 | 0 | 4 | 0 | Nuevo |
| F4.4 Exportación de modelos | 0 | 0 | 1 | 2 | Nuevo |
| F4.5 Estimación de variables | 0 | 0 | 2 | 0 | Nuevo |

## Por historia

### Épica 1

| Historia | Estado propuesto | Qué falta |
|----------|------------------|-----------|
| HU-1.1.1 Documento fundacional y decisión de metodología | **Validación PO** | Falta el aval del director |
| HU-1.1.2 Plan de gestión de riesgos | **Validación PO** | Falta el aval del director |
| HU-1.1.3 Plan de gestión de recursos y costos | **Validación PO** | Falta el aval del director |
| HU-1.1.4 Cronograma del proyecto | **Validación PO** | Falta el aval del director |
| HU-1.2.1 Especificación funcional validada | **Validación PO** | Falta el aval del director |
| HU-1.2.2 Mockups de las vistas | **En desarrollo** | Los mockups los hace otra persona (F-01) |
| HU-1.2.3 Arquitectura, modelo de datos y selección del stack | **Validación PO** | ADR en estado *Propuesta* hasta el aval del director (I-05) |
| HU-1.3.1 Pruebas de aceptación con los investigadores | **Nuevo** | No iniciada (F-04) |
| HU-1.3.2 Evaluación de usabilidad de las vistas públicas | **Nuevo** | No iniciada (F-04) |
| HU-1.4.1 Acta de cada Release | **En desarrollo** | Hay un borrador de acta; falta el acta real de un Release (I-06) |
| HU-1.4.2 Redacción del documento del trabajo de grado | **Nuevo** | No iniciada (I-06) |
| HU-1.5.1 Transferencia de conocimiento al Operador | **Nuevo** | No iniciada (H-07) |
| HU-1.5.2 Entrega de las cuentas de los servicios | **Nuevo** | No iniciada (H-07) |

### Épica 2

| Historia | Estado propuesto | Qué falta |
|----------|------------------|-----------|
| HU-2.1.1 Especificación del contrato de integración MQTT | **En desarrollo** | Falta que Electrónica acepte el contrato (C-04) |
| HU-2.1.2 Conexión de la plataforma al bróker MQTT | **En desarrollo** | Probado solo con un bróker de desarrollo; falta Mosquitto real con TLS (C-02) |
| HU-2.1.3 Simulador de estaciones | **Validación PO** | — |
| HU-2.1.4 Escenarios de fallo en el simulador | **Validación PO** | — |
| HU-2.2.1 Recibir y almacenar las lecturas | **En desarrollo** | Falta probar el almacenamiento en PostgreSQL con TimescaleDB (C-01) |
| HU-2.2.2 Validar la estructura y el origen del mensaje | **Validación PO** | — |
| HU-2.2.3 Validar rangos físicos y valores centinela | **En desarrollo** | El mecanismo funciona pero los rangos físicos están vacíos (D-07) |
| HU-2.2.4 Validar y corregir la marca de tiempo | **Validación PO** | — |
| HU-2.2.5 Detectar huecos "sin datos" y estaciones desconectadas | **Validación PO** | Tiempo de desconexión de 10 minutos por defecto, a confirmar (`PC-02`) |
| HU-2.3.1 Crear una estación (V-14) | **Validación PO** | Las credenciales no se instalan en un bróker real (C-02) |
| HU-2.3.2 Definir la ubicación de una estación (dirección, coordenadas o mapa) | **En desarrollo** | Falta elegir la ubicación con un clic en el mapa (E-07) |
| HU-2.3.3 Editar una estación (V-06) | **Validación PO** | — |
| HU-2.3.4 Deshabilitar, ocultar, habilitar y mostrar una estación (V-07) | **Validación PO** | — |
| HU-2.3.5 Eliminar una estación (V-08) | **Validación PO** | — |
| HU-2.3.6 Restringir la administración a administradores | **Validación PO** | — |
| HU-2.4.1 Consultar el catálogo con los sensores iniciales (V-25) | **Validación PO** | — |
| HU-2.4.2 Registrar y editar un sensor del catálogo | **Validación PO** | — |
| HU-2.4.3 Proteger sensores asignados contra la eliminación | **Validación PO** | — |
| HU-2.4.4 Asignar y retirar sensores de una estación (V-26) | **Validación PO** | — |
| HU-2.5.1 Generar y mostrar credenciales al crear una estación (`C-12`) | **En desarrollo** | Se generan pero no se instalan en un bróker real (C-02) |
| HU-2.5.2 Regenerar credenciales de una estación (V-28) | **En desarrollo** | Se regeneran pero no se instalan en un bróker real (C-02) |
| HU-2.5.3 Configurar el formato del mensaje MQTT de una estación (V-27) | **Validación PO** | Falta la plantilla de tópico por formato (E-05, `RF-260`) |
| HU-2.5.4 Probar un formato de mensaje antes de guardarlo | **Validación PO** | — |
| HU-2.5.5 Versionar el formato del mensaje | **Validación PO** | — |
| HU-2.6.1 Calcular el estado de los sensores y de las estaciones | **Validación PO** | — |
| HU-2.6.2 Generar alertas por umbral (Warning y Critical) | **Validación PO** | Umbrales de prueba hasta que se definan (D-06) |
| HU-2.6.3 Generar alertas Informative por eventos | **Validación PO** | No incluye las alertas de anomalía (E-02) |
| HU-2.6.4 Listar, filtrar y marcar alertas como vistas (V-16) | **Validación PO** | — |
| HU-2.6.5 Consultar el detalle de una alerta (V-17) | **Validación PO** | — |
| HU-2.7.1 Consultar las estaciones eliminadas (V-18) | **Validación PO** | No hay restaurar estaciones (E-04, `PA-28`) |

### Épica 3

| Historia | Estado propuesto | Qué falta |
|----------|------------------|-----------|
| HU-3.1.1 Ver el mapa con las estaciones | **Validación PO** | Falta revisar en celular (F-02) |
| HU-3.1.2 Color del marcador según los umbrales | **Validación PO** | Valores de los umbrales por definir (D-06) |
| HU-3.1.3 Resumen de la estación al pasar el cursor | **Validación PO** | — |
| HU-3.1.4 Actualización automática del mapa | **Validación PO** | — |
| HU-3.2.1 Listado de estaciones (V-03) | **En desarrollo** | Falta que el administrador vea las estaciones ocultas con sus botones (E-09) |
| HU-3.2.2 Gráfico histórico comparativo del listado | **Validación PO** | Falta probar series largas con TimescaleDB (C-01) |
| HU-3.2.3 Tabla de últimos registros del listado | **Validación PO** | — |
| HU-3.2.4 Detalle de una estación (V-04) | **En desarrollo** | Falta el mapa pequeño del detalle (E-08) |
| HU-3.2.5 Gráfico histórico y comparación de sensores en el detalle | **Validación PO** | — |
| HU-3.2.6 Tabla de últimos registros del detalle | **Validación PO** | — |
| HU-3.2.7 Lenguaje claro, aviso de datos indicativos y diseño adaptable | **En desarrollo** | Falta revisar en celular (F-02) y el correo de contacto (D-11) |
| HU-3.3.1 Generar un archivo CSV o JSON (V-05) | **Validación PO** | La cita es un texto provisional (D-05, `PC-14`); no publicar sin el texto legal |
| HU-3.3.2 Seguimiento, cancelación y descarga del archivo | **Validación PO** | — |
| HU-3.3.3 Archivos temporales y límites de uso | **Validación PO** | Límites propuestos a confirmar (D-04, `PA-46`) |
| HU-3.4.1 Iniciar sesión (V-01) | **Validación PO** | — |
| HU-3.4.2 Cerrar sesión y proteger las vistas de administrador | **Validación PO** | — |
| HU-3.4.3 Solicitar la recuperación de contraseña (V-10, paso 1) | **Validación PO** | Probada con correo real el 2026-11-25; los mensajes llegan a *spam* (B-04). Proveedor de producción por decidir |
| HU-3.4.4 Restablecer la contraseña desde el enlace (V-10, paso 2) | **Validación PO** | — |
| HU-3.4.5 Cambiar la contraseña con la sesión iniciada (V-21) | **Validación PO** | — |
| HU-3.4.6 Almacenar contraseñas de forma segura | **Validación PO** | — |
| HU-3.5.1 Registrar a otro administrador (V-13) | **Validación PO** | Activación por correo (V-36) probada con correo real el 2026-11-25; los mensajes llegan a *spam* (B-04). Vigencia del enlace por validar (D-03) |
| HU-3.5.2 Consultar y editar mi perfil (V-11, V-12) | **Validación PO** | — |
| HU-3.5.3 Eliminar mi cuenta (V-19) | **Validación PO** | No se elimina al último administrador, a confirmar (D-02, `PA-40`) |
| HU-3.6.1 Configurar los umbrales de las variables (V-15) | **Validación PO** | Valores por definir (D-06) |
| HU-3.6.2 Configurar el intervalo de actualización y los parámetros de conexión | **Validación PO** | — |
| HU-3.7.1 Pipeline de integración continua | **En desarrollo** | Pipeline escrito; falta ejecutarlo en Azure y activar la política de rama (A-01, A-02, A-05) |
| HU-3.7.2 Empaquetado reproducible de la plataforma | **En desarrollo** | Los Dockerfile nunca se han construido (C-00, C-03) |
| HU-3.7.3 Entornos `pruebas` y `produccion` | **Nuevo** | Falta crear los *Environments* y el despliegue (A-08, H-01) |
| HU-3.7.4 Publicar la plataforma en el dominio con HTTPS | **Nuevo** | Falta el dominio y el servidor (D-12, H-02) |
| HU-3.7.5 Verificar los límites de Oracle Always Free | **Nuevo** | Falta el servidor (C-06, H-05) |
| HU-3.8.1 Respaldos automáticos de la base de datos | **Nuevo** | Falta (H-03) |
| HU-3.8.2 Prueba de restauración de un respaldo | **Nuevo** | Falta (H-03) |
| HU-3.8.3 Seguridad de la plataforma y del bróker | **Nuevo** | Hay cookie segura y límite de intentos; falta el bróker y el resto (B-10) |
| HU-3.8.4 Monitoreo básico y alertas de operación | **Nuevo** | Falta (H-04) |
| HU-3.9.1 Manual de despliegue | **Nuevo** | Hay una guía de contenedores; falta el manual (H-06) |
| HU-3.9.2 Manual de usuario y manual técnico | **Nuevo** | Falta (H-06) |
| HU-3.9.3 Plan de operación a 24 meses | **Nuevo** | Falta (H-06) |

### Épica 4

| Historia | Estado propuesto | Qué falta |
|----------|------------------|-----------|
| HU-4.1.1 Diseño experimental de la calibración | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.1.2 Métricas y valores de aceptación | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.2.1 Registrar una estación como referencia (V-29) | **Retirada** | V-29, V-32 y la aplicación de modelos se retiraron en la especificación v6: no se crea en Azure Boards |
| HU-4.2.2 Alinear en el tiempo las lecturas de dos estaciones | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.3.1 Configurar una calibración (V-30) | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.3.2 Entrenar modelos de regresión lineal múltiple y ANN | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.3.3 Comparar los resultados de los modelos (`C-11`) | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.3.4 Validar los modelos con datos separados | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.4.1 Listar y consultar modelos (V-32) | **Retirada** | V-29, V-32 y la aplicación de modelos se retiraron en la especificación v6: no se crea en Azure Boards |
| HU-4.4.2 Descargar el modelo elegido | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.4.3 Aplicar un modelo a una estación (propuesto) | **Retirada** | V-29, V-32 y la aplicación de modelos se retiraron en la especificación v6: no se crea en Azure Boards |
| HU-4.5.1 Configurar una estimación de variables (V-31) | **Nuevo** | Épica 4 sin iniciar (E-01) |
| HU-4.5.2 Entrenar y descargar un modelo de estimación | **Nuevo** | Épica 4 sin iniciar (E-01) |
