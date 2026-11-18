# Matriz de riesgos por requisito funcional

**Base:** `plataforma_web_descripcion.md`, **versión 6** (la versión anterior de esta matriz se había leído como v4 y no recogía varios cambios; esta revisión los incorpora).
**Fecha:** 2026-10-27.
**Cobertura:** todos los `RF` vigentes. Los requisitos que comparten el mismo riesgo se agrupan en una sola fila.
**Relación con los documentos existentes:** cuando el riesgo ya está en la contextualización (`RG-01` a `RG-14`) o en el documento fundacional (`RG-15` a `RG-19`) se indica. Los riesgos nuevos usan el prefijo `RQ-xx` y se pueden pasar a `RG-20` en adelante al cargarlos como work item `Riesgo`.

**Escala**

| Nivel | Probabilidad | Impacto |
|-------|--------------|---------|
| Alta (A) | Es muy probable que ocurra durante el desarrollo u operación | Compromete un objetivo específico, la seguridad, los datos o el presupuesto |
| Media (M) | Puede ocurrir | Degrada una funcionalidad o exige retrabajo importante |
| Baja (B) | Poco probable | Molestia o corrección menor |

**Columna *Cambio*:** `—` sin cambios respecto a la versión anterior de la matriz; `Mod` riesgo reescrito o con valoración distinta por la v6; `Nuevo` riesgo agregado; `Retirado` riesgo que ya no aplica (el identificador no se reutiliza).

---

## 0. Resumen de cambios respecto a la matriz anterior

| Tipo | Riesgos |
|------|---------|
| Modificados | `RQ-09`, `RQ-11`, `RQ-12`, `RQ-13`, `RQ-16`, `RQ-21`, `RQ-23`, `RQ-30`, `RQ-34`, `RQ-35`, `RQ-36`, `RQ-40`, `RQ-41`, `RQ-42`, `RQ-46`, `RQ-55`, `RQ-62`, `RQ-64`, `RQ-88`, `RQ-103`, `RQ-104`, `RQ-108`, `RQ-110`, `RQ-113` |
| Retirados | `RQ-59` (resuelto con el estado *NoData*), `RQ-66` (`PA-49` resuelto), `RQ-95` a `RQ-101` (V-29 retirada), `RQ-112`, `RQ-114`, `RQ-115` (V-32 retirada) |
| Nuevos | `RQ-116` a `RQ-146` |

---

## 1. Requisitos globales (`RF-G01` a `RF-G07`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-01 | — | G01–G04 | Proteger funciones de administrador solo ocultando opciones en la barra lateral. Un visitante podría llamar directamente a la API o a la URL. | M | A | Acceso no autorizado a gestión de estaciones, credenciales, administradores y analítica. | Control de acceso por rol en el servidor en cada endpoint (dependencia de FastAPI que exige `admin`); pruebas automáticas que llamen a cada endpoint admin sin sesión y esperen 401/403. | `RNF-03`, `RG-09` |
| RQ-02 | — | G05 | El contador de alertas no vistas se consulta en todas las páginas y puede sobrecargar la base de datos. | M | M | Lentitud general de la interfaz del administrador. | Índice por (administrador, vista); consulta ligera con caché de pocos segundos; actualizar el contador con el mismo intervalo de `RF-141`. | `RNF-04` |
| RQ-03 | — | G06 | El correo de contacto (único canal ciudadano) queda sin atender o recibe spam. | M | M | La ciudadanía no recibe respuesta; se pierde la apropiación social (`OE4`). | Definir responsable y tiempo de respuesta; correo institucional con filtro anti-spam; mostrarlo como texto ofuscado o formulario de contacto. | `PA-43` |
| RQ-04 | — | G07 | Las funciones públicas (mapa, listado, detalle, descargas) se usan de forma abusiva o por *scraping*. | M | A | Sobrecarga del servidor y sobrecosto frente a $2.000.000 COP. | Límite de frecuencia por IP, caché de respuestas públicas, rango máximo de fechas y tamaño máximo de archivo, monitoreo de consumo. | `RG-12`, `RNF-10`, `PA-46` |

## 2. V-01 Inicio de sesión (`RF-02` a `RF-09`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-05 | — | 02 | Ataques de fuerza bruta o *credential stuffing* contra la página pública de inicio de sesión. | M | A | Cuenta de administrador comprometida. | Límite de intentos por IP y por cuenta, bloqueo temporal progresivo, *hash* Argon2, registro de intentos fallidos. | `RNF-07` |
| RQ-06 | — | 03, 04 | Sesión mal gestionada (token robado, sin vencimiento, almacenado en `localStorage`). | M | A | Suplantación de un administrador. | Cookies `HttpOnly`, `Secure`, `SameSite`; vencimiento por inactividad; HTTPS obligatorio. | `RNF-03` |
| RQ-07 | — | 05 | El cierre de sesión solo borra el estado del navegador y el token sigue válido. | B | M | Una sesión robada sigue activa. | Invalidar la sesión en el servidor (lista de sesiones o rotación de tokens). | — |
| RQ-08 | — | 06 | Redirecciones abiertas en los enlaces de recuperación y de regreso. | B | B | Phishing menor. | Validar que las redirecciones sean solo a rutas internas. | — |
| RQ-09 | Mod | 07 | La vista indica que la cuenta está "pendiente de activación", lo que revela qué correos están registrados como administradores (además de las diferencias de tiempo de respuesta). | M | B | Enumeración de cuentas de administrador. | Mismo mensaje y tiempo de respuesta para cualquier fallo; el aviso de activación solo se envía por correo, no en pantalla. | `RF-90` |
| RQ-10 | — | 09 | El botón *Iniciar sesión* visible a todo el público expone la superficie de ataque. | M | B | Más intentos automatizados. | Ver `RQ-05`; CAPTCHA solo tras varios fallos. | — |

## 3. V-02 Mapa principal (`RF-10` a `RF-15`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-11 | Mod | 10 | Las teselas del mapa o el geocodificador tienen límites de uso o cambian sus condiciones (OpenStreetMap, Nominatim). | M | M | Mapa bloqueado o costo inesperado. | Cumplir la política de uso (atribución, caché); proveedor alterno de teselas; `SPK-07`. | `PA-45`, `RG-08` |
| RQ-12 | Mod | 11 | El color del marcador es la única señal del nivel de alerta, y ahora el gris se usa para *NoData* (el *Inactive* del estado también era gris `#6B7280`). | A | M | Daltonismo o confusión entre estaciones sin datos, inactivas y sin umbral; incumple `RNF-02`. | Ícono o texto del nivel además del color; leyenda visible; distinguir *NoData* (gris opaco) de *Inactive* (`PA-56 f`). | `RNF-02`, `PA-56` |
| RQ-13 | Mod | 12 | El cuadro emergente al pasar el cursor no existe en celulares, y ahora además debe calcular las variables que superan umbral por cada estación. | A | M | Información inaccesible en móvil y consulta pesada con muchas estaciones. | En celular mostrar el resumen al tocar; precalcular el nivel de alerta por estación (columna o vista) y cargar resúmenes bajo demanda. | `RNF-01` |
| RQ-14 | — | 13 | Clic en marcador solapado cuando hay estaciones muy cercanas. | M | B | Se abre la estación equivocada. | Agrupar marcadores (*clustering*) y ampliar al hacer clic. | — |
| RQ-15 | — | 14 | La API pública devuelve estaciones *Hidden* o *Deleted* aunque el mapa no las dibuje. | M | A | Filtración de datos de estaciones que el administrador quiso ocultar. | Filtrar por estado en el servidor, no en el frontend; prueba automática de visibilidad. | `PA-36`, `RN-03` |
| RQ-16 | Mod | 15 | Actualización periódica con intervalo muy corto multiplica las consultas con muchos visitantes (cada actualización recalcula niveles de alerta). | M | M | Costo y caída del servicio. | Valor mínimo del intervalo (p. ej. 30 s) con caché compartida en el servidor. | `PA-25` |
| RQ-116 | Nuevo | 11 | El color depende de umbrales y de reglas de cálculo sin definir (última lectura o promedio, color con varias variables, estación sin umbrales). | A | A | Mapa sin color informativo o con colores inconsistentes que luego hay que rehacer. | Resolver `PA-56` y `PA-24`; propuesta por defecto (Resolución 2254 de 2017) avalada por el director; probar con el simulador. | `PA-56`, `PA-24`, `RN-37`, `RG-17` |
| RQ-117 | Nuevo | 11 | La ciudadanía interpreta el color del mapa como índice oficial de calidad del aire, siendo datos indicativos de sensores de bajo costo. | M | A | Mensajes erróneos sobre la calidad del aire; riesgo reputacional para la Universidad. | Aviso visible de datos indicativos junto al mapa; leyenda con lenguaje claro; no usar nombres como "bueno/malo" sin respaldo de Ambiental. | `RG-06`, `R-07`, `RNF-12` |

## 4. V-03 Listado de estaciones (`RF-20` a `RF-29`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-17 | — | 20 | Consultas N+1 (estaciones × sensores × estado) hacen lenta la tarjeta. | M | M | Listado lento al crecer las estaciones. | Una sola consulta con estado precalculado y guardado; caché. | `RNF-04` |
| RQ-18 | — | 21, 23 | Gráfico de 2 años con varias estaciones carga millones de puntos. | A | A | Incumple `RNF-04`; navegador bloqueado y base de datos saturada. | Agregados continuos de TimescaleDB, datos agregados según el rango, submuestreo en el frontend, límite de series simultáneas. | `SPK-03`, `SPK-04` |
| RQ-19 | — | 22 | El filtro de variables depende del sensor y se desincroniza al ampliar el catálogo. | M | B | Variables que no existen para el sensor. | Derivar las opciones del catálogo (V-25), no de listas fijas. | `RF-242` |
| RQ-20 | — | 24, 25 | Tabla de últimos registros mezcla unidades y sensores distintos de forma confusa. | M | B | Mala interpretación de los datos. | Mostrar siempre unidad y sensor; ordenar por fecha. | `RNF-12` |
| RQ-21 | Mod | 26 | Los filtros precargados hacia V-05 se pasan por URL y pueden manipularse para pedir rangos enormes o estaciones no permitidas. | M | M | Descargas abusivas o datos de estaciones ocultas. | Validar filtros, límites y visibilidad en el servidor, sin confiar en la URL. | `PA-46`, `RN-39` |
| RQ-22 | — | 27, 28 | Botones de crear, editar y eliminar visibles pero sin validación de rol en el servidor. | M | A | Eliminación o modificación no autorizada. | Ver `RQ-01`. | `RNF-03` |
| RQ-23 | Mod | 29 | Estaciones *Hidden* aparecen en el listado público por error de filtro; además el administrador ve la tarjeta pero no puede ver sus datos (`RN-39`). | M | A | Se muestra lo que debía estar oculto, o confusión del administrador ante una estación sin datos. | Filtrado por rol en el servidor; prueba de visibilidad; mensaje explícito "datos ocultos mientras la estación está oculta". | `PA-36`, `RN-39` |

## 5. V-04 Detalle de estación (`RF-30` a `RF-37`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-24 | — | 30 | Se muestra "último envío" desactualizado o en zona horaria equivocada. | M | M | Datos engañosos sobre el estado de la estación. | Guardar en UTC, mostrar en `America/Bogota`; hora de llegada al servidor como referencia (`RN-34`). | `R-09`, `RNF-05` |
| RQ-25 | — | 31 | Tarjeta con "último valor" muy antiguo se lee como actual. | A | M | Ciudadanía interpreta un dato viejo como del momento. | Mostrar la fecha y hora de cada valor y marcarlo como desactualizado pasado un tiempo. | `PA-31` |
| RQ-26 | — | 32, 33 | Igual que `RQ-18` para una sola estación. | M | M | Lentitud en rangos largos. | Ver `RQ-18`. | `RNF-04` |
| RQ-27 | — | 34 | Comparar sensores con frecuencias, unidades o desfases distintos produce una comparación engañosa. | M | M | Conclusiones erróneas sobre cuál sensor es mejor. | Alinear en el tiempo (promedio por intervalo común) y normalizar unidades; avisar cuando falten datos. | `PA-04` |
| RQ-28 | — | 35, 36 | Tabla con filtros combinados sin índice adecuado. | B | M | Consultas lentas. | Índices por estación, sensor, variable y fecha. | `RNF-04` |
| RQ-29 | — | 37 | Botones de administrador visibles al visitante. | B | A | Ver `RQ-01`. | Control en servidor y renderizado condicional. | `RNF-03` |

## 6. V-05 Generación de archivos (`RF-40` a `RF-49`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-30 | Mod | 40, 41 | Solicitudes masivas o muy grandes sin sesión agotan CPU, memoria y disco; el *captcha* y los límites por IP reducen pero no eliminan el abuso (valores aún sin definir). | M | A | Caída de la plataforma y sobrecosto. | Definir los límites (`PA-46`); rango máximo de fechas, tamaño máximo, cola con límite de tareas simultáneas, generación por *streaming*. | `RG-12`, `PA-46`, `SPK-05` |
| RQ-31 | — | 41 | Validación solo en el frontend (fechas, filtros, *captcha*). | M | M | Peticiones inválidas llegan al servidor. | Validar con Pydantic y verificar el *captcha* siempre en el servidor. | — |
| RQ-32 | — | 43 | *Cancelar* oculta el botón pero el proceso del servidor sigue consumiendo recursos. | M | M | Recursos desperdiciados. | Tareas cancelables (bandera de cancelación revisada por el worker). | `SPK-05` |
| RQ-33 | — | 44, 45 | Enlace de descarga adivinable o reutilizable por otras personas. | M | M | Descarga de archivos ajenos o saturación. | Identificadores aleatorios largos y vencimiento de 12 horas. | — |
| RQ-34 | Mod | 46, 48 | Sin sesión, solo se identifica a la persona por IP o cookie (`PA-46`): al conservar "solo el último archivo", varias personas con la misma IP se pisan los archivos o pierden el progreso. | A | M | Descargas perdidas o mezcladas entre visitantes. | Identificador aleatorio de solicitud guardado en el navegador (cookie) y consultado por ese ID; la IP solo se usa para los límites. | `PA-46`, `RN-40` |
| RQ-35 | Mod | 48 | Si falla la tarea de limpieza, los archivos de 12 horas se acumulan y llenan el disco. | B | A | Disco lleno, caída de la base de datos o de la ingesta. | Tarea de limpieza periódica con alerta si falla; cuota de espacio; archivos en volumen aparte de la base de datos. | `RG-02` |
| RQ-36 | Mod | 49 | La consulta de exportación no aplica el filtro de `RN-39` y entrega datos de estaciones *Hidden* o *Deleted*. | M | M | Filtración de datos que no debían descargarse. | Filtro único por estado en la consulta de exportación; prueba automática. | `PA-36`, `RN-39` |
| RQ-118 | Nuevo | 41 | Los límites por dirección IP bloquean a usuarios legítimos que comparten IP (red de la Universidad, CGNAT de celulares). | A | M | Estudiantes o investigadores no pueden descargar; mala experiencia pública. | Límites generosos por IP combinados con cookie de cliente; valores calibrados con tráfico real; mensaje claro del límite alcanzado. | `RN-40`, `PA-46` |
| RQ-119 | Nuevo | 41 | El servicio de *captcha* tiene costo, falla, o no es accesible para personas con discapacidad. | M | M | Descargas bloqueadas o incumplimiento de `RNF-02`. | Elegir un servicio gratuito y con opción accesible (por ejemplo, Turnstile o hCaptcha); alternativa si el servicio cae. | `PA-46`, `RNF-02` |
| RQ-120 | Nuevo | 44, 48 | Al generar un archivo nuevo se elimina el anterior mientras la persona aún lo está descargando. | B | B | Descarga interrumpida o corrupta. | Retrasar la eliminación hasta que termine la descarga en curso o marcarlo para borrar después. | `RN-40` |

## 7. V-06 a V-08 Edición, habilitación y eliminación de estaciones (`RF-50` a `RF-73`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-37 | — | 50 | Dos administradores editan la misma estación a la vez y uno pisa los cambios. | B | M | Pérdida de cambios. | Control de versión optimista (campo `updated_at` o versión). | — |
| RQ-38 | — | 51, 65, 73 | Una alerta informativa por cada acción puede inundar V-16 y se pierde la importante. | M | M | Alertas críticas ocultas entre las informativas. | Separar visualmente y filtrar por defecto; retención de alertas. | `PA-47` |
| RQ-39 | — | 52 | Geocodificación falla, devuelve una dirección errónea o coordenadas fuera de Rionegro. | M | M | Estación mal ubicada en el mapa. | Permitir corregir a mano, validar que las coordenadas estén en el área esperada. | `PA-45` |
| RQ-40 | Mod | 60–64 | Falta resolver si una estación *Inactive* se puede ocultar (`PA-37`) y la etiqueta tras *Mostrar*; sin esto la máquina de estados queda incompleta. | M | M | Estaciones que no se pueden habilitar o que quedan invisibles. | Resolver `PA-37`; implementar la máquina de estados en un solo servicio con pruebas de todas las transiciones. | `PA-37` |
| RQ-41 | Mod | 60, 61, 62, 71 | Al deshabilitar, ocultar o eliminar, la plataforma deja de escuchar los mensajes (`RN-38`): si la suscripción o los permisos del bróker no se quitan de forma fiable, sigue entrando ruido; si se quitan, esos datos se pierden para siempre. | M | M | Datos y alertas de una estación fuera de servicio, o pérdida de datos que luego se necesitan. | Gestionar la suscripción desde un solo servicio sincronizado con el estado; quitar el permiso de publicación en el bróker; avisar al administrador que no se guardarán datos mientras esté deshabilitada. | `RN-38`, `RG-09` |
| RQ-42 | Mod | 70, 71 | Eliminación lógica: los datos se conservan pero no se pueden graficar ni descargar (`RN-39`), y nadie los usa. | M | M | Costo de almacenamiento sin valor; inconsistencia con lo que el administrador espera. | Definir política de retención; confirmar `PA-36`; filtro único por estado en las consultas. | `PA-36`, `PA-28` |
| RQ-43 | — | 70 | Eliminar por error una estación, sin forma de restaurar. | M | M | Pérdida de configuración y credenciales; trabajo repetido. | Definir `PA-28`; función de restauración o guardar la configuración. | `PA-28` |
| RQ-44 | — | 72 | El registro del responsable pierde sentido si la cuenta se anonimiza después. | M | M | Se pierde trazabilidad de quién eliminó. | Guardar el ID del administrador (se conserva) aunque el nombre se anonimice. | `PA-40` |
| RQ-121 | Nuevo | 61, 63, 71 | Los datos históricos de estaciones *Hidden* o *Deleted* se vuelven inaccesibles para todos los roles (`RN-39`), incluso para el administrador y para calibrar. | M | A | Los investigadores pierden acceso temporal a datos necesarios para la tesis y la calibración. | Confirmar `PA-36`; permitir al administrador exportar o usar esos datos con un modo auditado; documentar en la interfaz. | `PA-36`, `RN-39` |
| RQ-122 | Nuevo | 62 | Al habilitar, la estación queda en *NoData* y puede disparar de inmediato la alerta de tiempo sin conexión si el equipo sigue apagado. | M | B | Alertas de ruido y confusión. | Tiempo de gracia tras habilitar; no alertar mientras no haya primer mensaje (ver `RQ-126`). | `RN-34`, `RN-15` |

## 8. V-10 a V-12, V-19, V-21 Contraseñas y cuenta (`RF-90` a `RF-202`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-45 | — | 90 | Los tiempos de respuesta revelan si el correo existe. | M | B | Enumeración de correos. | Respuesta uniforme y envío asíncrono. | `PA-29` |
| RQ-46 | Mod | 91, 94 | El servicio de correo falla, cae en spam o supera la capa gratuita; ahora además sostiene la activación de nuevos administradores. | M | A | Un administrador no puede recuperar su acceso ni activar su cuenta. | Correo institucional por SMTP o proveedor con capa gratuita; SPF/DKIM; procedimiento manual de respaldo por otro administrador. | `ADR-017` |
| RQ-47 | — | 92, 200 | Política de contraseña solo en el cliente o mensajes que filtran la contraseña anterior. | B | M | Contraseñas débiles. | Validar en el servidor; comparar con el *hash* anterior. | `RN-14` |
| RQ-48 | — | 93 | Tras restablecer, las sesiones activas siguen vigentes. | M | M | Un atacante con sesión robada sigue dentro. | Cerrar todas las sesiones al cambiar o restablecer la contraseña. | — |
| RQ-49 | — | 95 | Enlace reutilizable o sin vencimiento real. | B | A | Secuestro de cuenta. | Token de un solo uso, guardado como *hash*, con vencimiento. | `RNF-07` |
| RQ-50 | — | 100, 101, 110 | Cambios de perfil sin trazabilidad. | B | B | Poco impacto. | Registrar fecha de modificación. | — |
| RQ-51 | — | 180, 340 | El último administrador elimina su cuenta, o es eliminado por otro, y nadie puede administrar. | M | A | Plataforma sin administración. | Impedir la eliminación del último administrador activo. | `PA-40`, `RG-04` |
| RQ-52 | — | 181 | Anonimización incompleta (el correo o el nombre queda en alertas o registros). | M | M | Incumplimiento de la Ley 1581 de 2012. | Revisar todas las tablas con datos personales; prueba automática de anonimización. | `RNF-08`, `R-08` |
| RQ-53 | — | 183 | Correo anonimizado colisiona o impide volver a registrar el mismo correo. | B | B | Confusión menor. | Correo ficticio con UUID, como está propuesto. | — |
| RQ-54 | — | 202 | El enlace *Olvidé mi contraseña* abre V-10 con sesión activa y mezcla flujos. | B | B | Confusión del usuario. | Cerrar la sesión o aclarar el flujo. | — |
| RQ-123 | Nuevo | 91 | Una cuenta en estado *New* solicita recuperación de contraseña: el flujo podría activarla sin pasar por V-36. | M | M | Se salta la regla de que una cuenta *New* no inicia sesión. | `RF-91` solo para cuentas *Active*; para *New* reenviar el enlace de activación. | `RN-12`, `RF-91` |

## 9. V-13 y V-33 a V-36 Administradores (`RF-120` a `RF-125`, `RF-320` a `RF-353`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-55 | Mod | 120, 121 | Ya no se comunica una contraseña, pero el enlace de activación llega por correo: correo mal escrito, buzón comprometido o enlace reenviado dan acceso de administrador a un tercero. | M | A | Un tercero se vuelve administrador. | Vigencia corta (24 h), un solo uso, alerta informativa al activar, verificar con la persona antes de registrar, lista de administradores revisada periódicamente. | `PA-48`, `RNF-07` |
| RQ-56 | — | 122 | Un administrador comprometido crea más administradores. | B | A | Escalada de acceso persistente. | Alerta informativa por cada registro; revisión periódica de la lista de administradores. | `PA-48 (b)` |
| RQ-57 | — | 125, 331 | Correos duplicados por mayúsculas o espacios. | M | B | Cuentas duplicadas. | Normalizar el correo (minúsculas, sin espacios) y restricción única. | — |
| RQ-124 | Nuevo | 121, 322 | El envío del correo de activación falla o cae en spam y la cuenta se queda en *New* sin que el administrador lo sepa. | M | M | Nuevos administradores sin acceso; reenvíos manuales. | Mostrar el estado del envío en V-33; reenvío; proceso alterno documentado. | `RQ-46` |
| RQ-125 | Nuevo | 120 | El primer administrador (creación en el despliegue) queda sin proceso definido o con contraseña débil/por defecto. | M | A | Plataforma sin administrador o con acceso inicial inseguro. | Comando de despliegue que pida la contraseña, sin valores por defecto; documentarlo en el manual de despliegue. | `PA-48 (c)` |
| RQ-126 | Nuevo | 133 | Una estación creada nunca envía su primer mensaje (credenciales, formato o red mal configurados) y no hay alerta. | A | M | Estación "instalada" sin datos durante días. | Alerta informativa si no llega el primer mensaje en X horas desde la creación; botón de prueba de conexión. | `RN-15`, `RN-34` |
| RQ-137 | Nuevo | 322 | El botón *Reenviar enlace de activación* se usa para enviar correo repetido a un tercero (spam). | B | M | Mala reputación del dominio de correo. | Límite de reenvíos por cuenta y por hora; espera entre reenvíos. | `RNF-07` |
| RQ-138 | Nuevo | 330, 332 | Un administrador (o una cuenta comprometida) cambia el correo de otro y luego usa V-10 para tomar su cuenta. | B | A | Toma de cuenta entre administradores. | Alertar al correo anterior, pedir contraseña del que edita, registrar el cambio, o impedir editar el correo de cuentas *Active*. | `PA-48` |
| RQ-139 | Nuevo | 340, 342 | Un administrador elimina a todos los demás sin restricciones (error o abuso). | B | A | Pérdida de acceso de los demás y de la trazabilidad. | Confirmación por contraseña (ya existe), alerta informativa, restricción de que quede al menos otro administrador. | `PA-48`, `PA-40` |
| RQ-140 | Nuevo | 341 | La invalidación de sesiones y enlaces al eliminar una cuenta no se aplica de inmediato. | M | M | La persona eliminada conserva acceso hasta que expira su sesión. | Sesiones en servidor (o lista de revocación); invalidar tokens pendientes en la misma transacción. | `RQ-07` |
| RQ-141 | Nuevo | 350, 353 | El enlace de activación es adivinable o sin límite de intentos. | B | A | Activación de cuentas por terceros. | Token aleatorio largo, guardado como *hash*, un solo uso, límite de intentos. | `RNF-07` |
| RQ-142 | Nuevo | 351, 352 | V-36 es una página sin sesión que muestra nombre y correo de la cuenta y puede ser accedida con un enlace reenviado. | B | M | Exposición de datos y activación por quien no corresponde. | Mostrar solo el nombre; vencimiento corto; no precompletar el correo completo. | `RNF-08` |
| RQ-143 | Nuevo | 320, 323 | La lista y búsqueda de administradores se expone a un usuario sin permisos, o se llena de cuentas *New* vencidas. | B | M | Exposición de datos personales o desorden. | Control de rol en servidor; limpieza o marca de cuentas *New* vencidas; paginación. | `RQ-01` |

## 10. V-14 Crear estación (`RF-130` a `RF-136`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-58 | — | 130 | Se crean estaciones sin sensores o con sensores que no corresponden al hardware real. | M | M | Mensajes rechazados o datos faltantes. | Validar que haya al menos un sensor; probar con el simulador antes de instalar. | `RN-01` |
| RQ-59 | Retirado | 133 | *(Resuelto con el estado `NoData`; el riesgo residual pasó a `RQ-126`.)* | — | — | — | — | `PA-30` |
| RQ-60 | — | 134 | La creación en la base de datos y en el bróker (credenciales y ACL) no queda sincronizada. | M | A | Estación creada que no puede publicar, o credencial huérfana en el bróker. | Operación idempotente con reintentos; si falla el bróker, marcar la estación como pendiente y mostrar el error. | `SPK-02`, `RG-09` |
| RQ-61 | — | 134 | Las credenciales mostradas una sola vez se pierden, o quedan visibles en registros o en el historial del navegador. | M | A | Estación sin conexión o credencial expuesta. | No registrar credenciales en logs; botón *Copiar*; aviso claro; permitir regenerar. | `RN-28` |
| RQ-62 | Mod | 135 | LoRa quedó para fases futuras; el riesgo es de alcance: construir ahora campos de red y estación de enlace que no se usan. | B | M | Complejidad innecesaria; datos asociados a la estación equivocada cuando se active. | Dejar el campo oculto o desactivado en la primera fase; definir `PA-51` antes de activarlo. | `PA-51`, `RG-14` |
| RQ-63 | — | 131, 132 | Ver `RQ-38` y `RQ-39`. | — | — | — | — | — |
| RQ-132 | Nuevo | 136, 265 | Se crea o deja una estación sin formato válido, o se cambia el formato de una estación en uso, y sus mensajes se rechazan. | M | M | Pérdida de datos de esa estación. | Formato obligatorio, plantilla por defecto, prueba previa (`RF-262`), alerta de mensaje inválido. | `RN-29` |

## 11. V-15 Configuración (`RF-140` a `RF-144`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-64 | Mod | 140, 144 | Umbrales mal definidos o no entregados por Ambiental; no se sabe si son globales o por estación. Ahora también determinan el color del mapa público. | A | A | Alertas falsas o nulas, mapa sin sentido y rediseño del modelo de datos. | Propuesta por defecto basada en la Resolución 2254 de 2017 avalada por el director; modelar umbral por variable con posibilidad de sobrescribir por estación. | `PA-24`, `RG-17`, `RN-37` |
| RQ-65 | — | 141 | Intervalo de actualización muy bajo sobrecarga el servidor; muy alto muestra datos viejos. | M | M | Costo o desinformación. | Mínimo y máximo permitidos; el intervalo no debe ser menor a la frecuencia real de envío. | `PA-25` |
| RQ-66 | Retirado | 142, 143 | *(Resuelto en `PA-49`: se retiró `RF-143` y el timeout se reemplazó por el tiempo máximo sin mensajes.)* | — | — | — | — | `PA-49` |
| RQ-67 | — | 140–143 | Un cambio de configuración erróneo afecta a todo el sistema sin forma de volver atrás. | B | M | Alertas o estados incorrectos. | Guardar versiones de la configuración y valores por defecto restaurables. | — |
| RQ-127 | Nuevo | 142 | El tiempo máximo sin mensajes (10 minutos) se fija sin conocer la frecuencia de envío de las estaciones; si envían cada pocos minutos, hay pasos falsos a *NoData* y el límite de 60 s de `RN-34` llena los gráficos de huecos. | M | M | Estados y alertas intermitentes; gráficos con huecos. | Definir la frecuencia con Electrónica (`PC-03`); fijar el tiempo máximo como múltiplo del intervalo de envío; permitir valor por estación. | `PC-03`, `RN-34`, `PA-25` |
| RQ-128 | Nuevo | 152 | La alerta *Desconexión con el bróker* se basa en detectar "desincronización" sin criterio técnico claro. | M | M | Falsos positivos, o fallas del bróker sin avisar. | Definir señales concretas (latido, mensaje *Last Will*, conexión caída del suscriptor); probar con el bróker. | `PA-49` |

## 12. V-16 y V-17 Alertas (`RF-150` a `RF-164`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-68 | — | 150, 151 | Una alerta por cada lectura sobre el umbral genera miles de alertas. | A | A | Tabla saturada, alertas ilegibles. | Una alerta por episodio (se abre al cruzar el umbral y se cierra al normalizarse). | `PA-34` |
| RQ-69 | — | 150, 151 | Alertas basadas en datos de sensores de bajo costo sin calibrar producen falsos positivos. | A | M | Pérdida de confianza en las alertas. | Aviso de datos indicativos; las alertas usan datos crudos (`RN-35`) y se documenta. | `RG-06`, `RN-35` |
| RQ-70 | — | 152 | Criterios de anomalía sin definir (cambios abruptos, valores en 0 o negativos). | A | A | Falsos positivos o anomalías no detectadas. | Definir en números (`PA-33`), basarse en rangos físicos del catálogo y probar con el simulador. | `PA-33`, `PA-32` |
| RQ-71 | — | 152 | El valor centinela `-1` choca con temperaturas reales. | M | M | Sensor marcado *Offline* sin estarlo. | Código de estado o `null` explícito en el contrato MQTT. | `PA-32` |
| RQ-72 | — | 153, 154 | Sin retención ni paginación, la lista crece indefinidamente. | M | M | Lentitud y costo de almacenamiento. | Paginación, índices por fecha y estado, política de retención. | `PA-47` |
| RQ-73 | — | 155, 157 | La marca de vista por administrador crea una fila por alerta y administrador. | B | B | Crecimiento de tabla. | Almacenar solo las alertas vistas (relación mínima). | `RN-09` |
| RQ-74 | — | 156 | Abrir el detalle marca como vista sin que el administrador lo quiera. | B | B | Alerta pasa inadvertida. | Permitir marcar de nuevo como no vista (`RF-155`). | — |
| RQ-75 | — | 158 | Sin correo ni notificación *push*, las alertas críticas pasan desapercibidas hasta que alguien abre la plataforma. | A | A | Fallo no atendido por horas o días. | Revisión periódica asignada; opcionalmente correo solo para alertas críticas (cambio de alcance a aprobar); monitoreo básico externo. | `RN-22`, `RG-04` |
| RQ-76 | — | 162, 163, 164 | La evidencia cambia con el tiempo si se consulta al abrir el detalle. | M | M | La alerta no coincide con su evidencia. | Guardar una foto fija de los registros al generarla. | `PA-47` |
| RQ-77 | — | 160 | Alerta de una estación eliminada o de un usuario anonimizado queda sin enlace válido. | M | B | Enlaces rotos. | Enlazar a V-18 para estaciones eliminadas (ya propuesto). | `PA-40` |

## 13. V-18 Estaciones eliminadas (`RF-170`, `RF-171`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-78 | — | 170 | Mostrar el motivo y el administrador a quien no corresponde. | B | M | Exposición de información administrativa. | Vista protegida por rol de administrador en el servidor. | `RNF-03` |
| RQ-79 | — | 171 | Acceso a V-18 no definido en la barra lateral. | M | B | Funcionalidad inalcanzable. | Botón en V-03 (propuesto). | `PA-44` |

## 14. V-25 a V-28 Catálogo, sensores, formatos MQTT y credenciales (`RF-240` a `RF-273`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-80 | — | 240 | Un sensor registrado con unidades o rangos físicos erróneos invalida validaciones y alertas. | M | A | Datos válidos rechazados o inválidos aceptados. | Precargar y validar con las hojas técnicas; confirmación de Ambiental. | `PA-04` |
| RQ-81 | — | 241 | Editar la unidad o el rango de una variable cambia el significado de datos históricos. | M | A | Series históricas inconsistentes. | Versionar el catálogo o impedir cambiar la unidad si ya hay datos. | `RN-32` |
| RQ-82 | — | 242 | Una variable nueva exige cambios en filtros, umbrales y analítica que no se propagan. | M | M | Variables que no aparecen o rompen vistas. | Diseñar todo desde el catálogo; modelo de lecturas en formato largo. | `ADR-006`, `S-04` |
| RQ-83 | — | 243 | Eliminar un sensor del catálogo con datos históricos. | B | A | Pérdida de integridad. | Impedir la eliminación si está asignado o tiene datos; solo desactivar. | — |
| RQ-84 | — | 244 | Datos precargados con errores en nombres de variables entre sensores. | B | M | Comparaciones incorrectas. | Prueba automática que compare la matriz de la sección 2.3. | `PA-04` |
| RQ-85 | — | 250, 251 | Retirar un sensor cambia qué mensajes se aceptan y genera rechazos masivos o pérdida de datos. | M | M | Datos descartados sin aviso. | Confirmación con aviso del efecto; alerta de mensaje inválido. | `RF-253` |
| RQ-86 | — | 252, 273 | Ver `RQ-38`. | — | — | — | — | — |
| RQ-87 | — | 253 | Firmware y plataforma desalineados: llegan variables que la estación no tiene asignadas. | A | M | Rechazo de lecturas válidas. | Contrato versionado y validado con esquema JSON; simulador que replique el firmware. | `RG-13`, `RG-18` |
| RQ-88 | Mod | 260, 261, 265, 266 | Un formato mal configurado deja de recibir datos de las estaciones que lo usan (varias pueden compartirlo, p. ej. las 5 de la primera fase). | M | A | Pérdida de datos de un grupo de estaciones. | Prueba previa obligatoria (`RF-262`), versionado y restauración de la versión anterior; mostrar cuántas estaciones afecta un cambio. | `RG-13`, `V-27` |
| RQ-89 | — | 262 | La prueba con un mensaje de ejemplo no cubre casos reales (campos opcionales, nulos). | M | M | Falsa seguridad. | Varios mensajes de prueba, incluidos casos límite del contrato. | — |
| RQ-90 | — | 263 | Mensajes rechazados descartados sin guardar impiden diagnosticar problemas. | M | M | Imposible saber por qué falla una estación. | Guardar los rechazados con límite de tamaño y retención corta. | `PA-50` |
| RQ-91 | — | 264 | Guardar muchas versiones sin criterio de aplicación por fecha. | B | B | Confusión. | Registrar vigencia de cada versión. | — |
| RQ-92 | — | 270, 271 | Al regenerar credenciales la estación pierde conexión hasta que se reconfigura físicamente. | A | M | Datos perdidos (no hay reenvío, `RN-34`). | Aviso previo; permitir un periodo corto con ambas credenciales. | `RN-34` |
| RQ-93 | — | 272 | Credenciales guardadas en texto plano en la base de datos o en el bróker. | B | A | Compromiso de las estaciones. | Guardar solo *hash* y no registrar credenciales; secretos fuera del repositorio. | `RNF-07` |
| RQ-94 | — | 270 | Falla del bróker al regenerar deja credenciales viejas activas. | M | A | Credencial robada sigue siendo válida. | Operación atómica con verificación y reintento; alerta si no se pudo invalidar. | `RG-09` |
| RQ-129 | Nuevo | 260 | La plantilla de tópico por formato (`{id_estacion}`) permite que una estación publique en el tópico de otra si el bróker no aplica ACL por estación, o cambiar la plantilla desincroniza las suscripciones. | M | A | Datos falsos o mezclados entre estaciones. | ACL por estación en el bróker (`RNF-09`); que el tópico no sea la única fuente de identidad (validar contra el usuario del bróker); recargar suscripciones al guardar. | `RNF-09`, `RG-09` |
| RQ-130 | Nuevo | 261 | Las rutas del JSON definidas por el administrador (por ejemplo `sensores.honeywell.pm25`) se evalúan con una librería sin límites. | B | M | Consumo excesivo o rutas malformadas que rompen la ingesta. | Usar una sintaxis simple de rutas, validar longitud y profundidad, tiempo máximo por mensaje. | `PA-50` |
| RQ-131 | Nuevo | 266 | Interpretar cada mensaje con el formato de su estación añade una consulta por mensaje. | M | M | Latencia o carga en la ingesta. | Cargar los formatos en memoria con caché y refrescar al guardar. | `RNF-04` |

## 15. V-29 Fuentes de referencia (retirada)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-95 a RQ-101 | Retirado | 280–284 | *(V-29 y `RF-280` a `RF-284` retiradas: no hay fuentes externas ni estaciones marcadas como referencia, `PA-55`. Desaparecen los riesgos de SSRF, licencias, claves de API y cambios de formato externos.)* | — | — | — | — | `PA-55`, `RN-36` |

## 16. V-30 y V-31 Analítica de datos (`RF-290` a `RF-304`)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-102 | — | 290 | Los requisitos de analítica siguen incompletos (modelos mínimos, valor p, estimación de variables, conjunto de prueba). | A | A | Retrabajo o incumplimiento del `OE6`. | Cerrar `PA-52`; construir primero la base común y acordar el mínimo con el director. | `PA-52`, `RG-10` |
| RQ-103 | Mod | 291 | Los promedios por minuto exigen datos de todas las estaciones en el mismo minuto, pero la frecuencia de envío es de minutos y la marca de tiempo la pone cada estación (con posible desfase de reloj). | A | A | Muy pocos pares válidos o pares desfasados; modelos entrenados con datos erróneos. | Sincronizar relojes (NTP) en el firmware; medir el desfase; avisar cuántos minutos válidos quedan; probar con el simulador. | `RN-33`, `RN-36`, `PC-03` |
| RQ-104 | Mod | 292, 293, 296 | El R² se reporta sobre los datos calibrados sin conjunto de prueba definido (`PA-52 d`); con pocos datos hay sobreajuste y métricas engañosas. | A | A | Se elige un modelo que no generaliza. | División temporal 70/30, mínimo de datos validado antes de entrenar, mostrar R² de prueba separado del de entrenamiento. | `PA-52`, `PC-19` |
| RQ-105 | — | 292 | La ANN consume demasiada memoria o tiempo y afecta al resto del sistema. | M | A | Caída de la API o de la ingesta. | Entrenar en un worker aparte con límite de memoria y tiempo; arquitectura pequeña por defecto. | `RNF-11`, `S-12` |
| RQ-106 | — | 293 | Métricas de costo computacional medidas en una máquina distinta de la de uso. | M | M | Comparación no representativa. | Medir en el mismo entorno y documentar las condiciones. | `SPK-06` |
| RQ-107 | — | 293 | Gráficos con muchos puntos ralentizan la vista. | M | B | Lentitud. | Submuestreo y agregación. | — |
| RQ-108 | Mod | 297 | No se guardan resultados ni historial de calibraciones (`RN-35`): no hay forma de reproducir o citar un resultado en la tesis. | M | A | No se puede justificar un modelo elegido en la sustentación. | Exportar con el modelo un archivo de metadatos (variables, periodo, estaciones, semilla, métricas); registrar las ejecuciones relevantes en los notebooks. | `PA-54`, `RN-35` |
| RQ-109 | — | 300, 301 | Correlación alta entre variables se interpreta como causalidad. | M | M | Estimaciones inválidas presentadas como válidas. | Aviso en la interfaz y límites claros del uso del modelo. | `R-07` |
| RQ-110 | Mod | 290, 302 | La lista de modelos (regresión lineal, ANN, Random Forest, SVM, AdaBoost, polinomial, ElasticNet) amplía mucho el alcance y el costo de pruebas. | M | M | Retrasos y mantenimiento de muchos modelos. | Definir el mínimo de la primera versión (`PA-52 a`); agregar el resto por plantilla común. | `PA-52`, `RG-07` |
| RQ-111 | — | 303 | Cualquier persona con acceso podría lanzar entrenamientos costosos. | B | A | Consumo de cómputo. | Restringir a administradores y limitar entrenamientos simultáneos. | `RN-06`, `RNF-11` |
| RQ-113 | Mod | 295, 304 | Solo se define `.keras` para redes neuronales; los demás modelos no tienen formato de exportación (`PA-54`) y no se sabe si sirven para el microcontrolador. | A | A | El modelo elegido no se puede usar para calibrar las estaciones; incumple el criterio de éxito del `OE6`. | Definir `PA-54`; exportar RLM como coeficientes en JSON, ANN en `.keras` u ONNX y los demás con `joblib`; probar la importación. | `PA-54`, `SPK-06` |
| RQ-133 | Nuevo | 290 | Se calibra con estaciones en lugares distintos o con una referencia de bajo costo (intercalibración) sin validación de calidad. | A | A | Las diferencias reflejan la ubicación, no el error del sensor; conclusiones erróneas. | Mostrar advertencia en V-30 (ya propuesta), documentar el criterio de elección de la referencia, preferir estaciones co-ubicadas. | `RN-36`, `R-07`, `PC-19` |
| RQ-134 | Nuevo | 290, 296 | Estaciones *Hidden* o deshabilitadas quedan fuera de los datos usables por la calibración (`RN-39`, `RN-38`) y la co-ubicación puede quedar sin datos. | M | M | No hay datos para calibrar justo cuando se retira una estación. | Confirmar con `PA-36` si V-30 puede usar esos datos; planear la co-ubicación antes de deshabilitar. | `PA-36`, `RN-39` |
| RQ-135 | Nuevo | 297 | Un entrenamiento largo se pierde al salir de la vista, y los resultados desaparecen sin aviso. | M | M | Trabajo repetido por el administrador. | Aviso persistente al salir; mantener el resultado en el navegador hasta cerrar la pestaña; avisar la duración estimada. | `RN-35` |

## 17. V-32 Modelos (retirada)

| ID | Cambio | RF | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|----|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-112, RQ-114, RQ-115 | Retirado | 310–314 | *(V-32 y `RF-310` a `RF-314` retiradas: los modelos no se guardan ni se aplican a los datos, `RN-35`. Desaparecen los riesgos de crecimiento de la lista, eliminación de modelos en uso y mezcla de datos calibrados con originales en la vista pública.)* | — | — | — | — | `RN-35` |

## 18. Reglas de negocio transversales (afectan varios `RF`)

| ID | Cambio | RF / RN | Riesgo | Prob. | Impacto | Consecuencia | Solución posible | Relacionado |
|----|:------:|---------|--------|:-----:|:-------:|--------------|------------------|-------------|
| RQ-144 | Nuevo | `RF-152`, `RF-263`, `RN-33` | El reloj de las estaciones se desfasa (sin RTC o sin NTP): muchas lecturas se guardan con la hora del servidor y la alerta por episodio oculta un problema que dura días. | M | M | Series temporales con tiempos aproximados, calibración con pares incorrectos. | Exigir NTP o RTC en el firmware (acordar con Electrónica); distinguir lecturas corregidas en tablas y exportaciones; alerta persistente visible. | `RN-33`, `PC-02` |
| RQ-145 | Nuevo | `RF-142`, `RN-34` | La pérdida aceptada de datos durante desconexiones (sin reenvío) deja huecos en las series de investigación. | A | M | Menos datos para calibrar y comparar; confianza reducida. | Medir la tasa de pérdida; evaluar buffer local con reenvío en el firmware como mejora futura; documentarlo en la tesis. | `RN-34`, `RG-14` |
| RQ-146 | Nuevo | `RF-11`, `RF-12`, `RN-37` | Mostrar el nivel de alerta en el mapa exige evaluar en cada actualización lecturas y umbrales de todas las estaciones. | M | M | Carga alta en la base de datos con muchos visitantes. | Calcular y guardar el nivel de alerta de cada estación al llegar cada lectura; el mapa solo lee ese valor. | `RNF-04`, `RQ-16` |

---

## Resumen: riesgos de mayor prioridad (probabilidad alta e impacto alto)

| Prioridad | ID | Riesgo | Acción inmediata |
|:---------:|----|--------|------------------|
| 1 | RQ-18 | Gráficos de 2 años sin agregación | `SPK-03` y `SPK-04`; agregados continuos |
| 2 | RQ-64, RQ-116 | Umbrales y reglas del color del mapa sin definir | Propuesta por defecto avalada por el director; resolver `PA-24` y `PA-56` |
| 3 | RQ-68, RQ-70 | Inundación de alertas y anomalías sin criterio | Resolver `PA-33` y `PA-34` |
| 4 | RQ-103, RQ-104, RQ-133 | Calibración: emparejamiento por minuto, R² sin conjunto de prueba y referencia de baja calidad | Cerrar `PA-52`; definir con Electrónica la frecuencia y la sincronización de relojes |
| 5 | RQ-113 | Formato de exportación solo para redes neuronales | Cerrar `PA-54`; probar la importación en el microcontrolador |
| 6 | RQ-75 | Alertas críticas sin notificación externa | Decidir con el director si el correo para alertas críticas pasa al alcance |
| 7 | RQ-55, RQ-125 | Activación de administradores por correo y primer administrador | Vigencia corta, alerta al activar y proceso de despliegue documentado |
| 8 | RQ-30, RQ-118 | Descargas públicas: abuso y límites por IP que bloquean a usuarios legítimos | Definir valores (`PA-46`); combinar IP con cookie |
| 9 | RQ-01 | Permisos solo en la interfaz | Pruebas automáticas de autorización por endpoint |

## Observaciones para la especificación

1. Los riesgos `RQ-127`, `RQ-103` y `RQ-145` dependen de un dato que todavía no existe: la frecuencia de envío de las estaciones (`PC-03`). Conviene resolverlo con Electrónica antes de fijar el tiempo máximo sin mensajes y la regla de promedios por minuto.
2. Los riesgos más repetidos siguen siendo la seguridad en el servidor (`RQ-01`, `RQ-22`, `RQ-29`, `RQ-78`, `RQ-143`) y la visibilidad de estaciones ocultas o eliminadas (`RQ-15`, `RQ-23`, `RQ-36`, `RQ-42`, `RQ-121`). Se resuelven con un único filtro por estado y rol en la capa de servicio y una batería de pruebas de autorización y visibilidad.
3. `RN-39` (datos de estaciones *Hidden* o *Deleted* inaccesibles para todos los roles) tiene un efecto importante en la investigación (`RQ-121`, `RQ-134`) y sigue parcialmente abierto en `PA-36`; vale la pena confirmarlo con el director.
4. No hay riesgos para `RF-111` y `RF-112` porque se trasladaron a `RF-200` y `RF-202`, ni para `RF-143`, que se retiró.
