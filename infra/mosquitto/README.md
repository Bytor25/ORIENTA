# Mosquitto con *dynamic security* (producción y pruebas con el bróker propio)

**Estado: ejemplo sin probar.** No hay Mosquitto ni Docker en el entorno donde se escribió; la integración (`backend/app/stations/dynsec.py`) se probó con un transporte falso. **Hay que ejecutar esta guía en un servidor real como parte de `SPK-02`** y corregir lo que difiera según la versión instalada.

## Qué se necesita

| Pieza | Para qué |
|-------|----------|
| Mosquitto 2.x con el plugin `mosquitto_dynamic_security` | Crear, regenerar y revocar el usuario de cada estación desde la plataforma (`RN-28`) |
| TLS en el puerto 8883 | `RNF-09` |
| Un usuario **administrador del plugin** | Lo usa la API para enviar los comandos |
| Un usuario **de la ingesta** | Se suscribe a las lecturas de todas las estaciones |
| Sin acceso anónimo y con permisos por defecto en *denegar* | Cada estación solo puede lo que su rol le concede |

## Configuración de ejemplo (`mosquitto.conf`)

```conf
# TLS
listener 8883
cafile   /mosquitto/certs/ca.pem
certfile /mosquitto/certs/servidor.pem
keyfile  /mosquitto/certs/servidor.key
tls_version tlsv1.2

# Sin usuarios anónimos
allow_anonymous false

# Plugin de seguridad dinámica (la ruta depende de la instalación)
plugin /usr/lib/mosquitto_dynamic_security.so
plugin_opt_config_file /mosquitto/data/dynamic-security.json

persistence true
persistence_location /mosquitto/data/
```

## Inicialización (una sola vez)

```bash
# Crea el archivo con un administrador del plugin (pide la contraseña)
mosquitto_ctrl dynsec init /mosquitto/data/dynamic-security.json admin-dynsec

# Permisos por defecto: denegar (cada rol concede lo suyo)
mosquitto_ctrl -u admin-dynsec -P '...' dynsec setDefaultACLAccess publishClientToBroker deny
mosquitto_ctrl -u admin-dynsec -P '...' dynsec setDefaultACLAccess publishBrokerToClient deny
mosquitto_ctrl -u admin-dynsec -P '...' dynsec setDefaultACLAccess subscribe deny
mosquitto_ctrl -u admin-dynsec -P '...' dynsec setDefaultACLAccess unsubscribe deny

# Usuario y rol de la ingesta: solo se suscribe a las lecturas de las estaciones
mosquitto_ctrl -u admin-dynsec -P '...' dynsec createRole ingesta
mosquitto_ctrl -u admin-dynsec -P '...' dynsec addRoleACL ingesta subscribeLiteral 'idi-fr-05/v1/stations/+/readings' allow
mosquitto_ctrl -u admin-dynsec -P '...' dynsec createClient ingesta
mosquitto_ctrl -u admin-dynsec -P '...' dynsec addClientRole ingesta ingesta
```

> El administrador del plugin **también** necesita permiso para publicar en `$CONTROL/dynamic-security/#`; `dynsec init` ya se lo concede. Es la cuenta de `BROKER_ADMIN_USERNAME`.

## Configuración de la plataforma

En `backend/.env` (ver `backend/.env.example`):

```
BROKER_ADMIN=dynsec
BROKER_ADMIN_HOST=...
BROKER_ADMIN_PORT=8883
BROKER_ADMIN_USERNAME=admin-dynsec
BROKER_ADMIN_PASSWORD=...
BROKER_ADMIN_USE_TLS=true
BROKER_ADMIN_CA_FILE=/ruta/ca.pem
BROKER_DYNSEC_PUBLISH_ACL=publishClientSend   # o publishClientToBroker, según la versión

MQTT_HOST=...        # la ingesta: usuario "ingesta" creado arriba
MQTT_USERNAME=ingesta
MQTT_PASSWORD=...
```

## Qué verificar en `SPK-02`

1. **Tipo de ACL de publicación:** `publishClientSend` (Mosquitto 2.0) o `publishClientToBroker` (versiones nuevas). Si el comando `addRoleACL` falla con el valor por defecto, cambiar `BROKER_DYNSEC_PUBLISH_ACL`. Los comandos de `setDefaultACLAccess` de arriba usan el nombre nuevo; con 2.0 el tipo es `publishClientSend`.
2. **Crear una estación** desde la API y comprobar que se crean el cliente `est-001`, el rol `station-est-001` y sus dos ACL, y que **solo** puede publicar en su tópico (intentar publicar en otro debe fallar).
3. **Regenerar credenciales:** con la estación conectada, confirmar que la contraseña anterior deja de servir **de inmediato** y la conexión abierta se cierra (la implementación deshabilita y vuelve a habilitar al cliente porque no se sabe si `setClientPassword` la cierra).
4. **Deshabilitar** una estación (`disableClient`): su conexión debe caer y no poder reconectar; **habilitar** debe permitirlo otra vez.
5. **Eliminar** una estación: se borran el cliente y el rol.
6. **Respuestas del plugin:** que los mensajes de error de "no existe" contengan `not found` o `does not exist` (la limpieza los tolera).
7. **Desconexión entre la API y el bróker** (`PA-49`).
