# ADR-0009: Despliegue en Oracle Cloud *Always Free* con VPS de respaldo

- Estado: Propuesta (validar en `SPK-01`)
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `R-01`, `R-02`, `R-11`, `RG-04`, `RG-08`, `PC-07`, criterios C1 y C2

## Contexto

- La Universidad no provee servidores (`R-11`); la plataforma debe quedar en Oracle Cloud *Always Free* y funcionar 24 meses con $2.000.000 COP (`R-01`, `R-02`).
- Hay que separar los entornos `pruebas` y `produccion`.
- Existen riesgos conocidos: no hay capacidad al crear la VM, Oracle recupera instancias inactivas, arquitectura ARM y titularidad de la cuenta (`RG-15` de la contextualización, `RG-16` del fundacional, `RG-17`).

## Opciones consideradas

Detalle en `documento_fundacional.md` §8.3 y en `plan_gestion_recursos_costos.md` §4.

| Opción | Total a 24 meses | Resumen |
|--------|-----------------:|---------|
| **A. Oracle *Always Free*** (Ampere A1) | $0 | Hasta 4 OCPU y 24 GB repartibles *(verificar)*; permite entornos separados sin costo; ARM |
| **B. VPS x86** (2 vCPU y 4 GB) | $768.000 *(USD 6,5 por mes más dominio y respaldo)* | Simple y predecible; una sola VM |
| **C. Infraestructura de la UCO** | ≈ $0 | Continuidad institucional; los trámites con TI suelen ser largos y la red puede restringir el puerto MQTT |
| **D. PaaS con base de datos administrada** | > $2.880.000 | Excede el presupuesto |

## Decisión

**A como principal y B como respaldo inmediato**, con todo en contenedores (`docker compose`) para pasar de uno a otro en horas. Se inicia en paralelo la consulta a TI de la UCO (C) para la continuidad después del trabajo de grado. La cuenta se crea con la cuenta del proyecto y se pasa a *Pay As You Go* sin consumo para evitar la recuperación de instancias inactivas.

## Justificación y fuentes

1. **Criterio C1:** $0 frente a $768.000 y a más de $2.880.000 (`R-01`).
2. **Criterio C2 y `R-11`:** el plan *Always Free* es la infraestructura que la restricción fija.
3. **Portabilidad (`RG-08`):** los contenedores permiten cambiar de proveedor sin reescribir.
4. **Riesgo económico bajo:** incluso el respaldo cuesta entre $500.000 y $800.000 en 24 meses, dentro del presupuesto (`documento_fundacional.md` §8.3).

## Consecuencias

**Positivas:** costo base de $0; entornos separados sin costo; plan B ya calculado.

**Negativas / pendientes**
- Necesita imágenes `arm64` para todos los contenedores.
- **Falta validar** (`SPK-01`): que se pueda crear la VM, los límites vigentes (se deben verificar en la documentación de Oracle) y la memoria disponible.
- Definir quién es titular de la cuenta y de la tarjeta (`PC-07`, `RG-17`).
- Acordar subdominio y DNS con el dueño del dominio.

## Aceptación

Pendiente de registrar en el acta del Release.
