# Estructura del frontend — Plataforma web IDI-FR-05

**Documento:** guía de estructura e infraestructura del frontend.
**Estado:** propuesta, para validar antes de empezar la implementación.
**Relacionado con:** `ADR-005` (React + Vite + TypeScript), `ADR-014` (monorepo), `ADR-016` (arquitectura), sección 5.8 del documento fundacional (normativa React), especificación funcional v4 (`V-xx`, `C-xx`, `RF-xx`, `RNF-xx`).

---

## 0. Decisión previa: microservicios

El documento fundacional propone un **monolito modular** (`ADR-016`), con el argumento de que dos developers, un servidor y $2.000.000 COP en 24 meses (`R-01`) no justifican la complejidad operativa de los microservicios. Si el proyecto pasa a microservicios, conviene registrarlo con un ADR nuevo que reemplace al `ADR-016` y actualizar `RG-08`, `RG-16` y el plan de costos (más contenedores, más memoria, más pipelines).

**Esta estructura de frontend funciona igual con ambas arquitecturas**, porque el frontend solo conoce una dirección base (un *API Gateway* o proxy inverso) y módulos de API por dominio. Pasar de monolito a microservicios (o al revés) no obliga a reescribir pantallas, solo a cambiar el contenido de la capa `api/`.

**No se recomienda micro-frontends:** hay una sola aplicación, un equipo de 2 personas y un diseño unificado (`RNF-01`, `RNF-12`). Microservicios en el backend, un solo frontend.

---

## 1. Stack del frontend

| Aspecto | Decisión | Referencia |
|---------|----------|------------|
| Lenguaje | TypeScript en modo `strict` | Fundacional 5.8 |
| Framework | React 18+ (componentes funcionales y hooks) | `ADR-005` |
| Build | Vite (genera archivos estáticos servidos por el proxy inverso) | `ADR-005` |
| Rutas | React Router (rutas con carga diferida por funcionalidad) | 5.8 |
| Estado del servidor | TanStack Query (caché, reintentos, refresco periódico de `RF-15`) | 5.8 |
| Estado de interfaz | Estado local de React; Zustand solo si hace falta estado global de UI (barra lateral, modales) | — |
| Formularios | React Hook Form + Zod | 5.8 |
| Cliente de la API | Tipos generados con `openapi-typescript` desde el OpenAPI de cada servicio | 5.8 |
| Mapas | Leaflet + `react-leaflet` + teselas de OpenStreetMap | `SPK-07` |
| Gráficas | Apache ECharts (candidata, se confirma en `SPK-04`), detrás de un componente envoltorio propio | `ADR-008` |
| Estilos | CSS Modules + tokens CSS (variables) para los colores de estado; Tailwind es una alternativa si el equipo la prefiere (decidir una sola) | 5.8 |
| Calidad | ESLint (flat config, `react-hooks`, `jsx-a11y`) + Prettier | 5.8 |
| Pruebas | Vitest + Testing Library; Playwright para extremo a extremo | 5.8, 5.11 |

> Regla: la librería de gráficas y la de mapas **nunca se importan directamente en las páginas**; se usan a través de `components/charts` y `components/map`. Así, el resultado de `SPK-04` solo cambia un archivo.

---

## 2. Estructura de carpetas

Dentro del monorepo (`frontend/`). Organización **por funcionalidad** (`features/`), no por tipo de archivo.

```
frontend/
├── package.json
├── tsconfig.json                  strict: true, alias @/ → src/
├── vite.config.ts
├── eslint.config.js
├── .prettierrc
├── .env.example                   VITE_API_BASE_URL, VITE_MAP_TILES_URL ...
├── index.html
├── Dockerfile                     build multi-etapa → imagen estática (o artefacto para Caddy)
├── public/
│   └── favicon, logos
├── e2e/                           pruebas Playwright (flujos públicos y de admin)
└── src/
    ├── main.tsx                   punto de entrada
    ├── app/
    │   ├── App.tsx
    │   ├── providers.tsx          QueryClient, Router, tema, contexto de sesión
    │   ├── router.tsx             definición de rutas (sección 3)
    │   ├── guards/
    │   │   ├── RequireAdmin.tsx   protege rutas de administrador (RNF-03)
    │   │   └── PublicOnly.tsx     evita /login con sesión activa
    │   └── layout/
    │       ├── MainLayout.tsx     barra lateral + contenido + pie (RF-G01..G06)
    │       ├── AuthLayout.tsx     solo pie de página (V-01, V-10)
    │       ├── Sidebar.tsx        C-09
    │       └── Footer.tsx         C-10
    ├── features/
    │   ├── map/                   V-02
    │   ├── stations/              V-03, V-04, V-06, V-07, V-08, V-14, V-18, V-26, V-28
    │   ├── exports/               V-05
    │   ├── auth/                  V-01, V-10, V-21
    │   ├── admins/                V-11, V-12, V-13, V-19
    │   ├── alerts/                V-16, V-17
    │   ├── settings/              V-15
    │   ├── sensors-catalog/       V-25
    │   ├── mqtt-format/           V-27
    │   └── analytics/             V-29, V-30, V-31, V-32
    ├── components/                reutilizables sin lógica de negocio
    │   ├── ui/                    Button, Input, Modal, Badge, Table, Tabs, Spinner, EmptyState, ErrorState
    │   ├── status/                StatusBadge (C-01) con texto + color (RNF-02)
    │   ├── charts/                TimeSeriesChart (C-03), ScatterChart (C-11), SeriesComparison
    │   ├── map/                   BaseMap, StationMarker
    │   ├── data/                  HistoryTable (C-04), StationSummary (C-02)
    │   ├── dialogs/               ConfirmDialog (C-05), PasswordVerification (C-06)
    │   ├── forms/                 NewPasswordForm (C-07), LocationPicker (V-06/V-14)
    │   └── credentials/           CredentialsViewer (C-12)
    ├── api/
    │   ├── http.ts                cliente base (fetch/ky): baseURL, cookies, errores, interceptores
    │   ├── errors.ts              mapeo de Problem Details (RFC 9457) a errores tipados
    │   ├── generated/             tipos generados desde OpenAPI (no editar a mano)
    │   │   ├── stations.d.ts
    │   │   ├── readings.d.ts
    │   │   ├── auth.d.ts
    │   │   └── ...
    │   └── services/              un módulo por dominio del backend (sección 5)
    │       ├── stations.ts
    │       ├── readings.ts
    │       ├── exports.ts
    │       ├── auth.ts
    │       ├── alerts.ts
    │       ├── sensors.ts
    │       ├── settings.ts
    │       └── analytics.ts
    ├── lib/
    │   ├── datetime.ts            UTC → America/Bogota (RNF-05, R-09)
    │   ├── format.ts              números, unidades, tamaños de archivo
    │   ├── constants.ts           rangos de tiempo (2.7), N de registros, formatos de archivo
    │   └── permissions.ts
    ├── i18n/
    │   └── es.ts                  textos centralizados en español, lenguaje claro (RNF-12)
    ├── styles/
    │   ├── tokens.css             colores de estado, espaciados, tipografía
    │   ├── reset.css
    │   └── global.css
    ├── types/                     tipos de dominio compartidos (Station, Sensor, Reading, Alert...)
    └── test/
        ├── setup.ts
        └── mocks/                 MSW: handlers que simulan la API
```

### Estructura interna de cada feature

```
features/stations/
├── pages/
│   ├── StationsListPage.tsx       V-03
│   ├── StationDetailPage.tsx      V-04
│   └── DeletedStationsPage.tsx    V-18 (admin)
├── components/
│   ├── StationCard.tsx            C-02 en tarjeta
│   ├── StationHeader.tsx
│   ├── SensorCards.tsx
│   ├── StationEditDialog.tsx      V-06
│   ├── StationStatusDialog.tsx    V-07
│   ├── StationDeleteDialog.tsx    V-08
│   ├── StationCreateDialog.tsx    V-14
│   ├── StationSensorsDialog.tsx   V-26
│   └── RegenerateCredentialsDialog.tsx  V-28
├── hooks/
│   ├── useStations.ts             useQuery del listado
│   ├── useStation.ts
│   └── useStationMutations.ts     crear, editar, estado, eliminar (invalidan caché)
├── schemas.ts                     esquemas Zod de los formularios
└── index.ts                       API pública de la feature
```

**Reglas de dependencia:**
- `app` → `features` → `components` / `api` / `lib`. Nunca al revés.
- Una feature **no importa** de otra feature; si dos comparten algo, sube a `components/` o `lib/`.
- Las páginas componen; los hooks obtienen datos; los componentes de presentación solo pintan.

---

## 3. Mapa de rutas

| Ruta | Vista | Acceso | Layout |
|------|-------|--------|--------|
| `/` | Redirige a `/mapa` | Público | Main |
| `/mapa` | V-02 Mapa principal | Público | Main |
| `/estaciones` | V-03 Listado de estaciones | Público | Main |
| `/estaciones/:stationId` | V-04 Detalle de estación | Público | Main |
| `/descargas` | V-05 Generación de archivos | Público | Main |
| `/login` | V-01 Inicio de sesión | Público (sin sesión) | Auth |
| `/recuperar-contrasena` | V-10 Solicitud y restablecimiento (el enlace del correo lleva un token) | Público | Auth |
| `/perfil` | V-11 Perfil | Admin | Main |
| `/estaciones/eliminadas` | V-18 Estaciones eliminadas | Admin | Main |
| `/alertas` | V-16 Alertas | Admin | Main |
| `/alertas/:alertId` | V-17 Detalle de alerta | Admin | Main |
| `/analitica/fuentes` | V-29 Fuentes de referencia | Admin | Main |
| `/analitica/calibracion` | V-30 Calibración | Admin | Main |
| `/analitica/estimacion` | V-31 Estimación de variables | Admin | Main |
| `/analitica/modelos` | V-32 Modelos | Admin | Main |
| `/catalogo-sensores` | V-25 Catálogo de sensores | Admin | Main |
| `/formato-mqtt` | V-27 Formato del mensaje MQTT | Admin | Main |
| `/configuracion` | V-15 Configuración | Admin | Main |
| `/administradores/nuevo` | V-13 Registro de administradores | Admin | Main |
| `*` | Página 404 | Público | Main |

**Ventanas emergentes** (V-06, V-07, V-08, V-12, V-14, V-19, V-21, V-26, V-28): se montan como diálogos dentro de la página que las abre, no como rutas. Excepción: V-14 y V-05 con filtros precargados pueden usar parámetros de URL (`/descargas?estaciones=…&desde=…&hasta=…`) para que el enlace sea compartible (`RF-26`, `RF-36`, `RF-49`).

**Filtros en la URL:** los filtros de gráficos y tablas (estación, sensor, variable, rango) se guardan en *search params*, así cualquier vista es enlazable y se conserva al recargar.

**Carga diferida:** cada feature se carga con `React.lazy`. Las vistas de administración y de analítica no deben engordar el paquete que descarga la ciudadanía (`RNF-01`, `RNF-04`).

---

## 4. Estado, sesión y permisos

- **Datos del servidor:** siempre con TanStack Query. Nada de copiar respuestas de la API a un estado global.
  - Claves de caché por dominio: `['stations']`, `['stations', id]`, `['readings', filtros]`, `['alerts', filtros]`.
  - `refetchInterval` toma el valor de `RF-141`/V-15 (intervalo de actualización) para mapa, listado y detalle (`RF-15`).
  - Las mutaciones invalidan las claves afectadas.
- **Sesión del administrador:** cookie `HttpOnly`, `Secure`, `SameSite=Lax` emitida por el servicio de autenticación. El frontend **no guarda tokens** en `localStorage` (reduce el riesgo ante XSS, `RNF-07`).
  - Un hook `useSession()` consulta `GET /auth/me`. Si responde 401 → visitante.
  - `RequireAdmin` redirige a `/login` y recuerda la ruta de destino.
  - Si hay CSRF (por usar cookies), el cliente HTTP envía el encabezado correspondiente en métodos que modifican datos.
- **Permisos:** el frontend solo **oculta** lo que el rol no puede usar (botones, rutas). El permiso real se valida siempre en el servidor (`RNF-03`).
- **Tiempo:** el backend entrega fechas en UTC (ISO 8601); `lib/datetime.ts` es el único lugar que las convierte a `America/Bogota`.

---

## 5. Capa de API y microservicios

El frontend habla con **un solo origen** (`/api/v1`), resuelto por el proxy inverso / API Gateway. Así no hay CORS, las cookies funcionan y el frontend ignora cuántos servicios hay detrás.

```
Navegador ──► Proxy inverso / Gateway (Caddy, Traefik o similar)
                 ├── /           → archivos estáticos del frontend
                 ├── /api/v1/auth/*       → servicio de identidad
                 ├── /api/v1/stations/*   → servicio de estaciones y catálogo
                 ├── /api/v1/readings/*   → servicio de lecturas (consulta)
                 ├── /api/v1/exports/*    → servicio de exportación
                 ├── /api/v1/alerts/*     → servicio de alertas
                 └── /api/v1/analytics/*  → servicio de analítica
```

> La división en servicios del diagrama es una **sugerencia** alineada con las áreas de Azure DevOps (Identidad y acceso, Ingesta de datos, Visualización, Exportación, Administración, Analítica). La ingesta MQTT no la consume el frontend (es un proceso interno), por eso no aparece. La partición definitiva se decide en el ADR de arquitectura.

**Reglas de la capa `api/`:**
1. `http.ts` es el único lugar donde se usa `fetch`. Configura `baseURL = import.meta.env.VITE_API_BASE_URL` (por defecto `/api/v1`), `credentials: 'include'`, tiempo máximo de espera y manejo de errores.
2. Cada archivo de `api/services/` agrupa los endpoints de **un dominio** y devuelve datos ya tipados. Si un dominio pasa de un servicio a otro, solo cambia ese archivo.
3. Los tipos se generan con `openapi-typescript` desde el OpenAPI de cada servicio (script `npm run api:generate`). Los tipos generados no se editan; los tipos de dominio de `types/` se derivan de ellos.
4. Los errores siguen *Problem Details* (RFC 9457): `errors.ts` los convierte en un `ApiError` con `status`, `title`, `detail` y errores por campo, que los formularios pintan junto a cada campo.
5. **Paginación por cursor** en series de tiempo; el gráfico pide **datos agregados según el rango** (crudos para 24 h, promedios horarios para un mes, diarios para 2 años) para cumplir `RNF-04`. El frontend no agrega datos por su cuenta.
6. **Tareas largas** (V-05 exportación, V-30/V-31 entrenamiento): el cliente crea la tarea, recibe un `id` y hace *polling* con TanStack Query (`refetchInterval` mientras el estado sea `Validating`/`Generating` o `Queued`/`Training`). Si luego se agrega SSE o WebSocket, solo cambia el hook.
7. **Resiliencia:** reintentos con retroceso solo en peticiones de lectura (GET); nunca reintentar automáticamente una mutación.
8. **Sin servicios de terceros desde el navegador** salvo teselas de mapas y geocodificación (`PA-45`), que pasan por un único módulo (`lib/geocoding.ts`) para respetar las políticas de uso (atribución, límite de peticiones).

### Contrato con los servicios Python (FastAPI)

El backend se escribe en **Python 3.12 con FastAPI, Pydantic v2 y SQLAlchemy** (`ADR-004`). El frontend se apoya en lo que FastAPI da gratis, y por eso se acuerdan estas reglas con el backend:

| Tema | Acuerdo |
|------|---------|
| Contrato | Cada servicio expone `/openapi.json` (generado por FastAPI a partir de los esquemas Pydantic). Es la **única fuente de verdad** de los tipos del frontend. |
| Generación de tipos | `npm run api:generate` lee el OpenAPI de cada servicio y escribe en `src/api/generated/<servicio>.d.ts`. En el pipeline se regenera y se falla si hay diferencias sin confirmar (detecta cambios del backend que rompen el frontend). |
| Nombres de campos | El JSON viaja en `snake_case` (fundacional 5.9). `http.ts` lo convierte a `camelCase` en un solo punto (entrada y salida); la interfaz solo ve `camelCase`. |
| Estados y enumeraciones | Valores en inglés (`Active`, `Warning`, `Offline`, `Generating`…), idénticos a la especificación. Las etiquetas en español viven solo en `i18n/es.ts`. |
| Fechas | ISO 8601 con zona horaria, siempre en UTC (`timestamptz`). Solo `lib/datetime.ts` las convierte a `America/Bogota`. |
| Errores | Un manejador global en cada servicio devuelve *Problem Details* (RFC 9457), incluidos los errores de validación de Pydantic (que FastAPI devuelve por defecto como `422` con `detail: [{loc, msg, type}]`). Si algún servicio conserva ese formato, `errors.ts` lo traduce a errores por campo. |
| Paginación | Por cursor en series de tiempo, con la misma forma en todos los servicios (`items`, `next_cursor`). |
| Autenticación | Cookie de sesión emitida por el servicio de identidad y válida para todo `/api/v1` (mismo origen). Cada servicio valida la sesión con la misma dependencia de FastAPI (`401` sin sesión, `403` sin rol). |
| Cancelación | Las peticiones largas se cancelan con `AbortController`; el servicio debe soportar además la cancelación explícita de tareas (`RF-43`, `RNF-11`). |

**Desarrollo local:** el servidor de Vite hace *proxy* de `/api` hacia el Gateway local de `docker compose`. Las pruebas usan **MSW** para simular la API, de modo que el frontend avanza sin depender de que los servicios estén listos (útil mientras se definen los contratos).

---

## 6. Diseño, componentes y accesibilidad

### Tokens de estado (se definen una sola vez en `styles/tokens.css`)

| Grupo | Token → color |
|-------|---------------|
| Estación | `--status-active #10B981`, `--status-warning #D97706`, `--status-error #DC2626`, `--status-inactive #6B7280`, `--status-hidden #cccccc` |
| Sensor | `--sensor-ok #10B981`, `--sensor-warning #D97706`, `--sensor-offline #4B5563` |
| Archivo | `--file-validating #7C3AED`, `--file-generating #2563EB`, `--file-generated #10B981`, `--file-error #DC2626`, `--file-canceled #4B5563` |
| Alerta | `--alert-warning #D97706`, `--alert-critical #DC2626`, `--alert-informative #2563EB` |
| Entrenamiento | `--train-queued #7C3AED`, `--train-training #2563EB`, `--train-completed #10B981`, `--train-error #DC2626`, `--train-canceled #4B5563` |

`StatusBadge` (C-01) recibe `kind` (`station`, `sensor`, `file`, `alert`, `training`) y `status`, y **siempre muestra texto además del color** (`RNF-02`). Las etiquetas visibles (*Activa*, *Advertencia*, *Sin conexión*…) viven en `i18n/es.ts`.

### Correspondencia con los componentes de la especificación

| Componente | Ubicación |
|------------|-----------|
| `C-01` Indicador de estado | `components/status/StatusBadge.tsx` |
| `C-02` Resumen de estación | `components/data/StationSummary.tsx` |
| `C-03` Gráfico histórico | `components/charts/TimeSeriesChart.tsx` + filtros en la feature |
| `C-04` Tabla de histórico | `components/data/HistoryTable.tsx` |
| `C-05` Ventana de confirmación | `components/dialogs/ConfirmDialog.tsx` |
| `C-06` Verificación por contraseña | `components/dialogs/PasswordVerification.tsx` |
| `C-07` Formulario de contraseña nueva | `components/forms/NewPasswordForm.tsx` |
| `C-08` Tarjeta de alerta | `features/alerts/components/AlertCard.tsx` |
| `C-09` Barra lateral | `app/layout/Sidebar.tsx` |
| `C-10` Pie de página | `app/layout/Footer.tsx` |
| `C-11` Panel de resultados de entrenamiento | `features/analytics/components/TrainingResultsPanel.tsx` |
| `C-12` Visualización de credenciales | `components/credentials/CredentialsViewer.tsx` |

### Criterios transversales

- **Responsive** (`RNF-01`): enfoque *mobile-first*; la barra lateral se contrae en un botón de menú en celulares.
- **Accesibilidad** (`RNF-02`): regla `jsx-a11y` activa en ESLint; foco gestionado en los diálogos; gráficos con alternativa textual (resumen o tabla); contraste verificado en los colores de estado.
- **Lenguaje claro** (`RNF-12`): ningún texto escrito directamente en los componentes; todo sale de `i18n/es.ts`. Las vistas públicas evitan jerga técnica y muestran el aviso de que los datos son **indicativos** (`R-07`, `RG-06`).
- **Estados de cada vista:** todas las páginas implementan *cargando*, *vacío*, *error* y *sin datos para los filtros*, usando los componentes `Spinner`, `EmptyState` y `ErrorState`, tal como lo piden las vistas de la especificación.
- **Rendimiento:** carga diferida por ruta, *memoización* en gráficos, submuestreo (LTTB) de ECharts para series largas, imágenes y mapas diferidos.

---

## 7. Configuración, build y despliegue

| Tema | Decisión |
|------|----------|
| Variables de entorno | Solo las prefijadas `VITE_` (públicas por definición). **Nunca secretos** en el frontend. `.env.example` versionado, `.env` nunca. |
| Build | `npm run build` genera `dist/` estático (sin servidor de Node en producción). |
| Imagen | Dockerfile multi-etapa: etapa `build` (Node LTS) → etapa final con los estáticos servidos por el proxy (Caddy/Nginx). Imagen multiarquitectura si se usa ARM (`ADR-009`). |
| Entornos | `pruebas` (despliegue automático desde `develop`) y `produccion` (con aprobación manual), igual que el resto de la plataforma. |
| Caché | Archivos con *hash* en el nombre → caché larga; `index.html` sin caché. |
| Seguridad | Cabeceras (CSP, `X-Content-Type-Options`, `Referrer-Policy`) configuradas en el proxy; sin `dangerouslySetInnerHTML`; dependencias auditadas (`npm audit`) en el pipeline. |

### Scripts de `package.json`

```
dev            servidor de desarrollo con proxy a /api
build          tsc --noEmit + vite build
preview        sirve el build localmente
lint           eslint .
format         prettier --write .
format:check   prettier --check .
typecheck      tsc --noEmit
test           vitest run
test:watch     vitest
test:e2e       playwright test
api:generate   openapi-typescript <urls OpenAPI> -o src/api/generated/
```

### Pipeline (etapa de verificación, ver fundacional 5.6)

`eslint` → `prettier --check` → `tsc --noEmit` → `vitest` (cobertura) → `vite build`. Los flujos Playwright corren antes de cada Release.

---

## 8. Convenciones

| Aspecto | Norma |
|---------|-------|
| Archivos de componentes | `PascalCase.tsx`; un componente por archivo |
| Hooks | `useNombre.ts`; la lógica de datos fuera de los componentes de presentación |
| Utilidades | `camelCase.ts` |
| Pruebas | Junto al archivo: `StatusBadge.test.tsx` |
| Imports | Alias `@/`; sin rutas relativas que suban más de un nivel (`../../..`) |
| Exportaciones | `index.ts` por feature con su API pública; sin exportaciones por defecto salvo páginas con `lazy` |
| Idioma | Código en inglés; textos de interfaz, comentarios y commits en español (fundacional 5.1) |
| Commits | Conventional Commits con alcance `web` y `AB#<id>` (`feat(web): agregar mapa de estaciones`) |
| Tipos | Prohibido `any`; usar `unknown` y validar con Zod en los bordes (respuestas de la API que no vengan del cliente generado) |
| Componentes | Sin estilos en línea salvo valores dinámicos; colores solo desde tokens |

---

## 9. Plan de implementación sugerido

Alineado con las Features de `E4` y `E6` y el cronograma (`F4.1`–`F4.6`, `F6.1`–`F6.8`, `F7.4`–`F7.5`). El orden respeta la priorización: primero lo público.

| Orden | Alcance | Feature | Sprint objetivo |
|:-----:|---------|---------|-----------------|
| 1 | Andamiaje: Vite + TS + ESLint/Prettier + Vitest + tokens + MSW + Dockerfile + pipeline | `F5.1`, `F5.2` | 02 |
| 2 | Layout: `MainLayout`, `Sidebar` (versión visitante), `Footer`, 404, `i18n/es.ts`, `StatusBadge`, componentes `ui/` | `F4.1` | 02–03 |
| 3 | Capa `api/` (cliente HTTP, errores, un servicio de ejemplo) y un gráfico con datos simulados — **esqueleto funcional** | Objetivo del Sprint 02 | 02 |
| 4 | Mapa (V-02) | `F4.2` | 03 |
| 5 | Listado (V-03) y detalle (V-04) con gráficos y tablas | `F4.3`, `F4.4` | 04 |
| 6 | Exportación (V-05) con avance y cancelación | `F4.5` | 06 |
| 7 | Autenticación (V-01, V-10), guards, sidebar de administrador | `F6.1` | 05 |
| 8 | Gestión de estaciones: V-14, V-06, V-07, V-08, V-26, V-28, `CredentialsViewer` | `F6.2`, `F6.3` | 05–06 |
| 9 | Analítica: V-30, V-32 (y V-29 si hay capacidad) | `F7.4`, `F7.5` | 07 |
| 10 | Alertas, configuración, catálogo, formato MQTT, administradores y perfil | `F6.4`–`F6.6` | 08 |
| 11 | Pruebas de usabilidad, ajustes de accesibilidad y manual de usuario | `F2.5` | 08–09 |

---

## 10. Decisiones pendientes que afectan al frontend

| ID | Tema | Impacto |
|----|------|---------|
| (nuevo ADR) | **Microservicios vs. monolito modular** (reemplazaría a `ADR-016`) | Solo cambia la capa `api/` y el Gateway; también el costo de infraestructura (`R-01`) |
| `SPK-04` / `ADR-008` | Librería de gráficas | Solo `components/charts` |
| `SPK-07` / `ADR-012` / `PA-45` | Mapas y geocodificación | `components/map`, `LocationPicker`, `lib/geocoding.ts` |
| `PA-25` | Valores del intervalo de actualización | Opciones del selector en V-15 y `refetchInterval` |
| `PA-30` | Estado de una estación recién creada (¿"Sin datos"?) | Un estado más en `StatusBadge` y los tokens |
| `PA-36` | Datos de estaciones ocultas o eliminadas en filtros públicos | Filtros de V-03, V-04 y V-05 |
| `PA-46` | Límites de descargas públicas (¿captcha?) | Posible componente captcha en V-05 y manejo del error 429 |
| `PA-48` | Primer ingreso y cambio obligatorio de contraseña | Posible pantalla o redirección tras el primer login |
| `PA-52` / `PA-53` | Acceso a analítica y valores calibrados vs. originales | Rutas de analítica y selector de "valor original / calibrado" en gráficos |
| Contrato de los servicios | OpenAPI de cada servicio | Necesario para generar los tipos; mientras tanto, MSW con los esquemas de la especificación |

---

## 11. Criterios de aceptación de la infraestructura

La infraestructura del frontend se considera lista cuando:

1. `npm install && npm run dev` levanta la aplicación con la barra lateral, el pie de página y una ruta de ejemplo, y las respuestas de la API se simulan con MSW.
2. `npm run lint`, `typecheck`, `test` y `build` pasan en el pipeline de Azure.
3. El tema de tokens y `StatusBadge` están implementados y probados (texto + color).
4. La capa `api/` consume al menos un endpoint tipado y maneja errores *Problem Details*.
5. Existe la imagen Docker del frontend y se despliega en el entorno `pruebas`.
6. El `README` de `frontend/` explica cómo instalar, ejecutar, probar y generar los tipos de la API.

---

## 12. Riesgos que condicionan el frontend

Tomados de `riesgos_por_requisito.md` (`RQ-xx`). Solo se listan los que el frontend puede prevenir o mitigar; los del servidor se resuelven en el backend. Cada fila indica **cómo queda reflejado en esta estructura**.

| Riesgo | Qué hace el frontend | Dónde |
|--------|----------------------|-------|
| `RQ-01`, `RQ-22`, `RQ-29`, `RQ-78` (permisos solo en la interfaz) | Los *guards* y el renderizado condicional solo mejoran la experiencia; ante un `401`/`403` el cliente redirige a `/login`. Pruebas e2e: un visitante que abre cada ruta de administrador es rechazado. | `app/guards`, `e2e/` |
| `RQ-04`, `RQ-30`, `RQ-21` (abuso de funciones públicas, filtros por URL) | Manejo explícito del `429` con mensaje claro y tiempo de espera; *debounce* en filtros; validación de rango y campos en el formulario como ayuda (el límite real está en el servidor). Los parámetros de la URL nunca se asumen válidos. | `api/errors.ts`, `features/exports` |
| `RQ-06`, `RQ-07`, `RQ-48` (sesión) | Sin tokens en `localStorage`; cookie `HttpOnly`; al cerrar sesión o cambiar contraseña se limpia toda la caché de TanStack Query. | `features/auth`, `api/http.ts` |
| `RQ-12`, `RQ-13`, `RQ-14` (color como única señal, hover en celulares, marcadores solapados) | `StatusBadge` y marcadores con texto o ícono además del color; en pantallas táctiles el resumen del marcador se abre al tocar; agrupación de marcadores (*clustering*). | `components/status`, `components/map` |
| `RQ-16`, `RQ-65`, `RQ-02` (refresco excesivo) | `refetchInterval` con mínimo permitido, pausado cuando la pestaña está oculta; el contador de alertas usa el mismo intervalo. | `app/providers.tsx`, `useStations` |
| `RQ-18`, `RQ-26` (gráficos de 2 años) | El gráfico pide datos agregados según el rango, limita el número de series simultáneas y submuestrea; se mide con la prueba de carga de los Releases 02 y 04. | `components/charts`, `api/services/readings.ts` |
| `RQ-24`, `RQ-25` (datos desactualizados o en zona horaria equivocada) | Cada último valor muestra su fecha y hora y se marca como desactualizado pasado un umbral; conversión de zona horaria centralizada. | `components/data`, `lib/datetime.ts` |
| `RQ-27` (comparar sensores desalineados) | El modo comparación muestra un aviso cuando los sensores tienen frecuencias distintas o huecos. | `features/stations` |
| `RQ-34`, `RQ-32`, `RQ-33` (descargas sin sesión) | El `id` de la solicitud se guarda en el navegador (parámetro de URL o `sessionStorage`) para recuperar el avance; *Cancelar* llama al servicio, no solo oculta el botón. | `features/exports` |
| `RQ-38`, `RQ-68`, `RQ-72` (inundación de alertas) | Lista paginada; las informativas se distinguen visualmente y se pueden ocultar; filtros por defecto orientados a *Warning* y *Critical*. | `features/alerts` |
| `RQ-75` (alertas críticas sin notificación externa) | Contador siempre visible en la barra lateral y en el título de la pestaña (`(3) Alertas`). Si el director aprueba correo para críticas, no cambia el frontend. | `Sidebar.tsx` |
| `RQ-59`, `PA-30` (estación recién creada) | `StatusBadge` ya contempla un estado adicional *Sin datos* para cuando se defina. | `tokens.css`, `i18n/es.ts` |
| `RQ-61` (credenciales mostradas una sola vez) | `CredentialsViewer` no guarda las credenciales en la caché de consultas (`gcTime: 0`, sin persistencia), no las escribe en consola y ofrece *Copiar* por campo con el aviso visible. | `components/credentials` |
| `RQ-92`, `RQ-85`, `RQ-43` (acciones con efecto fuerte) | Los diálogos de regenerar credenciales, retirar sensor y eliminar explican el efecto antes de confirmar. | `components/dialogs` |
| `RQ-55`, `PA-48` (primer ingreso) | Se deja preparada la redirección a cambio de contraseña si el servicio marca que es obligatorio. | `features/auth` |
| `RQ-51` (último administrador) | El botón de eliminar cuenta explica por qué está deshabilitado, aunque el servidor lo vuelva a validar. | `features/admins` |
| `RQ-66`, `PA-49` (timeout y reintentos sin sentido con MQTT) | V-15 se construye sin esos campos hasta resolver `PA-49`. | `features/settings` |
| `RQ-69`, `RG-06`, `R-07` (datos indicativos) | Aviso fijo y comprensible en las vistas públicas y junto a cualquier valor calibrado. | `Footer.tsx`, `features/map`, `features/stations` |
| `RQ-82`, `RQ-19` (variables nuevas en el catálogo) | Filtros, columnas, umbrales y analítica se arman desde el catálogo; no hay listas de variables escritas en el código. | `features/sensors-catalog`, `lib/constants.ts` |
| `RQ-88`, `RQ-115`, `RQ-110` (funciones fuera del MVP) | **Banderas de funcionalidad** (`VITE_FEATURE_*`): V-27 editable, aplicar modelos a lecturas en vivo (`RF-314`) y modelos adicionales quedan desactivados. Las rutas y botones no aparecen hasta activarlas. | `lib/features.ts` |
| `RQ-103`, `RQ-104`, `RQ-109` (rigor estadístico de la analítica) | V-30 y V-31 muestran la división temporal usada, la cantidad de datos disponible, advertencias de datos insuficientes y un aviso de que correlación no implica causalidad. | `features/analytics` |
| `RQ-113`, `RQ-108` (modelo exportado inutilizable o irreproducible) | El detalle del modelo muestra todos sus metadatos (periodo, fuente, métricas, versión de librerías) antes de exportar. | `features/analytics` |

**Banderas de funcionalidad (MVP):** `lib/features.ts` lee variables `VITE_FEATURE_*` para activar lo clasificado como *Should* y *Could* en el documento fundacional (3.5) sin ramas ni código muerto: `ALERTS`, `SETTINGS`, `REFERENCE_SOURCES`, `MQTT_FORMAT_EDITOR`, `VARIABLE_ESTIMATION`, `DELETED_STATIONS`, `ACCOUNT_DELETION`. La barra lateral y el router las consultan.
