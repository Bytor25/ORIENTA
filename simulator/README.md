# Simulador de estaciones IDI-FR-05

Publica por MQTT, con el **mismo contrato que las estaciones reales** ([`docs/arquitectura/contrato_mqtt.md`](../docs/arquitectura/contrato_mqtt.md) y [`contracts/mqtt/`](../contracts/mqtt/)), para desarrollar y probar la plataforma sin hardware (`S-03`). Cubre las historias HU-2.1.3 (simulador) y HU-2.1.4 (escenarios de fallo).

> Los valores son de **simulación**: recorridos aleatorios alrededor de valores típicos, dentro de los límites de `idi_simulator/catalog.py`. Esos límites no son el catálogo oficial de la plataforma ni sus rangos físicos (hojas técnicas, `PA-04`).

## Instalación

Desde la raíz del repositorio (Python 3.12 o superior):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r simulator/requirements-dev.txt
```

## Uso

Siempre desde la carpeta `simulator/`.

```powershell
cd simulator

# 1. Sin bróker: imprime los mensajes (útil para ver el formato)
python -m idi_simulator --dry-run --stations 5 --ticks 2 --interval 0 --seed 1

# 2. Contra un bróker local sin autenticación (solo desarrollo): 5 estaciones, un mensaje cada 30 s
python -m idi_simulator --host localhost --port 1883

# 3. Contra un bróker con TLS y credenciales por estación
python -m idi_simulator --host broker.ejemplo --port 8883 --tls --cafile ca.pem --credentials credenciales.json
```

El archivo de credenciales (**no se sube al repositorio**) tiene la forma:

```json
{
  "est-001": { "username": "est-001", "password": "..." },
  "est-002": { "username": "est-002", "password": "..." }
}
```

Las contraseñas no se pasan por la línea de comandos para que no queden en el historial.

### Opciones principales

| Opción | Descripción |
|--------|-------------|
| `--stations N` / `--station-codes a b c` | Número de estaciones (`est-001`, `est-002`…) o códigos propios |
| `--sensors winsen honeywell am2305b` | Sensores de cada estación (por defecto los tres iniciales; 16 valores por mensaje) |
| `--interval 30` | Segundos entre mensajes (por defecto 30). Úselo más corto para pruebas rápidas |
| `--ticks N` / `--duration S` | Detener tras N rondas o S segundos (sin ellos, corre hasta Ctrl+C) |
| `--seed N` | Resultados reproducibles |
| `--override VARIABLE=VALOR[@ESTACION]` | Fija una variable para **superar un umbral**, por ejemplo `--override pm25=80@est-001` |
| `--fault ESTACION:MODO[:opcion=valor]` | Escenario de fallo (siguiente sección). Repetible |
| `--dry-run` | Imprime en lugar de publicar |

## Escenarios de fallo

Formato: `estacion:modo[:opcion=valor ...]`. `start` y `duration` están en segundos desde el inicio; sin `duration` el fallo dura hasta el final. `all` aplica a todas las estaciones.

| Modo | Qué hace | Opciones | Ejemplo |
|------|----------|----------|---------|
| `offline` | La estación **deja de publicar** (para probar los huecos de 60 s y la desconexión de 10 min) | — | `est-002:offline:start=30:duration=700` |
| `bad_timestamp` | Marca de tiempo sin zona horaria, con desfase `-05:00`, ilegible, en el futuro (+2 h) o atrasada (−3 días) | `variant=no_timezone\|offset\|unreadable\|future\|past` (sin ella, las alterna) | `est-001:bad_timestamp:variant=future` |
| `invalid_message` | JSON truncado o que no es JSON, campo `ts` ausente, sensor no asignado (`fantasma`), variable desconocida (`pm99`) o valores fuera de rango | `variant=truncated\|not_json\|missing_field\|unassigned_sensor\|unknown_variable\|out_of_range` (sin ella, las alterna) | `est-003:invalid_message` |
| `sensor_fault` | Un sensor reporta valores `null` o un código de error | `sensor=honeywell`, `kind=null\|error_code`, `code=2` | `est-004:sensor_fault:sensor=honeywell:kind=error_code:code=2` |

Los fallos se pueden combinar. Con `--tls`, los fallos no cambian: el simulador publica por el mismo bróker y tópicos que una estación real.

Ejemplo de una prueba completa de 10 minutos con una estación que se desconecta:

```powershell
python -m idi_simulator --host localhost --port 1883 --duration 600 `
  --fault "est-002:offline:start=60:duration=300" `
  --fault "est-003:bad_timestamp:start=120:duration=120" `
  --override pm25=85@est-001
```

## Pruebas

```powershell
cd simulator
python -m pytest
```

Las pruebas verifican que cada mensaje generado cumple el esquema del contrato, que los fallos hacen lo que dicen y que el bucle publica una ronda cada intervalo. **No requieren bróker.**

## Bróker local de desarrollo

`infra/dev/docker-compose.yml` levanta un Mosquitto **sin autenticación y solo en `127.0.0.1`**, únicamente para desarrollo. El bróker de producción exige TLS, usuario por estación y ACL por tópico (`ADR-0007`).

```powershell
docker compose -f infra/dev/docker-compose.yml up -d
```

> Este archivo **no se ha probado** (el entorno donde se escribió no tiene Docker). La prueba de extremo a extremo (simulador → bróker → suscriptor del backend) se hizo con un bróker en Python (`amqtt`), no con Mosquitto.

## Estructura

```
simulator/
├── idi_simulator/
│   ├── catalog.py     sensores, variables y límites de simulación
│   ├── payloads.py    estación simulada y mensaje del contrato v1
│   ├── faults.py      escenarios de fallo
│   ├── publishers.py  MQTT (paho) y modo --dry-run
│   ├── runner.py      bucle: una ronda por intervalo
│   └── __main__.py    línea de comandos
└── tests/
```
