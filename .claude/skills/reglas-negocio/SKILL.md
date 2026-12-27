---
name: reglas-negocio
description: Dominio y reglas de las estaciones IoT (variables, unidades, validación, alertas, calibración y roles). Usar al tocar ingesta, umbrales, alertas, permisos o modelos de calibración.
---

# Reglas de negocio

La fuente de verdad es `docs/negocio/`. Busca allí con Grep el término y lee solo esa sección. Lo siguiente es el resumen estable.

## Confirmado

- Alcance inicial: 5 estaciones que envían un JSON cada 30 segundos, unos 14.400 mensajes al día.
- Sensores: Winsen, Honeywell y AM2305B.
- Los datos pasan por la API para validarse antes de guardarse.
- Se guardan solo los valores de las variables; estaciones, usuarios, alertas y notificaciones son catálogos relacionados.
- Los modelos de calibración (MAA) tienen versión base y versión entrenada. Se administran en servicios aparte y no se entrenan en la misma VM de la API, porque pueden entrenarse uno, varios o todos a la vez.

## Invariantes técnicos

- La hora de medición y la de recepción son datos distintos. Ambas se guardan en UTC y se muestran en America/Bogota.
- Una medición se identifica por estación, variable e instante. Recibirla dos veces no crea dos filas.
- El valor crudo se conserva. El valor calibrado se guarda aparte, con la versión del modelo que lo produjo.
- Dato ausente, dato inválido y cero son tres situaciones distintas.
- Toda magnitud viaja con su unidad.

## Pendiente de confirmar

No asumas respuestas: pregunta al usuario y registra lo acordado en `docs/negocio/`.

- Rango válido y unidad de cada variable por modelo de sensor
- Umbrales de alerta, duración mínima y a quién se notifica
- Tiempo sin datos para considerar una estación desconectada
- Roles, permisos y qué información es pública
- Retención de datos crudos y agregados
- Criterio para promover un modelo entrenado a producción
