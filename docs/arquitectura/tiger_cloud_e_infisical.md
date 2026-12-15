# Tiger Cloud (base de datos) e Infisical (gestor de secretos)

Investigación del 2026-12-14 para implementar la base de datos y el gestor de secretos.
Los precios y límites se leyeron en las páginas oficiales
([Tiger Data](https://www.tigerdata.com/pricing), [Infisical](https://infisical.com/pricing)).
Ninguna de las dos muestra fecha: **vuelvan a mirar los precios el día que vayan a pagar**.
Lo que no se pudo confirmar está marcado como **sin verificar**.

---

## 1. Tiger Cloud

### Cómo funciona

PostgreSQL con TimescaleDB administrado, en AWS, por los creadores de TimescaleDB. Se crea un
*servicio* (una base con su propio host, puerto y credenciales) y se conecta con una cadena
`postgres://…?sslmode=require`. Es la misma base que ya usamos en Docker, sin administrar el servidor.

### Cómo configurarlo

1. Crear el servicio en la consola: plan, región y tamaño.
2. Copiar la cadena de conexión. Se muestra **una sola vez**, con la contraseña. Va en `DATABASE_URL`,
   nunca en el repositorio ni en el chat.
3. Cargar en Infisical (o en `backend/.env`) `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` y
   `DB_PASSWORD`, tomados de esa cadena, y ejecutar `alembic upgrade head` desde `backend/`.
4. Dejar `sslmode=require` (valor por defecto). `verify-full` es más estricto y exige descargar el
   certificado de la CA.
5. Crear un usuario con menos privilegios para la API y dejar el principal solo para migraciones.

### Qué necesita para funcionar

- Salida a internet con TLS desde `api`, `ingestion` y `migrate`. El contenedor `db` local ya no haría falta.
- Un lugar seguro para los datos de conexión (Infisical, ver más abajo).
- `DB_SSLMODE` funciona con nuestro controlador (psycopg 3): se probó contra un servidor local, que
  rechazó `require` por no tener TLS. **Falta probarlo contra Tiger.**

### Ventajas

- Respaldos automáticos y recuperación a un punto en el tiempo, sin configurar nada.
- Réplica de alta disponibilidad en los planes.
- TimescaleDB completo (compresión y agregados continuos), que es lo que justificó el ADR-0006.
- Sin administración del servidor.

### Desventajas

- Se paga por hora de cómputo aunque no se use.
- La prueba dura 30 días. Pasada sin método de pago, "podemos eliminar sus datos".
- La base queda fuera del computador: hace falta internet y hay más latencia que con Docker local.
- Contradice el ADR-0006 ("autoalojado"): hay que actualizarlo.

### Precios

| Plan | Cómputo desde | Respaldos y recuperación | Límite por servicio |
|------|---------------|--------------------------|---------------------|
| Performance | **$30 al mes** | 3 días | 8 CPU, 32 GB, 16 TB |
| Scale | **$36 al mes** | 14 días | 32 CPU, 128 GB |
| Enterprise | A convenir | 14 días (ampliable a 180) | 64 CPU |

- **Almacenamiento:** la página no muestra cifra para el modo estándar. Un sitio de terceros lo da en
  unos $0,18 por GB al mes (**sin verificar**). El modo *Fluid* (vista previa pública) lista
  $0,16 por GiB al mes, con cómputo desde $39.
- **Fluid** solo está en AWS `us-east-1` y, mientras sea vista previa, no tiene SLA.
- **Prueba:** 30 días sin tarjeta. La página de precios habla del plan Performance; la documentación,
  de un crédito de $1000 en Performance o Scale. Se contradicen: **confirmarlo al crear la cuenta**.
- **Servicios gratuitos:** la documentación dice "Two free services are included for all plans".
  No quedó claro qué incluyen (**por verificar**).
- No aparecen en esas páginas la frecuencia de los respaldos ni la lista de regiones.

### Respaldo si algo falla

- La opción inmediata es la que ya tenemos: TimescaleDB en Docker. Basta cambiar los `DB_*`
  (con `DB_SSLMODE=disable`). Los datos no se trasladan solos: hay que restaurar una copia.
- Hacer `pg_dump` periódico de Tiger a un archivo propio.
- Otros PostgreSQL administrados normalmente no ofrecen la edición completa de TimescaleDB (**sin
  verificar**); es la razón por la que el ADR-0006 eligió autoalojar.

### Otra información importante

- Se cobran todos los servicios activos aunque nadie los use: pausar o eliminar el de pruebas.
- Hay que decidir **quién paga** antes del día 30, o los datos pueden borrarse.
- Con muchos datos de sensores, el costo crece sobre todo por almacenamiento; la compresión ayuda mucho.

---

## 2. Infisical

### Cómo funciona

Bóveda cifrada de secretos organizada en **proyectos** y **ambientes** (desarrollo, pruebas,
producción). Las aplicaciones no leen un `.env`: se identifican con una **identidad de máquina**
(*Universal Auth*: Client ID y Client Secret) y piden los secretos por API o con la CLI. Los secretos
dejan de estar en archivos y en el repositorio.

### Cómo configurarlo

El proyecto y los ambientes se crean en la consola.

1. Crear el proyecto y los ambientes.
2. Cargar los secretos (contraseña de la base, contraseña de aplicación de Gmail, claves MQTT…).
3. En *Access Control → Machine Identities → Create*, crear una identidad por servicio.
   Universal Auth viene activado.
4. Añadir la identidad al proyecto con un rol que limite a qué secretos accede.
5. En la identidad, *Add Client Secret*. El TTL por defecto es `0` (no caduca).
6. Poner en `backend/.env` (o en el entorno del servidor) solo lo necesario para entrar:

   ```
   INFISICAL_CLIENT_ID=
   INFISICAL_CLIENT_SECRET=
   INFISICAL_PROJECT_ID=      # Project Settings -> Project ID
   INFISICAL_ENVIRONMENT=dev  # slug del ambiente
   INFISICAL_HOST=https://app.infisical.com   # región EU: https://eu.infisical.com
   ```

### Qué necesita para funcionar

- Internet desde cada servicio, o una instancia propia si se autoaloja.
- El Client ID y el Client Secret tienen que vivir **en algún sitio** (el problema del «primer
  secreto»): seguirán en variables de entorno del servidor. Infisical protege el resto, no ese par.
- El backend no usa el SDK ni la CLI: llama a la API REST con `httpx` (`app/config/infisical.py`).
  Lee una vez al arrancar, así que no hay token que renovar.
- Si se **autoaloja**: PostgreSQL y Redis, 2 CPU, 4 GB de RAM y 20 GB de disco como mínimo. Respaldar
  `ENCRYPTION_KEY`: sin ella no se descifra nada.

### Ventajas

- Un único lugar para rotar y revocar secretos, con auditoría.
- Ambientes separados: el plan gratuito incluye 3 (desarrollo, pruebas y producción).
- Núcleo de código abierto (MIT): se puede autoalojar.
- Autenticación en dos pasos en todos los planes.

### Desventajas

- El plan gratuito cuenta **personas y máquinas** como identidades: solo 5. Con dos integrantes, la
  API, la ingesta y el CI ya se llega al tope.
- Gratis no incluye historial de versiones ni recuperación de secretos ni retención de auditoría.
- Restringir por IP desde dónde se usan las credenciales es de pago (Pro).
- Si Infisical no responde, los servicios nuevos no arrancan, salvo que cacheen los secretos.

### Precios

| Plan | Por identidad al mes | Incluye |
|------|----------------------|---------|
| Free | **$0** | 5 identidades, proyectos ilimitados, 3 ambientes, 10 sincronizaciones |
| Pro | **$20 anual / $23 mensual** | Versiones y recuperación, SSO, auditoría de 30 días, restricción por IP, 30 días de prueba |
| Advanced | $40 anual / $46 mensual | Rotación completa, secretos dinámicos, auditoría de 90 días |
| Enterprise | A convenir | SLA de 99,99 %, SCIM, LDAP |

La página de precios no publica límites de peticiones.

### Respaldo si algo falla

- **Plan B inmediato:** borrar `INFISICAL_CLIENT_ID` y poner los `DB_*` en `.env`. No es
  automático: si Infisical está configurado y falla, la aplicación no arranca, para no escribir en
  una base equivocada.
- **Autoalojar Infisical** con Docker Compose (PostgreSQL más Redis) para no depender de su nube ni del
  límite de identidades.
- Otras alternativas (secretos del CI de Azure DevOps, gestor de la nube que se use) **no se investigaron**.

### Otra información importante

- Todo secreto que ya se filtró (claves de WiFi y ThingSpeak, `B-01`) debe **rotarse**, no solo moverse
  a la bóveda.
- Empezar con **una identidad por entorno**, no una por persona, para no gastar las 5 gratuitas.

---

## 3. Cómo funciona en el proyecto

El backend arma la configuración al arrancar. Para cada ajuste gana la primera fuente que lo tenga:

1. Secretos de Infisical (si hay `INFISICAL_CLIENT_ID`). El nombre del secreto es el de la variable.
2. Variables de entorno.
3. `backend/.env`.

Si hay `DB_HOST`, la conexión se arma con los `DB_*` y se ignora `DATABASE_URL`. La contraseña puede
llevar cualquier carácter.

| Secreto | Ejemplo | Notas |
|---------|---------|-------|
| `DB_HOST` | el host del servicio | |
| `DB_PORT` | `5432` | Tiger usa uno propio de cada servicio |
| `DB_NAME` | `tsdb` | |
| `DB_USER` | `tsdbadmin` | |
| `DB_PASSWORD` | | |
| `DB_SSLMODE` | `require` | por defecto |

**Cambiar de base de datos:** editar esos secretos, correr `alembic upgrade head` contra la nueva y
reiniciar la API y la ingesta. Sirve para cualquier **PostgreSQL**; otro motor (MySQL, SQL Server)
exigiría cambiar código. Sin la extensión TimescaleDB, las migraciones fallan.

**Aiven (previsto para producción):** ofrece TimescaleDB, pero sus páginas no dicen qué edición
([extensiones](https://aiven.io/docs/products/postgresql/reference/list-of-extensions)). Si es la
Apache, las migraciones crean las hypertables y **omiten la compresión y los agregados continuos**:
la base ocupará más y habrá que revisar el almacenamiento y los gráficos largos (`RNF-04`). Se
comprueba con `SHOW timescaledb.license;`.

**Probar la conexión** (desde `backend/`; no deja nada escrito):

```bash
python -m app.db.check_connection
```

**Con Docker Compose:** las variables van en el `.env` de la raíz. `DB_HOST` gana sobre la base local
del compose, aunque el contenedor `db` se sigue levantando.

### Estado de las pruebas (2026-12-14)

- Migraciones `0001` a `0009` y prueba de conexión: correctas en TimescaleDB 2.32.1 local.
- Lectura de Infisical: probada solo con respuestas simuladas.
- **Falta:** probar con la cuenta real de Infisical y con el servicio de Tiger.
- `alembic check` contra PostgreSQL señala diferencias entre migraciones y modelo: el tipo de
  `descarga.filtros` y los índices que TimescaleDB crea en `lectura` y `recepcion`.

**Regla:** ninguna contraseña, cadena de conexión ni Client Secret se pega en el chat ni se sube a Git.
