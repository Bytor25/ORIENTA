# Lista de pendientes

**Última revisión:** 2026-11-19. Reúne lo que se dejó pendiente, sin probar o por decidir durante el desarrollo. **Cómo usarla:** al resolver algo, páselo a la sección *Resueltos* con la fecha; si aparece algo nuevo, agréguelo con el siguiente identificador de su sección. Prioridad: **Alta** (bloquea o es un riesgo), **Media**, **Baja**.

Siglas de la columna *Depende de*: **JG** = Juan (desarrollo), **Dir** = director / PO, **Elec** = equipo de Electrónica, **Mock** = compañero de los mockups, **Org** = dueño de la organización de Azure DevOps.

---

## A. Azure DevOps y el pipeline (para dejar la integración continua funcionando)

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| A-01 | **Conseguir los agentes gratuitos de Microsoft:** la organización ya tiene vinculada la suscripción `209bdf97-…`, pero Azure DevOps avisa que **ya no es válida** (reactivarla en el portal de Azure o elegir otra con *Change billing*, en el mismo directorio de Entra) (*Organization settings → Billing*). Sin eso el pipeline falla con *No hosted parallelism*. Dejar en 0 los trabajos de pago y crear una alerta de presupuesto en Azure | Alta | Org |
| A-02 | Ejecutar `ci.yml` en GitHub (rama `develop`) y **corregir lo que falle** en el agente Linux; es la primera ejecución real | Alta | JG |
| A-04 | Quitar `continue-on-error` de *Contenedores* en `ci.yml` cuando pase una vez, para que sea obligatorio | Media | A-02 |
| A-05 | Quitar la política **Build validation** de Azure Repos (el pipeline `plataforma-ci` ya no existe) y activar la protección de ramas de GitHub con los trabajos de `ci.yml` como requisito. **Esto último no antes** de una CI en verde | Alta | Org, A-02 |
| A-06 | Poner `develop` como rama predeterminada para ejecuciones manuales del pipeline | Baja | Org |
| A-07 | Abrir y completar el **PR pequeño** de `feature/juanda` a `develop` (unión con `main` y retiro del puntero `documentos`) | Alta | JG |
| A-08 | Crear los *Environments* `pruebas` y `produccion` con aprobación manual en producción (HU-3.7.3) | Media | Org |
| A-09 | Cargar en `plataforma-comun` los secretos reales cuando haya despliegue (hoy solo tiene `ENTORNO_CI`, sin uso) | Media | JG, Org |
| A-10 | Actualizar el estado de las historias en Azure Boards (propuesta con el estado de cada historia en [`estado_historias.md`](estado_historias.md)) | Media | JG |

## B. Seguridad

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| B-01 | **Cambiar la clave del WiFi (`WIFI_PASS`) y regenerar la clave de ThingSpeak** (`THINGSPEAK_API_KEY`). Están en el historial del repositorio viejo de GitHub y en tu copia local | **Alta** | Tú |
| B-02 | Reescribir `diagnosticos.ino` leyendo las claves de un `secrets.h` ignorado por Git; el firmware con claves en texto plano no debe volver a un repositorio | Alta | JG, Elec |
| B-03 | Detrás de un proxy, configurar `FORWARDED_ALLOW_IPS`: los límites de inicio de sesión y de descargas usan la IP | Alta | JG (al desplegar) |
| B-04 | **Correo de producción** (`PC-07`): con la cuenta de Gmail del proyecto, activación y recuperación funcionan (probado el 2026-11-25), pero **los mensajes llegan a *spam***. Falta elegir el proveedor de producción y autenticar el dominio (SPF, DKIM, DMARC) | Media | Usuario, D-12 |
| B-07 | Captcha: probar Turnstile con el servicio real, y decidir si se agrega al inicio de sesión (`RQ-10`) | Media | Dir |
| B-08 | `npm audit` reporta 6 vulnerabilidades del prototipo, sin revisar; `pip-audit` es informativo | Media | JG |
| B-09 | Aviso por correo al administrador cuando cambian su contraseña o hay intentos fallidos sobre su cuenta | Baja | JG |
| B-10 | Revisar el bróker real: TLS, un usuario por estación y ACL por tópico (HU-3.8.3) | Alta | SPK-02 |
| B-11 | **Contraseña de administrador de demostración fija en `scripts/setup.mjs` (línea 50)**, subida a `develop` por el compañero. El detector de secretos y la prueba `test_the_repository_is_clean_right_now` fallan por eso, y el pipeline de Azure fallará en el paso *Calidad* cuando haya agentes. Opciones: generar una contraseña aleatoria en cada demo (recomendada) o aceptarla con `// secret-scan: allow`. Decidido el 2026-11-20: lo resuelve el compañero | Alta | Compañero |
| B-12 | `npm run setup` no instala `scikit-learn` (el módulo de calibración lo necesita): hay que correr también `pip install -r backend/requirements.txt`, o añadirlo al script | Media | Compañero |

## C. Validar con infraestructura real (hoy todo se probó con SQLite y un bróker de desarrollo)

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| C-00 | **Instalar Docker Desktop** en tu máquina (Windows 11 Pro: pedirá activar WSL 2 con `wsl --install` y reiniciar). Desbloquea C-01, C-02, C-03 y los respaldos (H-03). La guía de prueba está en `docs/arquitectura/contenedores.md`, sección 4 | **Alta** | Tú |
| C-01 | **`SPK-03`: PostgreSQL con TimescaleDB.** Probar la migración `0001` (hipertablas y agregados continuos), la rama `postgresql` de la agregación por intervalo y el rendimiento de series de 1 y 2 años y de exportar 1.000.000 de filas | **Alta** | Docker |
| C-02 | **`SPK-02`: Mosquitto real** con el plugin *dynamic security*: crear, suspender y revocar credenciales de estación (`dynsec.py` se escribió sin probarlo) | **Alta** | Docker / servidor |
| C-03 | **Construir y ejecutar las imágenes** (`docs/arquitectura/contenedores.md`, sección 4). Nunca se han construido | **Alta** | Docker, A-01 |
| C-04 | **El contrato MQTT v1 lo debe aceptar Electrónica** (HU-2.1.1); hoy solo está definido y probado con el simulador | Alta | Elec |
| C-05 | `SPK-05`: la cola de tareas con *worker* del ADR-0010. Hoy las descargas corren en un hilo del servidor (la lógica ya está separada) | Media | JG |
| C-06 | HU-3.7.5: medir CPU, memoria, disco y transferencia con el simulador (5 estaciones, varios días) y comprobar que caben en Oracle Always Free; fijar los `mem_limit` | Media | Servidor |
| C-07 | Compatibilidad de las imágenes con ARM (Oracle A1) | Media | Servidor |
| C-08 | Fijar la versión exacta de la imagen de TimescaleDB (hoy `latest-pg16`) | Baja | C-01 |

## D. Decisiones que deben tomar el director o el PO

| ID | Decisión | Por defecto actual |
|----|----------|--------------------|
| D-01 | `PA-29`: reenvío y vigencia del enlace de recuperación | 30 min, espera de 60 s, máximo 5 por hora |
| D-02 | `PA-40`: eliminar al último administrador activo | No se permite |
| D-03 | `PA-48`: activación de cuentas | Implementada según la especificación: enlace por correo de 24 h, reenviable. Validar esos valores |
| D-04 | `PA-46`: límites de descarga y captcha | 5 archivos y 20 descargas por IP y hora, 730 días, 1.000.000 de filas, captcha desactivado |
| D-05 | `PC-14`: **texto de la cita y la licencia** de los archivos (consulta al área legal). **No publicar sin él** | Texto provisional "por definir" |
| D-06 | `PA-24` / `PC-22`: **valores de los umbrales** y regla del color del mapa | Umbrales de prueba (PM2.5 35 y 75); el color usa el nivel de alerta calculado |
| D-07 | `PA-32`: rangos físicos válidos por sensor | Vacíos: no se valida el rango |
| D-08 | `PA-33`: definición de *anomalía en un sensor* | No implementada |
| D-09 | `PA-28`: restaurar una estación eliminada | No existe; eliminar es definitivo desde la plataforma |
| D-10 | `PA-44`: cómo se llega a *Estaciones eliminadas* | Botón en el listado de estaciones |
| D-11 | `PA-43`: correo, teléfono y dirección del pie de página | El pie dice "por definir" |
| D-12 | `PC-07`: correo electrónico y **subdominio/DNS** (reunión con el propietario del dominio) | Sin resolver |
| D-13 | `PA-45`: proveedor de geocodificación (hoy Nominatim de OpenStreetMap) y teselas del mapa para producción | Nominatim y OpenStreetMap |
| D-14 | Cobertura mínima del pipeline: la norma pide 70 %, el pipeline exige 85 % | 85 % |
| D-15 | Resto de `PA` abiertos de la Épica 2 (`PA-37`, `PA-50`, `PA-52`, `PA-54`, `PA-56`): ver `docs/arquitectura/f2_*.md` | Ver cada documento |

## E. Funcionalidad que falta

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| E-01 | **Épica 4: calibración.** Hay una primera versión funcional (alinear, dividir, entrenar seis modelos, métricas, gráficas y descarga). Falta confirmar con el director los modelos mínimos, valores de aceptación y formato de descarga (ver las 10 preguntas del [borrador](../arquitectura/calibracion_borrador_diseno.md)); mover el entrenamiento a un *worker* con límite de memoria; medir memoria; estimación de variables (F4.5) | Alta | Dir, JG |
| E-02 | Anomalías en sensores (`PA-33`) | Media | D-08 |
| E-04 | Restaurar una estación eliminada | Baja | D-09 |
| E-05 | Plantilla de tópico por formato de mensaje (`RF-260`) | Baja | JG |
| E-06 | Eliminar un formato MQTT (hoy solo se deja de usar) | Baja | JG |
| E-10 | Retirar las rutas antiguas de la API (`/stations`, `/alerts`, `/dashboard`) que aún devuelven datos simulados | Baja | JG |
| E-11 | Eliminar el correo de contacto "por definir" cuando exista (`NEXT_PUBLIC_CONTACT_EMAIL`) | Baja | D-11 |

## F. Interfaz

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| F-01 | **Ajustar todas las pantallas a los mockups** (la administración, la descarga, el mapa y las cuentas se hicieron sin ellos y son provisionales) | Alta | Mock |
| F-02 | Revisar el diseño en **celular y tableta** (HU-3.2.7); nunca se ha verificado | Alta | JG |
| F-03 | Pruebas automáticas de la interfaz (Vitest y Playwright); hoy solo se verifica compilando y con ESLint | Media | JG |
| F-04 | Pruebas con usuarios (HU-1.3.1 y 1.3.2) | Media | Dir |
| F-05 | Textos centralizados en español (la norma lo pide; hoy están en cada componente) | Baja | JG |

## G. Calidad y herramientas

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| G-01 | **mypy** (tipos en Python, estricto en `ingestion`): la norma lo pide; habría que anotar tipos antes | Media | JG |
| G-02 | Docstrings (reglas `D` de Ruff) en módulos públicos | Baja | JG |
| G-03 | `pre-commit` para correr Ruff y Prettier antes de cada commit | Baja | JG |
| G-04 | SonarQube Cloud (`ADR-015`): verificar el límite de líneas del plan gratuito | Baja | Dir |
| G-05 | Quedan 21 avisos en las pruebas (no son del código de la aplicación) | Baja | JG |
| G-06 | El commit de formato (`df21897`) cambió casi todos los archivos: lo verá el revisor del PR; tenerlo presente al hacer `git blame` | Baja | — |

## H. Operación (Épica 3, F3.7 a F3.9)

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| H-01 | Despliegue automático a `pruebas` y con aprobación a `produccion`, y volver a la versión anterior (HU-3.7.3) | Alta | A-01, servidor |
| H-02 | **Publicar con HTTPS** en el subdominio acordado, redirección de HTTP y renovación del certificado (HU-3.7.4) | Alta | D-12, servidor |
| H-03 | Respaldos automáticos de la base de datos (HU-3.8.1) y **prueba de restauración** (HU-3.8.2) | Alta | C-01 |
| H-04 | Monitoreo básico y alertas de operación (HU-3.8.4) | Media | Servidor |
| H-05 | Cómo evitar que Oracle recupere instancias inactivas (HU-3.7.5) | Media | Servidor |
| H-06 | **Manual de despliegue**, manual de usuario y técnico, y plan de operación a 24 meses (HU-3.9.1 a 3.9.3) | Media | JG |
| H-07 | Transferencia de conocimiento al Operador y entrega de las cuentas de los servicios (HU-1.5.1 y 1.5.2) | Media | Dir |

## I. Documentación y orden del repositorio

| ID | Pendiente | Prior. | Depende de |
|----|-----------|:------:|------------|
| I-02 | Identificadores `RG-15` a `RG-17` duplicados en los documentos de riesgos | Baja | JG |
| I-03 | `R-10` dice "bróker administrado" pero el ADR-0007 decidió Mosquitto propio | Baja | JG |
| I-04 | Escribir el ADR que falta: `0011` (aprendizaje automático y exportación de modelos, `SPK-06`). Depende de decisiones que aún no se toman | Baja | Dir |
| I-05 | Los ADR están en estado *Propuesta*: faltan el aval del director | Media | Dir |
| I-06 | **El acta real del Release** (hoy hay solo un borrador) y la redacción del documento del trabajo de grado (HU-1.4.1 y 1.4.2) | Media | JG, Dir |
| I-07 | Varios documentos citan rutas `documentos/…` que ahora son `docs/proyecto/…` | Baja | JG |
| I-08 | Tu carpeta local `documentos/` es un repositorio aparte con un commit sin subir (`b42878a`); ya es redundante con `docs/proyecto/`. Decidir si se borra | Baja | Tú |
| I-09 | Archivo `.idea/jsLibraryMappings.xml` sin seguimiento (configuración del editor) | Baja | Tú |

## J. Valores a validar

| ID | Valor | Hoy |
|----|-------|-----|
| J-01 | Tolerancia de la marca de tiempo | 5 minutos |
| J-02 | Tiempo máximo sin mensajes antes de dar la estación por desconectada | 10 minutos |
| J-03 | Intervalo de actualización de mapa, listado y detalle | 30 segundos (configurable, mínimo 5) |
| J-04 | Límites del inicio de sesión | 5 fallos por cuenta y 20 por IP en 15 min; bloqueo de 1 a 30 min |
| J-05 | Zona esperada de las estaciones (rectángulo) | Rionegro, ajustable |
| J-06 | Tamaño máximo de un mensaje MQTT | 4096 bytes |

---

## Resueltos

| Fecha | Qué |
|-------|-----|
| 2026-11-19 | `argon2-cffi` faltaba en `requirements.txt` (habría roto el pipeline y cualquier contenedor) |
| 2026-11-19 | `documentos` se había subido como puntero a un repositorio anidado; retirado en `2897c1b` |
| 2026-11-19 | `npm run lint` estaba roto (`next lint` ya no existe en Next 16) |
| 2026-11-19 | A-03: el trabajo *Contenedores* del pipeline corre solo en pushes a `develop` y `main`, no en cada PR |
| 2026-11-19 | I-01: historias desactualizadas corregidas (HU-2.3.1, HU-2.2.5 y la Épica 4 tras retirar V-29 y V-32); ver la nota al final de `historias_usuario.md` |
| 2026-11-19 | I-10: [`estado_historias.md`](estado_historias.md) con el estado propuesto de cada historia |
| 2026-11-19 | I-04 (parcial): escritos `ADR-0012`, `0013`, `0015` y `0022`; quedan `0011` y `0017` |
| 2026-11-19 | B-05 y B-06: límite de intentos al cambiar contraseña y eliminar cuenta (por administrador, bloqueo progresivo) y de solicitudes de recuperación por IP (10 en 15 min, respuesta neutra) |
| 2026-11-19 | E-07, E-08 y E-09: clic en el mapa para elegir la ubicación (con dirección por geocodificación inversa), mapa pequeño en el detalle y estaciones ocultas con *Oculta*, Editar y Mostrar para el administrador en el listado (`GET /admin/hidden-stations`). Falta verlo en un navegador |
| 2026-11-19 | E-03: listado, edición (nombre y correo) y eliminación de otros administradores (`/admin/administrators`); no se edita ni elimina a uno mismo desde ahí (va por *Mi perfil*). Faltan por decidir el reenvío de enlace y la gestión por el director (PA-48). Falta verlo en un navegador |
| 2026-11-19 | B-11: al iniciar sesión se borran las sesiones vencidas, revocadas o inactivas, y la última actividad se anota como mucho una vez por minuto en vez de en cada petición |
| 2026-11-19 | HU-4.2.2 (parcial): alineación por minuto de varias series (`backend/app/calibration`), sin interpolar, con exclusión de lecturas de marca corregida e informe de lo excluido. Falta exponerla en la API cuando exista la pantalla de calibración (V-30) |
| 2026-11-19 | Épica 4: módulo de calibración completo en primera versión (`/admin/calibration`, pantalla *Calibración*): seis modelos, métricas, gráficas, descarga e informe de lo excluido. Valores y formatos propuestos, a confirmar con el director. Falta verlo en un navegador. Antes: (parcial, sin API): métricas de calibración (R² contra la diagonal, RMSE, MAE, sesgo y pendiente, crudo y calibrado) y división por bloques de tiempo con aviso de rango (`backend/app/calibration/metrics.py` y `split.py`). Valores 70/30 y 500 pares mínimos son propuestos |

## Orden sugerido para resolver

1. **B-01**: cambiar las claves del WiFi y de ThingSpeak (lo hace usted, en 10 minutos).
2. **A-01, A-02, A-07**: dejar el pipeline funcionando.
3. **C-00, luego C-03, C-01, C-02**: instalar Docker y probar contenedores, TimescaleDB y Mosquitto reales: son las mayores incógnitas técnicas. (Hasta que haya Docker, el trabajo *Contenedores* del pipeline de Azure puede dar la primera señal de C-03 y C-01: ver A-01.)
4. **D-05, D-06, D-12, B-04**: decisiones que bloquean publicar (cita legal, umbrales, dominio, correo).
5. **F-01, F-02**: mockups y celular.
6. **H-01 a H-03**: despliegue, HTTPS y respaldos.
7. **E-01**: Épica 4 (calibración).
