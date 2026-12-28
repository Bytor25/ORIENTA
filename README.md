# uco-environmental-station-monitoring-interface

Repositorio de una aplicación web full stack construida con **FastAPI** y
**Next.js** para la Universidad Católica de Oriente (UCO). El proyecto aplica
una arquitectura desacoplada, tipado fuerte y separación clara de
responsabilidades para facilitar el desarrollo, las pruebas y la incorporación
gradual de nuevas fuentes de datos.

**Repositorio:**  
[github.com/Bytor25/uco-environmental-station-monitoring-interface](https://github.com/Bytor25/uco-environmental-station-monitoring-interface)

> Estado actual: primera fase funcional con datos simulados. No requiere una
> base de datos ni credenciales de servicios externos.

## Contenido

- [Descripción del repositorio](#descripción-del-repositorio)
- [Contexto y justificación](#contexto-y-justificación)
- [Objetivos del proyecto](#objetivos-del-proyecto)
- [Alcance funcional](#alcance-funcional)
- [Estado inicial del proyecto](#estado-inicial-del-proyecto)
- [Arquitectura](#arquitectura)
- [Tecnologías](#tecnologías)
- [Estructura de directorios](#estructura-de-directorios)
- [Requisitos](#requisitos)
- [Instalación e inicio rápido](#instalación)
- [Variables de entorno](#variables-de-entorno)
- [Ejecución local](#ejecución-local)
- [API disponible](#api-disponible)
- [Pruebas y validaciones](#pruebas-y-validaciones)
- [Criterios de diseño](#criterios-de-diseño)
- [Cómo extender el proyecto](#cómo-extender-el-proyecto)
- [Solución de problemas](#solución-de-problemas)
- [Convenciones y contribución](#convenciones-y-contribución)
- [Resultados esperados](#resultados-esperados)
- [Hoja de ruta](#hoja-de-ruta)
- [Gestión del repositorio](#gestión-del-repositorio)
- [Limitaciones actuales](#limitaciones-actuales)

## Descripción del repositorio

Este repositorio contiene dos aplicaciones independientes que colaboran mediante
una API REST:

- `backend/`: obtiene, normaliza y procesa los datos, y expone un contrato HTTP
  estable.
- `frontend/`: consume exclusivamente la API del backend y presenta la
  información mediante una interfaz responsive.

Esta separación permite ejecutar, probar, desplegar y evolucionar cada
aplicación de manera independiente. El frontend no conoce el formato de
plataformas externas ni administra credenciales privadas.

## Contexto y justificación

El proyecto busca establecer una base de software institucional para centralizar
la consulta y presentación de información ambiental. Su propósito en esta etapa
no es resolver toda la infraestructura de captura, persistencia y análisis, sino
definir correctamente el núcleo de la aplicación y comprobar la comunicación
entre sus componentes.

La decisión de mantener frontend y backend separados responde a varias
necesidades:

- evitar que la interfaz dependa de un proveedor IoT específico;
- impedir la exposición de credenciales en el navegador;
- conservar un único lugar para normalizar y procesar información;
- permitir que la fuente de datos cambie sin reconstruir el frontend;
- facilitar pruebas automatizadas sin depender de dispositivos físicos;
- preparar el sistema para despliegues y ampliaciones posteriores.

Este repositorio funciona, por tanto, como la fuente principal del código, la
configuración de ejemplo, las decisiones técnicas y la documentación necesaria
para reproducir el entorno de desarrollo.

## Objetivos del proyecto

### Objetivo general

Diseñar e implementar una plataforma web modular que permita consultar,
procesar y visualizar información ambiental mediante una API propia, con una
arquitectura preparada para incorporar fuentes IoT reales en fases posteriores.

### Objetivos específicos

1. Definir una arquitectura full stack con límites claros entre presentación,
   lógica de aplicación y acceso a datos.
2. Construir una API REST versionada que entregue respuestas normalizadas y
   consistentes.
3. Implementar una interfaz web responsive para equipos de escritorio, tabletas
   y dispositivos móviles.
4. Desacoplar el sistema de ThingSpeak, Ubidots o cualquier otra plataforma
   concreta mediante un contrato de providers.
5. Disponer de datos simulados suficientes para desarrollar y validar el flujo
   completo sin depender de hardware.
6. Incorporar tipado, validación, manejo de errores y pruebas desde la primera
   fase.
7. Documentar la instalación, ejecución, extensión y mantenimiento del
   repositorio.
8. Preparar una base mantenible para futuras integraciones, persistencia,
   seguridad y despliegue.

## Alcance funcional

### Alcance de la fase inicial

La versión inicial debe permitir:

- ejecutar frontend y backend de forma local e independiente;
- seleccionar la fuente de datos desde variables de entorno;
- consultar recursos, lecturas recientes, históricos, indicadores y alertas;
- cambiar entre rangos históricos predefinidos;
- presentar indicadores, tarjetas, gráficas y tablas;
- responder adecuadamente cuando una solicitud falla o no contiene datos;
- consultar la especificación OpenAPI generada por FastAPI;
- comprobar mediante pruebas la lógica principal del backend;
- generar un build de producción válido del frontend.

### Alcance técnico

La solución inicial se concentra en la aplicación y su contrato interno. No
incluye todavía:

- conexión efectiva con dispositivos o servicios IoT;
- almacenamiento persistente;
- gestión de usuarios;
- autenticación o autorización;
- comunicación MQTT;
- infraestructura de nube;
- integración y despliegue continuos;
- telemetría y observabilidad de producción.

Estas exclusiones son deliberadas. Permiten validar primero la arquitectura y
reducen el riesgo de acoplar prematuramente el sistema a infraestructura aún no
definida.

## Estado inicial del proyecto

El repositorio cuenta actualmente con una primera implementación funcional.
Esta base no representa el producto final, pero sí establece el flujo completo
entre la fuente simulada, la API y la interfaz.

| Área | Estado inicial | Observaciones |
|---|---|---|
| Organización | Implementada | Frontend y backend separados dentro del mismo repositorio. |
| API REST | Implementada | Rutas versionadas bajo `/api/v1`. |
| Modelos de datos | Implementados | Esquemas Pydantic y tipos TypeScript equivalentes. |
| Fuente simulada | Implementada | Permite desarrollo local reproducible. |
| ThingSpeak | Estructura preparada | Sin solicitudes reales ni credenciales activas. |
| Ubidots | Estructura preparada | Sin solicitudes reales ni credenciales activas. |
| Interfaz web | Implementación inicial | Dashboard, consulta detallada y alertas. |
| Diseño responsive | Implementación inicial | Navegación adaptada a escritorio y móvil. |
| Pruebas backend | Incluidas | Cubren servicios y endpoints principales. |
| Build frontend | Configurado | Incluye validación estricta de TypeScript. |
| Base de datos | No incluida | Se definirá cuando exista una necesidad de persistencia. |
| Autenticación | No incluida | Se incorporará según los perfiles de usuario requeridos. |
| Despliegue | Pendiente | El repositorio está orientado inicialmente a desarrollo local. |

## Arquitectura

```text
Fuente de datos
      │
      ▼
Provider del backend
      │
      ▼
Servicios de aplicación
      │
      ▼
API REST FastAPI
      │
      ▼
Cliente API centralizado
      │
      ▼
Aplicación Next.js
```

El backend utiliza el patrón **Provider**. La fuente activa se selecciona
mediante configuración y debe implementar un contrato común. En la fase actual
se utiliza `MockProvider`; los límites para ThingSpeak y Ubidots están
preparados, pero deliberadamente no realizan conexiones reales.

El flujo interno del backend es:

```text
Router HTTP → Servicio → SensorDataProvider → Fuente configurada
```

El flujo interno del frontend es:

```text
Página → Componente → Servicio del frontend → API client → FastAPI
```

## Tecnologías

### Backend

- Python 3.12 o superior
- FastAPI
- Pydantic y Pydantic Settings
- Uvicorn
- HTTPX
- pytest y pytest-asyncio

### Frontend

- Node.js 20 o superior
- Next.js con App Router
- React
- TypeScript en modo estricto
- Tailwind CSS
- Apache ECharts
- Lucide React

## Estructura de directorios

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Routers y dependencias HTTP
│   │   ├── config/          # Configuración y variables de entorno
│   │   ├── core/            # Elementos transversales del backend
│   │   ├── providers/       # Adaptadores de fuentes de datos
│   │   ├── schemas/         # Modelos Pydantic y contratos de respuesta
│   │   ├── services/        # Lógica de aplicación
│   │   └── main.py          # Creación y configuración de FastAPI
│   ├── tests/               # Pruebas de servicios y endpoints
│   ├── .env.example
│   ├── requirements.txt
│   └── README.md
├── frontend/
│   ├── public/              # Recursos estáticos
│   ├── src/
│   │   ├── app/             # Rutas del App Router
│   │   ├── components/      # Componentes organizados por función
│   │   ├── lib/             # Utilidades compartidas
│   │   ├── services/        # Acceso centralizado a la API
│   │   └── types/           # Contratos TypeScript
│   ├── .env.example
│   ├── package.json
│   └── README.md
├── .gitignore
└── README.md
```

Los README ubicados dentro de `backend/` y `frontend/` contienen información
específica de cada aplicación.

## Requisitos

Antes de comenzar, instala:

- [Git](https://git-scm.com/)
- [Python 3.12+](https://www.python.org/downloads/)
- [Node.js 20+](https://nodejs.org/)
- npm, incluido con Node.js

Comprueba las versiones:

```bash
git --version
python --version
node --version
npm --version
```

En Windows, si `python` abre Microsoft Store, instala Python desde su sitio
oficial y habilita la opción **Add Python to PATH**.

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/Bytor25/uco-environmental-station-monitoring-interface.git
cd uco-environmental-station-monitoring-interface
```

### 2. Inicio rápido

Hay dos formas de levantar el proyecto; ambas son un solo comando y funcionan
igual en Windows, macOS y Linux.

#### Opción A: Docker (plataforma completa)

Requiere [Docker](https://www.docker.com/) con Compose. Levanta base de datos,
migraciones, API, ingesta MQTT, web y un bróker MQTT de desarrollo:

```bash
npm run docker:up
```

La primera vez crea `.env` y genera la contraseña de la base de datos. Después:

- Web: <http://localhost:3000>
- API y documentación: <http://localhost:8000/docs>

| Comando | Qué hace |
| --- | --- |
| `npm run docker:up` | Construye y levanta todo |
| `npm run docker:down` | Detiene los contenedores (conserva los datos; agregue `-- --volumes` para borrarlos) |
| `npm run docker:logs` | Sigue los registros |
| `npm run docker:admin -- "Nombre Apellido" correo@ejemplo.org` | Crea el primer administrador (pide la contraseña) |

#### Demo con datos (recomendado para ver la plataforma funcionando)

```bash
npm run demo
```

Levanta Docker, crea el administrador `admin@demo.local` (contraseña
`Demo-Admin-2026!`, **solo para pruebas locales**), registra tres estaciones en
Rionegro (`est-001` a `est-003`) y deja el simulador publicando datos cada 10 s.
Es repetible: lo que ya existe se conserva. `Ctrl+C` detiene el simulador; los
contenedores siguen hasta `npm run docker:down`.

#### Opción B: local, sin Docker

Requiere Python 3.12+ y Node.js 20+. Usa datos simulados y no necesita base de datos:

```bash
npm run setup   # una sola vez: venv, dependencias y archivos .env
npm run dev     # frontend (:3000) y backend (:8000) con recarga automática
```

`npm run setup` crea `backend/.env` y `frontend/.env.local` si no existen, el
entorno virtual `backend/.venv` e instala las dependencias de ambos lados.

## Variables de entorno

Los archivos `.env` y `.env.local` no deben agregarse al control de versiones.
Los archivos `.env.example` documentan las claves permitidas sin incluir
secretos.

### Backend: `backend/.env`

```env
DATA_PROVIDER=mock
CORS_ORIGINS=http://localhost:3000

THINGSPEAK_CHANNEL_ID=
THINGSPEAK_READ_API_KEY=

UBIDOTS_TOKEN=
UBIDOTS_DEVICE_LABEL=
```

| Variable | Obligatoria | Descripción |
|---|---:|---|
| `DATA_PROVIDER` | Sí | Provider activo. En esta fase debe ser `mock`. |
| `CORS_ORIGINS` | Sí | Orígenes autorizados, separados por comas. |
| `THINGSPEAK_CHANNEL_ID` | No | Identificador reservado para una integración futura. |
| `THINGSPEAK_READ_API_KEY` | No | Credencial futura; nunca debe enviarse al frontend. |
| `UBIDOTS_TOKEN` | No | Token reservado para una integración futura. |
| `UBIDOTS_DEVICE_LABEL` | No | Identificador reservado para una integración futura. |

### Frontend: `frontend/.env.local`

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

| Variable | Obligatoria | Descripción |
|---|---:|---|
| `NEXT_PUBLIC_API_URL` | Sí | URL base pública de la API FastAPI. |

Las variables con el prefijo `NEXT_PUBLIC_` son visibles en el navegador. No
coloques tokens, claves privadas ni credenciales en ellas.

## Ejecución local

Con Docker, use `npm run docker:up` (ver [Inicio rápido](#2-inicio-rápido)).

Sin Docker, desde la raíz del proyecto:

```bash
npm run dev       # desarrollo, con recarga automática
```

Para modo de producción, compile primero el frontend:

```bash
npm run build
npm run start
```

Ambos comandos usan `frontend/node_modules` y `backend/.venv` (creados por
`npm run setup`). Presione `Ctrl+C` para detener los dos servicios.

### Ejecutar cada servicio por separado

Si prefiere dos terminales, active el entorno virtual y, desde `backend/`:

```bash
uvicorn app.main:app --reload
```

y desde `frontend/`:

```bash
npm run dev
```

## API disponible

Todos los recursos funcionales están versionados bajo `/api/v1`.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Comprueba el estado del backend y el provider activo. |
| `GET` | `/api/v1/stations` | Lista los recursos disponibles. |
| `GET` | `/api/v1/stations/{id}` | Obtiene un recurso por identificador. |
| `GET` | `/api/v1/stations/{id}/latest` | Obtiene su lectura más reciente. |
| `GET` | `/api/v1/stations/{id}/measurements` | Consulta el histórico normalizado. |
| `GET` | `/api/v1/dashboard/summary` | Obtiene indicadores agregados. |
| `GET` | `/api/v1/alerts` | Obtiene los eventos simulados. |

El endpoint histórico acepta:

```text
?range=24h
?range=7d
?range=30d
```

La especificación detallada y los esquemas pueden consultarse en Swagger UI
cuando el backend está en ejecución.

## Pruebas y validaciones

### Backend

Con el entorno virtual activo:

```bash
cd backend
pytest
```

Para una salida más detallada:

```bash
pytest -v
```

Las pruebas cubren:

- comportamiento reproducible del provider simulado;
- validación de rangos;
- cálculo de estadísticas;
- respuestas correctas de los endpoints;
- recursos inexistentes y solicitudes inválidas.

### Frontend

```bash
cd frontend
npm run typecheck
npm run build
```

- `typecheck` ejecuta TypeScript sin generar archivos.
- `build` crea y valida el bundle de producción.

Para iniciar el bundle ya generado:

```bash
npm run start
```

## Criterios de diseño

### Contrato estable

Los modelos de `backend/app/schemas/` constituyen el contrato público. La
estructura entregada al frontend no depende del formato original de una
plataforma externa.

### Acceso centralizado a la API

El frontend concentra las solicitudes HTTP en:

```text
frontend/src/services/
├── api-client.ts
├── alerts-service.ts
├── measurements-service.ts
└── stations-service.ts
```

Los componentes visuales no deben contener URLs del backend ni llamadas
dispersas a proveedores externos.

### Separación de responsabilidades

- Los routers traducen HTTP a operaciones de aplicación.
- Los servicios contienen lógica y coordinación.
- Los providers aíslan fuentes externas.
- Los schemas validan entradas y salidas.
- Los componentes presentan información.
- Los servicios del frontend gestionan comunicación remota.

### Configuración externa

Las diferencias entre entornos se controlan mediante variables, no mediante
cambios en el código fuente.

## Cómo extender el proyecto

### Agregar un nuevo endpoint

1. Define o reutiliza un esquema Pydantic.
2. Implementa la operación en la capa de servicios.
3. Agrega el router correspondiente bajo `app/api/v1/`.
4. Registra el router si se trata de un módulo nuevo.
5. Incorpora pruebas de éxito, validación y error.
6. Añade el tipo y servicio equivalente en el frontend si será consumido allí.

### Agregar un nuevo provider

1. Crea una clase en `backend/app/providers/`.
2. Implementa `SensorDataProvider`.
3. Normaliza todos los resultados a los schemas internos.
4. Registra la implementación en `providers/factory.py`.
5. Añade sus variables a `.env.example`.
6. Escribe pruebas sin depender de una conexión externa real.

### Agregar una página del frontend

1. Crea la ruta en `frontend/src/app/`.
2. Reutiliza componentes y tipos existentes.
3. Agrega un servicio centralizado si necesita un recurso nuevo.
4. Implementa estados de carga, error y ausencia de datos.
5. Verifica la vista en resoluciones móviles y de escritorio.
6. Ejecuta `npm run typecheck` y `npm run build`.

### Ampliar los modelos

Los cambios deben comenzar en el contrato del backend. Después se actualizan los
tipos TypeScript, la capa de servicios y, finalmente, la presentación. Esto
reduce inconsistencias entre aplicaciones.

## Solución de problemas

### El frontend no puede conectarse al backend

Comprueba:

1. que FastAPI esté ejecutándose en el puerto `8000`;
2. que `NEXT_PUBLIC_API_URL` termine en `/api/v1`;
3. que el origen del frontend figure en `CORS_ORIGINS`;
4. que hayas reiniciado Next.js después de cambiar `.env.local`.

### Error de CORS

Configura el origen exacto del frontend:

```env
CORS_ORIGINS=http://localhost:3000
```

Para varios orígenes:

```env
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### `python` abre Microsoft Store en Windows

Instala Python desde `python.org`, habilita su incorporación a `PATH` y desactiva
los alias de ejecución de aplicaciones para `python.exe` si continúan
interfiriendo.

### El puerto ya está ocupado

Backend en otro puerto:

```bash
uvicorn app.main:app --reload --port 8001
```

Después actualiza:

```env
NEXT_PUBLIC_API_URL=http://localhost:8001/api/v1
```

Frontend en otro puerto:

```bash
npm run dev -- --port 3001
```

También debes autorizar ese origen en `CORS_ORIGINS`.

## Convenciones y contribución

Antes de enviar cambios:

1. crea una rama descriptiva;
2. evita incluir credenciales, `.env`, entornos virtuales o `node_modules`;
3. mantén la lógica fuera de los routers y componentes visuales;
4. conserva el tipado estricto;
5. agrega o actualiza pruebas;
6. ejecuta las validaciones de backend y frontend;
7. actualiza la documentación cuando cambien comandos, contratos o variables.

Ejemplo de flujo:

```bash
git checkout -b feature/nombre-del-cambio
git add .
git commit -m "feat: descripción breve del cambio"
git push origin feature/nombre-del-cambio
```

Prefijos de commit sugeridos:

- `feat`: funcionalidad nueva;
- `fix`: corrección;
- `refactor`: cambio interno sin alterar comportamiento;
- `test`: pruebas;
- `docs`: documentación;
- `chore`: configuración o mantenimiento.

## Resultados esperados

Al completar la primera etapa de consolidación, el repositorio debe ofrecer:

1. una estructura comprensible para nuevos integrantes del proyecto;
2. una instalación local reproducible a partir de los archivos versionados;
3. una API documentada cuyo contrato no dependa de la fuente externa;
4. una interfaz que consuma únicamente dicha API;
5. datos de desarrollo suficientes para probar todos los estados relevantes;
6. validación automática de modelos, parámetros y respuestas;
7. cobertura básica de las operaciones principales;
8. instrucciones claras para incorporar nuevos recursos y providers;
9. ausencia de credenciales o información sensible en Git;
10. una base técnica apta para iniciar la integración real sin reestructurar el
    sistema completo.

El resultado esperado a mediano plazo es convertir esta base en una solución
institucional desplegable, con persistencia, seguridad, integración IoT real y
procesos operativos definidos.

## Hoja de ruta

La hoja de ruta propuesta es orientativa y debe ajustarse de acuerdo con las
decisiones académicas, técnicas y operativas del proyecto.

### Fase 1 — Base de software

- arquitectura separada para frontend y backend;
- provider simulado;
- contrato REST normalizado;
- interfaz responsive inicial;
- pruebas principales;
- documentación del entorno.

**Estado:** implementada como versión inicial y sujeta a revisión.

### Fase 2 — Integración IoT

- definir el mapeo entre variables externas y modelos internos;
- implementar autenticación segura del backend con el proveedor elegido;
- incorporar manejo de límites, timeouts, reintentos y respuestas inválidas;
- probar la integración con datos reales;
- documentar la configuración sin versionar secretos.

**Estado:** pendiente.

### Fase 3 — Persistencia y calidad de datos

- evaluar la necesidad y tecnología de base de datos;
- almacenar información histórica cuando el caso de uso lo requiera;
- definir reglas de calidad, valores ausentes y datos atípicos;
- introducir migraciones y políticas de retención;
- ampliar las pruebas de integración.

**Estado:** pendiente de definición.

### Fase 4 — Seguridad y gestión de usuarios

- identificar perfiles y permisos;
- incorporar autenticación y autorización;
- proteger operaciones administrativas;
- definir trazabilidad y auditoría;
- revisar CORS, secretos y encabezados de seguridad para producción.

**Estado:** pendiente de requisitos funcionales.

### Fase 5 — Despliegue y operación

- definir ambientes de desarrollo, pruebas y producción;
- contenerizar las aplicaciones si resulta conveniente;
- incorporar integración y despliegue continuos;
- configurar dominio, HTTPS y variables seguras;
- añadir logs estructurados, métricas, alertas técnicas y copias de seguridad.

**Estado:** pendiente.

### Fase 6 — Evolución funcional

- ampliar análisis e indicadores;
- incorporar exportación y generación de informes;
- evaluar notificaciones;
- mejorar accesibilidad y experiencia de usuario;
- optimizar consultas y visualización de grandes volúmenes de información.

**Estado:** futuro.

## Gestión del repositorio

### Repositorio oficial

- **Nombre:** `uco-environmental-station-monitoring-interface`
- **Organización o propietario:** `Bytor25`
- **URL:** <https://github.com/Bytor25/uco-environmental-station-monitoring-interface>
- **Estrategia:** un único repositorio para las aplicaciones frontend y backend.

### Ramas

Se recomienda mantener:

- `main`: versión estable e integrable;
- `develop`: integración de trabajo en curso, si el tamaño del equipo lo
  justifica;
- `feature/<nombre>`: funcionalidad nueva;
- `fix/<nombre>`: corrección;
- `docs/<nombre>`: documentación;
- `refactor/<nombre>`: mejoras internas.

Para equipos pequeños puede omitirse `develop` y abrir pull requests
directamente hacia `main`, siempre que las validaciones sean obligatorias.

### Pull requests

Cada pull request debería:

- explicar el problema y la solución propuesta;
- mantener un alcance reducido y revisable;
- indicar cómo se verificó el cambio;
- incluir capturas cuando modifique la interfaz;
- agregar pruebas cuando cambie comportamiento;
- actualizar documentación y ejemplos de entorno cuando corresponda;
- evitar archivos generados, dependencias instaladas y secretos.

### Protección y calidad

Para GitHub se recomienda configurar:

- protección de la rama `main`;
- al menos una revisión antes de integrar;
- bloqueo de pushes directos si existe un equipo de trabajo;
- validación automática de pruebas y build;
- análisis de dependencias;
- detección de secretos;
- plantillas para issues y pull requests;
- etiquetas para clasificar errores, mejoras y documentación.

### Versionamiento

Mientras el proyecto permanezca en desarrollo inicial puede utilizar versiones
`0.x.y`. Cuando se estabilice el contrato público se recomienda adoptar
[Versionado Semántico](https://semver.org/lang/es/):

```text
MAJOR.MINOR.PATCH
```

- `MAJOR`: cambios incompatibles;
- `MINOR`: funcionalidades compatibles;
- `PATCH`: correcciones compatibles.

Las versiones publicables deberían acompañarse de una etiqueta Git y notas de
versión con cambios, requisitos de migración y limitaciones conocidas.

### Documentación como parte del código

Este README presenta la visión general. Los documentos específicos de
`backend/` y `frontend/` describen sus comandos y responsabilidades particulares.
Toda modificación de arquitectura, variables de entorno, rutas o proceso de
instalación debe actualizar la documentación en el mismo pull request.

## Limitaciones actuales

- Los datos son simulados y no demuestran todavía el comportamiento de una
  integración bajo condiciones reales de red.
- No hay persistencia propia; al reiniciar el proceso no existe estado almacenado.
- Los providers externos son contratos pendientes de implementación.
- No existen usuarios, permisos ni protección de rutas.
- El manejo de errores cubre el nivel inicial, pero deberá ampliarse para
  servicios externos, reintentos y observabilidad.
- No se ha definido una estrategia oficial de despliegue.
- Los umbrales y reglas de negocio actuales son demostrativos.
- Las pruebas iniciales deben crecer junto con cada integración.

Estas limitaciones deben considerarse al evaluar la versión actual. La
aplicación constituye una base funcional de desarrollo, no un sistema listo para
operación productiva.
