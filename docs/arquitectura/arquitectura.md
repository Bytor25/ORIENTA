# Documento de arquitectura

**Proyecto:** Plataforma web de monitoreo de calidad del aire con sensores de bajo costo (IDI-FR-05).
**Documento:** DOC-07. **Historia:** HU-1.2.3.
**Versión:** 1 (propuesta, pendiente de aceptación del PO).
**Fecha:** 2026-11-18.
**Basado en:** modelo C4 (Brown) y la plantilla arc42, en versión reducida.
**Documentos relacionados:** [`analisis_comparativo_stack.md`](analisis_comparativo_stack.md), [`datos/modelo_datos.md`](datos/modelo_datos.md), ADR [`0004`](../adr/0004-backend-python-fastapi.md) a [`0010`](../adr/0010-tareas-en-segundo-plano.md) y [`0016`](../adr/0016-monolito-modular.md), `plataforma_web_descripcion.md` v6, `contextualizacion.md` v11.

> **Estado.** Es una arquitectura **objetivo**: la mayor parte aún no está construida. El repositorio contiene un prototipo que cubre la capa de consulta con un proveedor de datos simulado; la sección 9 dice qué se reutiliza y qué cambia. Las validaciones de infraestructura (`SPK-01` a `SPK-05`) siguen pendientes.

---

## 1. Contexto y objetivos de la arquitectura

Recibir por MQTT, validar, almacenar, visualizar y exportar los datos de una red de estaciones IoT de calidad del aire, con consulta pública sin sesión, administración de estaciones y un módulo de calibración, **dentro de $2.000.000 COP a 24 meses y de los límites de Oracle Cloud *Always Free*** (`R-01`, `R-11`), con un equipo de dos personas.

**Atributos de calidad que guían el diseño** (de `contextualizacion.md` §3.1 y los `RNF-xx`)

| Atributo | Meta | Táctica principal |
|----------|------|-------------------|
| Costo | $0 a $144.000 en 24 meses (escenarios E1 y E2) | Todo autoalojado en Oracle; bróker propio |
| Rendimiento (`RNF-04`) | Gráficos de 2 años en un tiempo razonable (valor por definir) | Agregados continuos; ≈ 1.500 puntos por serie; caché de respuestas públicas |
| Seguridad (`RNF-03`, `RNF-07`, `RNF-09`, `RNF-10`) | Permisos en el servidor; TLS; ACL por estación; límites por IP | Control de rol en cada endpoint; Mosquitto con ACL; Caddy con TLS; límite de frecuencia |
| Disponibilidad | Tolerancia alta (criticidad baja) | Reinicio automático de contenedores; respaldos; plan B en VPS |
| Mantenibilidad | Heredable por quien opere la plataforma (`RG-04`) | Monolito modular, una sola base de datos, contenedores, documentación en `docs/` |
| Portabilidad (`RG-08`) | Cambiar de proveedor en horas | Todo en contenedores con `docker compose` |
| Usabilidad y accesibilidad (`RNF-01`, `RNF-02`, `RNF-12`) | Español, celular, estado no solo con color | Componentes comunes en el frontend |

---

## 2. Restricciones que condicionan la arquitectura

`R-01` (presupuesto), `R-04` (dos desarrolladores), `R-07` (datos indicativos), `R-08` (Ley 1581), `R-09` (UTC−5), `R-10` (MQTT), `R-11` (Oracle *Always Free*); decisiones de alcance: sin aplicar modelos a datos en vivo (`RN-35`), sin reenvío de datos tras desconexiones (`RN-34`), sin notificaciones por correo de alertas (`RN-22`). Detalle en `documento_fundacional_metodologia.md` §4.

---

## 3. Vista de contexto (C4, nivel 1)

```mermaid
flowchart LR
    V[Visitante<br/>ciudadanía e investigadores]
    A[Administrador]
    E[Estaciones IoT<br/>sensores de bajo costo]
    S((Plataforma web<br/>de monitoreo))
    C[Servicio de correo<br/>activación y recuperación]
    K[Servicio de captcha]
    M[Mapas y geocodificación<br/>OpenStreetMap y Nominatim]
    B[(Almacenamiento externo<br/>de respaldos)]

    V -- "consulta y descarga, sin sesión" --> S
    A -- "gestiona estaciones, alertas,<br/>cuentas y calibración" --> S
    E -- "publican lecturas por MQTT" --> S
    S -- "envía enlaces" --> C
    S -- "valida antes de generar archivos" --> K
    S -- "teselas y direcciones" --> M
    S -- "copias periódicas" --> B
```

| Actor o sistema | Relación |
|-----------------|----------|
| Visitante | Mapa, listado, detalle, gráficos y descarga de archivos sin registrarse (`RN-27`) |
| Administrador | Estaciones, sensores, credenciales, formatos MQTT, alertas, configuración, cuentas de otros administradores y módulo de calibración |
| Estaciones IoT | Publican un mensaje cada 30 s con sus lecturas; **su firmware es responsabilidad de Ingeniería Electrónica** |
| Correo | Enlaces de activación y recuperación de contraseña (`ADR-017`, abierto) |
| *Captcha* | Protege la generación de archivos (`RN-40`) |
| Mapas | Teselas de OpenStreetMap y geocodificación con Nominatim (`SPK-07`) |
| Respaldos | Copias fuera del servidor principal |

---

## 4. Vista de contenedores (C4, nivel 2)

```mermaid
flowchart TB
    subgraph Internet
      V[Visitante / Administrador<br/>navegador]
      E[Estaciones IoT]
    end

    subgraph VM["Oracle Cloud Always Free: VM de produccion (docker compose)"]
      P[Caddy<br/>proxy inverso y TLS]
      W[Web<br/>Next.js standalone]
      API[API<br/>FastAPI]
      I[Ingestor MQTT<br/>proceso Python]
      WK[Worker<br/>tareas en segundo plano]
      BR[Mosquitto 2<br/>dynamic security y TLS]
      DB[(PostgreSQL<br/>con TimescaleDB)]
      F[(Volumen de archivos<br/>de descarga)]
    end

    R[(Respaldos fuera<br/>del servidor)]
    SIM[Simulador de estaciones<br/>solo pruebas]

    V -- "HTTPS 443" --> P
    P -- "/" --> W
    P -- "/api" --> API
    W -- "consultas del servidor" --> API
    E -- "MQTT con TLS 8883" --> BR
    SIM -. "publica con el mismo contrato" .-> BR
    BR -- "suscripcion" --> I
    I -- "lecturas validadas" --> DB
    API -- "SQL" --> DB
    API -- "alta, regeneracion<br/>y baja de credenciales" --> BR
    API -- "encola tareas" --> DB
    WK -- "toma tareas" --> DB
    WK -- "escribe archivos" --> F
    API -- "entrega archivos" --> F
    DB -. "pg_dump diario" .-> R
```

| Contenedor | Tecnología | Responsabilidad | ADR |
|------------|-----------|-----------------|-----|
| **Caddy** | Caddy 2 | HTTPS con certificados automáticos; enruta `/` a la web y `/api` a la API; límite de frecuencia por IP | `ADR-0009` |
| **Web** | Next.js 16, React 19, TypeScript, Tailwind, Apache ECharts | Interfaz pública y de administración, en español | `ADR-0005`, `ADR-0008` |
| **API** | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic | REST de consulta, administración, exportación y calibración; sesiones; control de rol | `ADR-0004` |
| **Ingestor** | Python (mismo código que la API) | Se suscribe al bróker, interpreta cada mensaje con el formato de su estación, valida, guarda, recalcula estado y nivel de alerta, genera alertas | `ADR-0016` |
| **Worker** | Python (mismo código) | Generación de archivos, cálculo periódico de estados (desconexión), limpiezas y entrenamiento de modelos | `ADR-0010` |
| **Mosquitto** | Mosquitto 2 con *dynamic security* | Autenticación por estación, ACL por tópico, TLS | `ADR-0007` |
| **PostgreSQL + TimescaleDB** | PostgreSQL con TimescaleDB *Community* | Datos relacionales, lecturas y agregados; cola de tareas | `ADR-0006` |
| **Volumen de archivos** | Volumen de Docker | Archivos de descarga (máximo 12 h) | `RN-40` |
| **Simulador** | Python | Publica datos con el mismo contrato (`S-03`) | — |

**Mismo código, tres procesos.** API, ingestor y *worker* comparten el mismo repositorio, modelos y servicios, pero se ejecutan como procesos separados para que una descarga o un entrenamiento no afecte a la ingesta (`ADR-0016`, `RNF-11`).

---

## 5. Vista de componentes del backend (C4, nivel 3)

El backend se organiza por **módulos de dominio**, con capas internas. Los nombres de carpeta del prototipo (`api/v1`, `services`, `schemas`, `providers`, `core`, `config`) se conservan.

```mermaid
flowchart TB
    subgraph Entrada
      R[api/v1<br/>routers REST]
      IN[ingestion<br/>suscriptor MQTT]
      WK[workers<br/>tareas]
    end

    subgraph Dominio
      SE[estaciones]
      LE[lecturas]
      AL[alertas]
      CU[cuentas]
      CAT[catalogo]
      FOR[formatos MQTT]
      EXP[exportacion]
      CAL[calibracion]
      CFG[configuracion]
    end

    subgraph Infraestructura
      REPO[repositorios SQL]
      BRK[cliente del broker<br/>credenciales]
      MAIL[cliente de correo]
      CAPT[cliente de captcha]
    end

    R --> SE & LE & AL & CU & CAT & FOR & EXP & CAL & CFG
    IN --> FOR --> LE --> SE --> AL
    WK --> EXP & SE & CAL
    SE & LE & AL & CU & CAT & FOR & EXP & CFG --> REPO
    SE --> BRK
    CU --> MAIL
    EXP --> CAPT
```

| Módulo | Qué hace | Requisitos |
|--------|----------|------------|
| `estaciones` | Crear, editar, habilitar, deshabilitar, ocultar y eliminar; máquina de estados **en un solo servicio** (`RQ-40`); sincroniza el bróker | V-06 a V-08, V-14, V-18, `RN-15`, `RN-38` |
| `lecturas` | Consulta por rango y agregados; **único punto de acceso a `lectura_visible`** (filtro por estado, `RN-39`) | V-02 a V-04, `RNF-04` |
| `alertas` | Una alerta por episodio; evidencia como foto fija; marca de vista individual | V-16, V-17, `RN-09`, `RN-10`, `RQ-68` |
| `cuentas` | Sesión en el servidor, activación, recuperación, anonimización | V-01, V-10, V-13, V-33 a V-36, `RNF-07` |
| `catalogo` | Sensores, variables y asignación a estaciones | V-25, V-26 |
| `formatos` | Formatos de mensaje versionados, validación con esquema y prueba previa | V-27, `RN-29` |
| `exportacion` | Solicitudes de archivo, *captcha*, límites, *streaming*, vencimiento | V-05, `RN-40` |
| `calibracion` | Emparejamiento por minuto y entrenamiento en memoria; no persiste | V-30, `RN-35`, `RN-36` |
| `configuracion` | Umbrales y parámetros del sistema | V-15 |

**Reglas de dependencia**
1. Los routers **no** acceden a la base de datos; llaman a servicios del dominio.
2. Las consultas de lecturas **solo** pasan por el módulo `lecturas`, para que el filtro de visibilidad sea único.
3. El control de rol es una **dependencia de FastAPI** aplicada a todos los endpoints de administración (`RQ-01`).

---

## 6. Flujos principales

### 6.1 Ingesta de una lectura

```mermaid
sequenceDiagram
    participant E as Estación
    participant B as Mosquitto
    participant I as Ingestor
    participant DB as PostgreSQL / TimescaleDB

    E->>B: publica mensaje JSON (TLS, credencial propia)
    B->>B: valida credencial y ACL del tópico
    B->>I: entrega el mensaje
    I->>I: identifica la estación por el tópico y por el usuario del bróker
    I->>I: interpreta con el formato de la estación y valida
    alt mensaje válido
        I->>DB: inserta lecturas (formato largo)
        I->>DB: actualiza ultimo_mensaje_en, estado y nivel_alerta
        I->>DB: abre o cierra alertas por episodio si cruza un umbral
    else mensaje inválido
        I->>DB: guarda mensaje_rechazado con límite de tamaño
        I->>DB: abre alerta informativa por episodio
    end
```

Reglas: la estación solo se escucha si está en `NoData`, `Active`, `Warning` o `Error` (`RN-38`); si la marca de tiempo no es válida, se guarda con la hora de recepción y `corregida = true` (`RN-33`); la identidad de la estación no depende solo del tópico (`RQ-129`).

### 6.2 Consulta pública

1. El navegador pide la página a **Caddy**, que la entrega desde **Web**.
2. Web llama a `/api` con el rango elegido; la API consulta **solo** `lectura_visible` y los agregados según la tabla de resolución (`modelo_datos.md` §6.2).
3. Las respuestas públicas se guardan en una **caché de pocos segundos** y hay un límite de frecuencia por IP (`RQ-04`, `RQ-16`, `RNF-10`).

### 6.3 Exportación

1. La persona resuelve el *captcha*; la API valida filtros y límites en el servidor (`RQ-31`).
2. Se crea una `solicitud_archivo` y una tarea; el **worker** genera el archivo por *streaming*, con avance y cancelación (`RQ-32`).
3. El archivo vence a las 12 horas o al generar otro (`RN-40`).

### 6.4 Alta de una estación

1. El administrador crea la estación (V-14); la API la guarda en `NoData` y **pide al bróker** crear el usuario y la ACL (`RN-28`).
2. La contraseña se muestra **una sola vez**; solo se guarda el usuario y las fechas (`RQ-61`).
3. Si el bróker falla, la estación queda marcada como pendiente y se muestra el error (`RQ-60`); la operación es idempotente.
4. Se genera una alerta informativa con el administrador (`RN-26`).

---

## 7. Vista de despliegue

```mermaid
flowchart LR
    subgraph Oracle["Oracle Cloud Always Free (región principal)"]
      subgraph Prod["VM produccion"]
        C1[docker compose<br/>produccion]
      end
      subgraph Test["VM o contenedores pruebas"]
        C2[docker compose<br/>pruebas]
      end
      OS[(Object Storage<br/>respaldos)]
    end
    DNS[Subdominio del dominio<br/>del docente]
    ALT[Plan B: VPS x86<br/>mismo docker compose]

    DNS --> C1
    C1 -. "pg_dump" .-> OS
    C1 -. "restauración" .-> ALT
```

- **Entornos:** `pruebas` (se despliega desde `develop`) y `produccion` (desde `main`), con la misma definición de contenedores (`ADR-0003`, `ADR-0009`).
- **Puertos expuestos:** 443 (web y API) y 8883 (MQTT con TLS). El resto solo dentro de la red de Docker.
- **Plan B:** si no se puede crear o se pierde la VM (`RG-15` y `RG-16`), se despliega el mismo `docker compose` en un VPS (escenario E3 del plan de costos, $768.000 a 24 meses).
- **Dominio:** subdominio del dominio de un docente; configuración DNS y certificado por acordar (`PC-07`).

### Presupuesto de recursos en la VM de producción *(estimación a validar en `SPK-01`)*

| Contenedor | Memoria estimada |
|-----------|-----------------:|
| PostgreSQL + TimescaleDB | 4 a 6 GB |
| API | 0,5 GB |
| Web (Next.js) | 0,5 GB |
| Ingestor | 0,25 GB |
| *Worker* (picos por entrenamiento) | 1 a 2 GB |
| Mosquitto | < 0,1 GB |
| Caddy | < 0,1 GB |
| **Total** | **≈ 7 a 10 GB de los 24 GB disponibles** |

Queda margen para el entorno `pruebas` y para el entrenamiento de modelos con un límite de memoria y de entrenamientos simultáneos (`RNF-11`, `RQ-105`).

---

## 8. Seguridad (decisiones transversales)

| Tema | Decisión | Requisitos y riesgos |
|------|----------|----------------------|
| Sesiones | Sesión en el servidor, cookie `HttpOnly`, `Secure` y `SameSite`; la web y la API comparten origen detrás de Caddy, lo que evita CORS cruzado | `RQ-06`, `RQ-07` |
| Control de acceso | Dependencia de FastAPI que exige rol `admin` en cada endpoint de administración; pruebas automáticas sin sesión que esperen 401 o 403 | `RNF-03`, `RQ-01` |
| Contraseñas | *Hash* Argon2; política de `RN-14`; la nueva no puede ser igual a la anterior (`RN-07`) | `RNF-07` |
| Enlaces y tokens | Aleatorios largos, guardados como *hash*, de un solo uso y con vencimiento | `RQ-49`, `RQ-141` |
| Bróker | Autenticación por estación, ACL por tópico, TLS; la identidad no depende solo del tópico | `RNF-09`, `RQ-129` |
| Límites públicos | Límite de frecuencia por IP y por cookie de cliente, *captcha* en descargas, rango y tamaño máximos | `RNF-10`, `RQ-30`, `RQ-118` |
| Entradas | Validación con Pydantic; consultas parametrizadas | `RQ-31` |
| Datos personales | Solo nombre y correo de administradores; anonimización al eliminar; política de datos publicada | `R-08`, `RNF-08` |
| Secretos | Fuera del repositorio (variables de entorno o gestor de secretos); no se registran credenciales en *logs* | `RQ-61`, `RQ-93` |

---

## 9. Reutilización del prototipo existente

El repositorio contiene un prototipo funcional de consulta. La decisión del equipo del 2026-11-18 es **reutilizar la interfaz Next.js** y **cambiar la fuente de datos**.

### 9.1 Qué se mantiene

| Elemento | Dónde | Uso en la arquitectura objetivo |
|----------|-------|---------------------------------|
| Backend FastAPI con `api/v1`, `services`, `schemas`, `core`, `config` y pruebas | `backend/` | Se conserva como base de la API |
| Patrón `SensorDataProvider` (clase abstracta con `get_stations`, `get_measurements`, `get_alerts`…) y `MockProvider` | `backend/app/providers/` | Pasa a ser el **puerto de lectura**; se agrega `TimescaleProvider` que consulta la base de datos. El `MockProvider` queda para pruebas y para trabajar sin base de datos |
| Pantallas de panel, listado y detalle de estaciones y alertas | `frontend/src/app` y componentes | Se reutilizan y se conectan a la API real |
| Gráficos con Apache ECharts (antes Recharts) | `frontend/src/components/charts` | Se mantienen detrás de un componente propio (`ADR-0008`) |
| Indicadores de funcionalidad (`features.ts`) | `frontend/src/lib` | Útiles para activar vistas por Release |
| Textos en español (`i18n/es.ts`) | `frontend/src/i18n` | Se mantiene (`R-09`, `RNF-12`) |

### 9.2 Qué cambia

| Brecha | Estado actual | Qué hay que hacer |
|--------|---------------|-------------------|
| Fuente de datos | ThingSpeak, Ubidots y *mock* | **Quitar** los adaptadores de ThingSpeak y Ubidots del flujo (no están en el alcance; `PC-10` excluye integraciones externas) y agregar la base de datos y la ingesta MQTT |
| Estados de estación | `online`, `offline`, `warning` | Reemplazar por `NoData`, `Active`, `Warning`, `Error`, `Inactive`, `Hidden`, `Deleted` (`RN-15`) |
| Modelo de lectura | Variables como campos conocidos | Pasar al formato largo con catálogo de variables (`ADR-0006`) |
| Persistencia | Ninguna | PostgreSQL con TimescaleDB, Alembic y repositorios |
| Autenticación y roles | Ninguna | Módulo `cuentas` y dependencia de rol |
| Dependencias del backend | `fastapi`, `pydantic`, `httpx`, `pytest`; **`paho-mqtt` ya agregado en F2.1** (`app/ingestion/`) | Agregar SQLAlchemy 2, Alembic, un cliente de correo y la cola de tareas |
| Código duplicado en el frontend | Carpetas paralelas: `src/api/services` y `src/services`; `src/components/{alerts,dashboard,stations}` y `src/features/*/components` | **Consolidar** en `features/` (una sola estructura) antes de agregar pantallas |
| Variables de entorno | Hay *fallbacks* `VITE_*` heredados | Eliminarlos: ya no se usa Vite |
| Documento `frontend_estructura.md` | Describe React + Vite | Actualizar o reemplazar por el ADR de Next.js |

### 9.3 Ejecución del frontend

Next.js se despliega como contenedor `standalone` detrás de Caddy (`ADR-0005`). Las páginas públicas obtienen los datos de `/api`; no hay acceso a la base de datos desde Next.js.

---

## 10. Decisiones de arquitectura y estado

| ID | Decisión | Estado | Validación pendiente |
|----|----------|--------|----------------------|
| `ADR-0004` | Backend Python 3.12 + FastAPI | Propuesta | — |
| `ADR-0005` | Frontend Next.js (reutiliza el prototipo) | Propuesta | Memoria del contenedor |
| `ADR-0006` | PostgreSQL + TimescaleDB, modelo de lecturas en formato largo | Propuesta | `SPK-03` |
| `ADR-0007` | Bróker Mosquitto propio | Propuesta | `SPK-02` |
| `ADR-0008` | Visualización con Recharts (con reserva de ECharts) | Propuesta | `SPK-04` |
| `ADR-0009` | Oracle *Always Free* con VPS de respaldo | Propuesta | `SPK-01` |
| `ADR-0010` | Cola de tareas sobre PostgreSQL | Propuesta | `SPK-05` |
| `ADR-0016` | Monolito modular con procesos separados | Propuesta | — |
| `ADR-0011` (modelos de aprendizaje automático y exportación) | Abierta | — | `SPK-06`, `PA-54` |
| `ADR-0012` (mapas y geocodificación) | Abierta | — | `SPK-07` |
| `ADR-0013` (autenticación y sesiones) | Abierta; este documento propone sesiones en el servidor | — | Sprint de autenticación |
| `ADR-017` (proveedor de correo) | Abierta | — | Sprint de autenticación |

Los ADR con estado *Propuesta* pasan a *Aceptada* cuando el PO los acepte y quede registrado en el acta del Release.

---

## 11. Riesgos de arquitectura

| Riesgo | Respuesta en esta arquitectura |
|--------|--------------------------------|
| `RG-01` Estaciones no listas | Simulador con el mismo contrato; el ingestor no distingue datos simulados de reales |
| `RG-02` Costos | Escenario base de $0; bróker propio; alarma y medidas en el plan de costos |
| `RG-05` Pérdida de datos | Respaldos fuera del servidor y restauración probada antes de producción |
| `RG-08` Cambios de proveedor | Contenedores portables; plan B en VPS |
| `RG-13` Cambio de formato del mensaje | Formatos versionados por estación con prueba previa |
| `RG-15` (contextualización) y `RG-16` (fundacional) Oracle recupera o no concede la VM | Despliegue reproducible; respaldo externo; cuenta *Pay As You Go* sin consumo |
| `RC-01` (cronograma) El prototipo está lejos del plan | Se reutiliza lo construido; se sigue el orden de `cronograma_proyecto.md` |
| `RQ-18` Gráficos de 2 años | Agregados continuos y regla de ≈ 1.500 puntos por serie |
| `RQ-01` Permisos solo en la interfaz | Control de rol en el servidor y pruebas por endpoint |

---

## 12. Pendientes

1. Ejecutar `SPK-01` a `SPK-05` y registrar los resultados en los ADR (Sprint 08 y 09 del cronograma).
2. Redactar los ADR `0011` a `0013` y `ADR-017` cuando se decidan.
3. Confirmar con el equipo su conocimiento de MQTT y TimescaleDB (criterio C7).
4. Actualizar `frontend_estructura.md` y el documento fundacional original (§8.5, que habla de React + Vite).
5. Registrar el cambio de bróker administrado a propio en `R-10` (`gestion_cambios.md`).
