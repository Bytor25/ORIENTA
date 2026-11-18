# Plan de gestión de recursos y costos

**Proyecto:** Plataforma web de monitoreo de calidad del aire con sensores de bajo costo (Rionegro) – IoT-Monitoring-System-UCO.
**Versión:** 1 (propuesta, pendiente del aval del director).
**Fecha:** 2026-11-18.
**Historia que atiende:** *Como Investigador, quiero un plan de costos a 24 meses con el costo de cada servicio, para saber si la operación cabe en el presupuesto.*
**Documentos de los que depende:**
- [contextualizacion.md](contextualizacion.md) §7 (costos a cubrir y volumen de datos), `R-01`, `R-02`, `R-11`, `RG-02`, `RG-08`.
- [documento_fundacional.md](documento_fundacional.md) §7.5 (capacidad), §8.3 (opciones de despliegue) y §8.4 (componentes).
- [plan_gestion_riesgos.md](plan_gestion_riesgos.md) y [riesgos_por_requisito.md](riesgos_por_requisito.md).

> **Cómo leer las cifras.** No hay ninguna decisión de proveedor tomada (bróker, respaldos, correo, dominio): `SPK-01`, `SPK-02`, `ADR-007` y `ADR-017` siguen abiertos y no hay cotizaciones en el repositorio. Los **precios unitarios de este documento son supuestos de referencia**, marcados como *(supuesto)*, que deben verificarse con el proveedor antes de decidir. Lo que sí viene de los documentos del proyecto está indicado con su fuente. Tasa de referencia: **$4.000 COP por USD** (`documento_fundacional.md` §8.3, por verificar).

---

## 1. Resumen para el director

| Pregunta | Respuesta |
|----------|-----------|
| ¿Cabe la operación en $2.000.000 COP a 24 meses? | **Sí, en cuatro de los cinco escenarios.** El costo va de $0 (todo en Oracle *Always Free* con bróker propio) a $768.000 COP. |
| ¿Cuándo no cabe? | Con **VPS de pago + bróker administrado de pago**, a $2.352.000 COP (escenario E5). También si se usa bróker administrado de pago y se pasa de unas **8 estaciones** con el intervalo de 30 s (sección 7). |
| ¿Cuál es el factor de costo que más pesa? | **El bróker MQTT administrado.** El almacenamiento no es el límite: 5 estaciones ocupan ≈ 3,4 GB comprimidos a 24 meses frente a los 200 GB de bloque del plan gratuito (verificar). |
| Recomendación | Escenario **E1 / E2** (Oracle + Mosquitto propio) como principal y **E3** (VPS) como respaldo, en línea con `documento_fundacional.md` §8.3. Bróker propio salvo que `SPK-02` muestre que no sirve. |
| Presupuesto reservado | $300.000 COP (15 %) para imprevistos; queda un techo operativo de $1.700.000 COP ≈ $70.833 COP/mes. |

---

## 2. Presupuesto y reglas de gestión

| Concepto | Valor | Fuente |
|----------|------:|--------|
| Presupuesto total a 24 meses | $2.000.000 COP | `R-01` |
| Promedio mensual del presupuesto total | $83.333 COP | $2.000.000 / 24 |
| Reserva para imprevistos (15 %) | $300.000 COP | `documento_fundacional.md` §8.3 (rango de 10 % a 15 % en `contextualizacion.md` §7.1) |
| Reserva alternativa (10 %) | $200.000 COP | ídem |
| **Techo operativo con reserva del 15 %** | **$1.700.000 COP** (≈ $70.833/mes) | $2.000.000 − $300.000 |
| Techo operativo con reserva del 10 % | $1.800.000 COP (= $75.000/mes) | $2.000.000 − $200.000 |

**Reglas**

1. La **reserva** solo se usa para riesgos de costo o infraestructura, con aprobación del director y registro en el riesgo correspondiente (ver `plan_gestion_riesgos.md` §9).
2. **Umbral de alarma:** si la proyección a 24 meses de cualquier escenario supera **$1.700.000 COP** (techo operativo), se registra el riesgo `RG-02` como *Materializado* y se aplica la medida de la sección 8. Si supera **$2.000.000 COP**, se escala al director de inmediato.
3. Toda cifra de este documento se **actualiza** al decidir `SPK-01`, `SPK-02`, `ADR-007` y `ADR-017` y al recibir la primera factura real.
4. Los costos en dólares se muestran en pesos con la tasa de referencia; la sección 9 mide la sensibilidad a la tasa.

---

## 3. Inventario de costos por concepto

Conceptos que `contextualizacion.md` §7.1 pide cubrir. Para cada uno: la opción base, su costo mensual y el supuesto.

| # | Concepto | Opción base | Alternativa | Costo mensual base | Supuesto o condición a verificar |
|---|----------|-------------|-------------|-------------------:|----------------------------------|
| 1 | Servidor (backend, frontend, tareas, BD) | Oracle Cloud *Always Free* (Ampere A1) | VPS x86 de 2 vCPU / 4 GB | $0 | Alcanza para el volumen de la sección 6; Oracle puede recuperar instancias inactivas (`RG-15` ctx / `RG-16` fund); cuenta *Pay As You Go* sin consumo lo evita. VPS: USD 5 a 8/mes *(documento fundacional §8.3)* |
| 2 | Bróker MQTT | Mosquitto propio en la VM | Bróker administrado | $0 | `SPK-02`. Administrado: USD 10 por cada 432.000 mensajes/mes, lineal *(supuesto)*; capa gratuita de 12 meses *(`contextualizacion.md` §7.1: "suelen durar 12 meses")* |
| 3 | Dominio | Subdominio de un dominio de un docente | Dominio propio | $0 | Se acuerda con el docente (`PC-07`). Propio: USD 12/año ≈ $4.000/mes *(supuesto)* |
| 4 | Certificado SSL/TLS (web y MQTT) | Let's Encrypt con Caddy | — | $0 | Renovación automática (`documento_fundacional.md` §8.4) |
| 5 | Correo transaccional | SMTP institucional o proveedor con capa gratuita | Proveedor de pago | $0 | `ADR-017`; volumen muy bajo (activación y recuperación de contraseña) |
| 6 | Respaldos fuera del servidor | *Object Storage* gratuito de Oracle | Almacenamiento externo con capa gratuita | $0 (base) / $2.000 (externo) | El externo evita que servidor y respaldo dependan del mismo proveedor *(USD 0,5/mes, supuesto)* |
| 7 | Almacenamiento (BD y archivos temporales) | Volumen de bloque del plan gratuito (hasta 200 GB, verificar) | Disco del VPS | $0 | Ver sección 6: 5 estaciones ≈ 3,4 GB comprimidos a 24 meses; archivos de exportación máximo 12 h (`RN-40`) |
| 8 | Seguridad (firewall, protección DDoS, CDN) | Firewall de la nube + proxy Caddy | CDN con capa gratuita | $0 | Servicios sin definir (`contextualizacion.md` §7.1) |
| 9 | Servicios externos (teselas, geocodificación, *captcha*) | OpenStreetMap, Nominatim, Turnstile o hCaptcha | — | $0 | Gratuitos dentro de sus límites de uso (`SPK-07`, `PA-45`, `PA-46`) |
| 10 | Reserva para imprevistos | 15 % del presupuesto | 10 % | $12.500 (equivalente) | No se gasta; se reserva ($300.000) |

---

## 4. Escenarios de costo a 24 meses

Costo mensual en COP. Los conceptos 4, 5, 8 y 9 valen $0 en todos los escenarios (tabla anterior).

| Concepto | **E1** Base: Oracle + Mosquitto | **E2** E1 + dominio propio + respaldo externo | **E3** Respaldo: VPS + Mosquitto | **E4** Oracle + bróker administrado | **E5** Estrés: VPS + bróker administrado |
|----------|------:|------:|------:|------:|------:|
| Servidor | 0 | 0 | 26.000 *(USD 6,5)* | 0 | 32.000 *(USD 8)* |
| Bróker MQTT | 0 | 0 | 0 | 0 en meses 1–12; 40.000 en meses 13–24 | 60.000 *(USD 15; sin capa gratuita)* |
| Dominio | 0 | 4.000 | 4.000 | 4.000 | 4.000 |
| SSL/TLS | 0 | 0 | 0 | 0 | 0 |
| Correo | 0 | 0 | 0 | 0 | 0 |
| Respaldos | 0 | 2.000 | 2.000 | 2.000 | 2.000 |
| Almacenamiento | 0 | 0 | 0 (incluido) | 0 | 0 (incluido) |
| Seguridad y servicios externos | 0 | 0 | 0 | 0 | 0 |
| **Costo mensual** | **0** | **6.000** | **32.000** | **6.000 → 46.000** | **98.000** |
| **Total a 24 meses** | **$0** | **$144.000** | **$768.000** | **$624.000** | **$2.352.000** |
| Frente al techo operativo ($1.700.000) | Holgura $1.700.000 | Holgura $1.556.000 | Holgura $932.000 | Holgura $1.076.000 | **Excede en $652.000** |
| Frente al presupuesto total ($2.000.000) | Cabe | Cabe | Cabe | Cabe | **Excede en $352.000** |
| Total a 24 meses con reserva incluida ($300.000) | $300.000 | $444.000 | $1.068.000 | $924.000 | $2.652.000 |

**Cálculos:** E2 = (4.000 + 2.000) × 24; E3 = (26.000 + 4.000 + 2.000) × 24; E4 = (6.000 × 12) + (46.000 × 12) = 72.000 + 552.000; E5 = (32.000 + 60.000 + 4.000 + 2.000) × 24.

**Lectura**

- **E1** es el escenario de `documento_fundacional.md` §8.3 (opción A). Depende de que Oracle conceda la VM y de que el bróker propio cumpla `SPK-02`.
- **E3** coincide con el rango del documento fundacional ($500.000 a $800.000 COP) y es el respaldo si falla Oracle.
- **E4** muestra el costo de pasar a un bróker administrado cuando se acaba la capa gratuita.
- **E5** es el único que supera el presupuesto y activa el criterio de la sección 8.

---

## 5. Recursos humanos y de tiempo

El **trabajo de los estudiantes y del director no se carga al presupuesto de $2.000.000** (son auxiliares de investigación y el director es profesor). Se planifica solo como capacidad.

| Recurso | Dedicación | Fuente | Estado |
|---------|-----------|--------|--------|
| Estudiante 1 (Developer, Tester, Scrum Master) | 15 h/semana, de las que 3 h son eventos de Scrum | `documento_fundacional.md` §7.5 | Por confirmar |
| Estudiante 2 (Developer, Tester) | 15 h/semana, de las que 3 h son eventos de Scrum | ídem | Por confirmar |
| Director (Product Owner) | Reviews de Sprint y decisiones | `documento_fundacional.md` §1 | Definido |
| Investigador de Ingeniería Ambiental | Consultas por Issue con fecha límite | `documento_fundacional.md` §1.2 | Definido |
| Ingeniería Electrónica | Contrato MQTT, frecuencia y reloj | `documento_fundacional.md` §1 | Definido |

**Capacidad del Sprint 02 al 09 (entrega 29 de noviembre):** 12 h netas por estudiante y semana × 2 estudiantes = 24 h por semana. Distribución sugerida: 60 % desarrollo, 15 % pruebas, 15 % documentación y tesis, 10 % gestión (esta última incluye la gestión de costos y riesgos).

**Recursos de infraestructura propuestos para el escenario E1** *(propuesta; ajustar en `SPK-01`)*

| Recurso | Asignación | Nota |
|---------|-----------|------|
| Entorno `produccion` | La mayor parte de los 4 OCPU y 24 GB de RAM del plan A1 | Backend, frontend, TimescaleDB, Mosquitto y tareas |
| Entorno `pruebas` | La parte restante | Permite probar sin costo (`documento_fundacional.md` §8.3) |
| Respaldos | *Object Storage* gratuito de Oracle y una copia externa | Se decide en `SPK-01` |

Los recursos que se agotan primero son **CPU y RAM** (TimescaleDB, entrenamiento de modelos), no el disco.

---

## 6. Volumen de datos y almacenamiento

### 6.1 Supuestos

| Supuesto | Valor | Fuente |
|----------|-------|--------|
| Estaciones en la primera fase | 5 | `R-05` |
| Valores por mensaje | 16 (11 Winsen, 3 Honeywell, 2 AM2305B) | `contextualizacion.md` §7.2 |
| Intervalo de envío | 30 s (2.880 mensajes por estación y día) | ídem; **por confirmar con Electrónica (`PC-03`)** |
| Mensajes al mes con 5 estaciones | 432.000 | ídem |
| Días en 24 meses | 730 | — |
| Tamaño por valor **sin comprimir** (fila en formato largo, con índices) | 100 bytes | *(supuesto)* |
| Compresión de TimescaleDB, caso **conservador** | 5× (20 bytes por valor) | *(supuesto; a medir en `SPK-03`)* |
| Agregados por hora y día | ≈ 25 MB por estación a 24 meses | *(estimación; los promedios por minuto se calculan al consultar)* |

### 6.2 Resultado para la primera fase

| Estaciones | Valores por día | Valores a 24 meses | Sin comprimir | Comprimido (5×) |
|-----------:|----------------:|-------------------:|--------------:|----------------:|
| 5 | 230.400 | 168,2 millones | 16,8 GB | **3,4 GB** |

Aun sin compresión, 16,8 GB caben en el almacenamiento del plan gratuito (hasta 200 GB, verificar) y en el disco de un VPS típico.

---

## 7. Variación de costo y almacenamiento según estaciones, sensores y variables

Respuesta a la pregunta del PO: *¿qué pasa al agregar estaciones, sensores o variables?* Base: 5 estaciones, 16 valores por mensaje, un mensaje cada 30 s.

**Regla del cálculo.**
- Mensajes al mes = estaciones × mensajes por día × 30.
- Valores a 24 meses = estaciones × mensajes por día × valores por mensaje × 730.
- Costo con **bróker propio** = $0 adicionales en dinero (consume CPU y RAM de la VM).
- Costo con **bróker administrado** = USD 10 (= $40.000) por cada 432.000 mensajes/mes, lineal *(supuesto)*, **durante los 24 meses** (caso conservador, sin capa gratuita), más $6.000/mes de dominio y respaldo.

| # | Variación | Mensajes/mes | Valores a 24 meses | Sin comprimir (GB) | Comprimido 5× (GB) | Costo adicional con bróker propio | Total a 24 meses con bróker administrado (todo pagado) | ¿Supera $1.700.000? |
|--:|-----------|-------------:|-------------------:|-------------------:|-------------------:|---------------|-----------------------------------:|:---:|
| 0 | **Base:** 5 estaciones, 16 valores, 30 s | 432.000 | 168,2 M | 16,8 | 3,4 | $0 | $1.104.000 | No |
| 1 | 10 estaciones (+5) | 864.000 | 336,4 M | 33,6 | 6,7 | $0 | $2.064.000 | **Sí** |
| 2 | 20 estaciones (+15) | 1.728.000 | 672,8 M | 67,3 | 13,5 | $0 | $3.984.000 | **Sí** |
| 3 | +1 sensor de 4 variables (20 valores) | 432.000 | 210,2 M | 21,0 | 4,2 | $0 | $1.104.000 | No |
| 4 | Duplicar sensores (32 valores) | 432.000 | 336,4 M | 33,6 | 6,7 | $0 | $1.104.000 | No |
| 5 | Intervalo de 60 s | 216.000 | 84,1 M | 8,4 | 1,7 | $0 | $624.000 | No |
| 6 | Intervalo de 10 s | 1.296.000 | 504,6 M | 50,5 | 10,1 | $0 | $3.024.000 | **Sí** |
| 7 | 10 estaciones y 20 valores | 864.000 | 420,5 M | 42,1 | 8,4 | $0 | $2.064.000 | **Sí** |

**Conclusiones**

1. **Agregar sensores o variables no cambia el costo del bróker** (los mensajes son los mismos, solo más grandes) pero **sí el almacenamiento y la carga de la base de datos** (filas 3, 4 y 7). Aun así, el máximo de la tabla (67,3 GB sin comprimir) cabe en 200 GB.
2. **Agregar estaciones o acortar el intervalo cambia el costo del bróker administrado** en la misma proporción en que sube el número de mensajes (filas 1, 2 y 6).
3. Con **bróker propio** (E1, E2, E3) la variación de costo en dinero es nula en todos los casos de la tabla; el límite es la **capacidad de la VM** (CPU y RAM), que se debe medir en `SPK-02` y `SPK-03`.
4. Con bróker administrado, el punto de quiebre del techo operativo está en **≈ 8 estaciones a 30 s**: ($1.700.000 − 24 × $6.000) / 24 = $64.833/mes, que equivale a ≈ 700.000 mensajes/mes.
5. **Aumentar la frecuencia a 10 s es el cambio más caro** (fila 6): triplica mensajes, escritura y almacenamiento. Debe pasar por control de cambios.

---

## 8. Criterio de alarma: proyección sobre el presupuesto (`RG-02`)

**Cuando una proyección a 24 meses supere $2.000.000 COP** (o $1.700.000 COP con reserva), se aplica este procedimiento.

| Paso | Acción |
|------|--------|
| 1 | Marcar `RG-02` (*Los costos de operación superan el presupuesto antes de los 24 meses*) como **Materializado** en Azure Boards y avisar al director. |
| 2 | Identificar el concepto dominante. En todos los casos de las secciones 4 y 7 es el **bróker administrado** o el **VPS de pago**. |
| 3 | Aplicar la medida de la tabla siguiente, en este orden. |
| 4 | Recalcular el escenario y registrar la decisión en un `ADR` y en `gestion_cambios.md`. |

**Medidas propuestas, por orden de preferencia**

| # | Medida | Efecto |
|--:|--------|--------|
| 1 | Cambiar a **bróker propio (Mosquitto)** en la misma VM (`RG-08`) | Quita USD 10 a 15/mes. En E5 baja de $98.000 a $38.000/mes: total **$912.000**, dentro del techo |
| 2 | Volver a **Oracle *Always Free*** en lugar del VPS | Quita $26.000 a $32.000/mes |
| 3 | **Reducir mensajes:** intervalo de 30 s a 60 s en estaciones de baja variación | Divide por 2 los mensajes (fila 5) |
| 4 | **Retención y agregación:** conservar crudos solo un plazo y dejar agregados por hora y día | Reduce el almacenamiento a una fracción |
| 5 | Pedir al director aprobar **el uso de la reserva** o **ampliar el presupuesto** | Último recurso |

**Ejemplo de aplicación (E5).** Proyección $2.352.000, que excede el presupuesto en $352.000. Medida 1 + medida 2: bróker propio y Oracle. Resultado: $144.000 (= E2), con holgura de $1.556.000 frente al techo operativo.

---

## 9. Sensibilidad a la tasa de cambio y a los precios

Los costos del VPS, el dominio y los respaldos están en dólares *(supuesto)*.

| Variación | Tasa | E3 (USD 8/mes × 24 = USD 192) | E5 (USD 24,5/mes × 24 = USD 588) |
|-----------|-----:|------------------------------:|---------------------------------:|
| Referencia | $4.000 | $768.000 | $2.352.000 |
| +10 % | $4.400 | $844.800 | $2.587.200 |
| +20 % | $4.800 | $921.600 | $2.822.400 |

E1 y E2 prácticamente no dependen de la tasa. E3 sigue dentro del techo operativo aunque la tasa suba 20 %.

---

## 10. Control de costos

| Mecanismo | Detalle | Responsable *(propuesta)* |
|-----------|---------|---------------------------|
| Alertas de facturación | Configuradas en Oracle y en cualquier otro proveedor, al 50 %, 80 % y 100 % del techo mensual ($70.833) | Estudiante 1 |
| Revisión mensual | Comparar costo real con el plan; registrar la desviación | Responsable de operación (`PC-06`) |
| Revisión trimestral de planes gratuitos | Verificar que no cambien los límites de Oracle ni de proveedores de correo, respaldo o *captcha* (`RG-08`) | Responsable de operación |
| Control de cambios | Todo cambio de estaciones, sensores o intervalo pasa por `gestion_cambios.md` con su impacto de costo (sección 7) | Estudiantes; avala el director |
| Medición real | Medir el volumen real y la compresión en `SPK-03` y reemplazar los supuestos de la sección 6.1 | Estudiante 2 |
| Pagador y titular de cuentas | Quién paga y quién es titular (cuenta del proyecto y tarjeta para Oracle) está por definir (`PC-06`, `PC-07`) | Director |

---

## 11. Relación con los riesgos

| Riesgo | Relación con este plan |
|--------|------------------------|
| `RG-02` | Se materializa si la proyección supera el techo (sección 8) |
| `RG-08` | Cambios de planes gratuitos; se mitiga con contenedores y bróker propio |
| `RG-04` | Quién paga y opera después del trabajo de grado (sección 10) |
| `RG-15` (ctx) / `RG-16` (fund) | Oracle recupera instancias inactivas; plan B en E3 |
| `RQ-04`, `RQ-30`, `RQ-118` | Abuso de funciones públicas: sobrecosto y saturación |
| `RQ-18` | Gráficos de 2 años; agregados que reducen carga y almacenamiento |
| `RQ-35` | Archivos de exportación que llenan el disco |
| `RQ-46` | Correo gratuito superado |

---

## 12. Criterios de aceptación de la historia

| # | Criterio | Dónde se cumple |
|--:|----------|-----------------|
| 1 | Lista cada concepto (bróker MQTT, dominio, SSL, correo, respaldos, almacenamiento, reserva del 10 a 15 %) con costo mensual y total | Secciones 2, 3 y 4 |
| 2 | Tabla con la variación de costo y almacenamiento al agregar estaciones, sensores o variables | Sección 7 |
| 3 | Si la proyección supera $2.000.000, se señala `RG-02` y se propone una medida | Sección 8 (ejemplo con E5: $2.352.000) |

---

## 13. Decisiones y verificaciones pendientes

| # | Pendiente | Quién | Referencia |
|--:|-----------|-------|------------|
| 1 | Elegir bróker propio o administrado y medir la capacidad | Estudiantes | `SPK-02`, `ADR-007` |
| 2 | Confirmar límites vigentes de Oracle *Always Free* y su almacenamiento | Estudiantes | `SPK-01`, `RG-15` (ctx) |
| 3 | Confirmar la frecuencia de envío de las estaciones | Electrónica | `PC-03` |
| 4 | Medir tamaño por valor y compresión real | Estudiante 2 | `SPK-03` |
| 5 | Acordar subdominio y configuración DNS con el docente dueño del dominio | Director | `PC-07` |
| 6 | Decidir el proveedor de correo | Estudiantes | `ADR-017` |
| 7 | Definir quién paga, quién es titular y desde cuándo cuentan los 24 meses | Director | `PC-06`, `PC-07`, `R-02` |
| 8 | Reemplazar los precios *(supuesto)* con cotizaciones o precios vigentes | Estudiante 1 | — |
| 9 | Confirmar la reserva (10 % o 15 %) | Director | `contextualizacion.md` §7.1 |
