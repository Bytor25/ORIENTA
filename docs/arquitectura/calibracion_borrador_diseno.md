# Calibración (Épica 4): borrador de diseño experimental y métricas

**Estado:** borrador para revisar con el director. **Fecha:** 2026-11-19. **Cubre:** HU-4.1.1 (diseño experimental) y HU-4.1.2 (métricas y valores de aceptación). **Nada de lo que está marcado como *propuesto* está decidido:** son puntos de partida para que el director y Ambiental corrijan.

Fuentes: [`requerimientos_modulo_calibracion.md`](../proyecto/context/requerimientos_modulo_calibracion.md) (especificación del documento fuente), [`plataforma_web_descripcion.md`](../proyecto/context/plataforma_web_descripcion.md) §2.8 y la [reunión del 26/10](<../proyecto/context/reuniones/Reunión 261026.md>) (`PCAL-01` a `PCAL-14`).

> **Actualización (2026-11-19): ya hay una primera versión implementada** (`backend/app/calibration/`, `GET/POST /admin/calibration/...`, pantalla `/admin/calibration`) con **valores por defecto propuestos** que se cambian sin rediseñar. Diferencias frente a este borrador, para que el director las vea:
>
> - **Formato de descarga:** la red neuronal es de scikit-learn y se descarga como **JSON** con los pesos (no `.keras`, que exigiría TensorFlow, sin probar en la máquina del proyecto). Regresión lineal y polinomial también en JSON; Random Forest, SVM y AdaBoost en **joblib** (solo sirve en Python con la misma versión de la biblioteca). Cambiar a `.keras` solo toca `export.py`.
> - **Memoria máxima de entrenamiento:** todavía **no se mide** (sí el tiempo, el tamaño del modelo y el tiempo de predicción).
> - **Ejecución:** hilo del servidor, una calibración activa por administrador y dos en total; los resultados viven una hora en memoria y se pierden si el servidor se reinicia (desvío temporal igual que `ADR-0022`; el *worker* con límite de memoria sigue pendiente).
> - **Referencia:** debe medir la **misma variable** que la que se calibra; puede ser otro sensor de la misma estación.
> - Los modelos que se entrenan son los seis de la reunión; la lista se cambia en `models.py`.

---

## 1. Qué ya está decidido y no se vuelve a discutir

Salido de la reunión del 26/10 y de la especificación v6 (`D-53`):

| Tema | Decisión | Código |
|------|----------|--------|
| Quién lo usa | Solo administradores | `PCAL-02` |
| Datos de referencia | Solo estaciones registradas en la plataforma (incluidas las caseras). Sin redes ni APIs externas. No se marca ninguna estación como "de referencia": en cada calibración se elige | `PC-10`, `RN-36` |
| Ubicación | Las estaciones **no tienen que estar en el mismo lugar**; se puede calibrar con 2 o más | `PCAL-05` |
| Emparejamiento | Promedios **por minuto** | `RN-36` |
| Uso del resultado | Solo comparar y elegir. Los modelos **no se aplican** a los datos de la plataforma; el público ve solo datos crudos | `PCAL-03`, `RN-35` |
| Persistencia | No se guardan modelos ni historial: al salir de la vista se pierden | `PCAL-13` |
| Descarga | Se descarga el modelo elegido: `.keras` para redes neuronales; formato de los demás por definir | `PCAL-01`, `PCAL-14`, `PA-54` |
| Resultado | Una gráfica por modelo con crudos y calibrados frente a la referencia, línea g(x) = x y R² | `PCAL-10`, `PCAL-12` |
| Valor de aceptación de R² | **No se fija** | `PCAL-11` |
| Modelos | Regresión lineal, red neuronal (ANN), Random Forest, SVM, AdaBoost y regresión polinomial. ElasticNet por revisar. Naive Bayes y regresión logística quedan fuera (son de clasificación) | `PCAL-08`, `PCAL-09` |

> **Tensión que conviene aclarar:** HU-4.1.2 pide "valores de aceptación", pero `PCAL-11` dice que no se fija un R² de aceptación. Este borrador propone **valores de referencia orientativos que la plataforma muestra pero no aplica como compuerta** (sección 4). Si el director prefiere no tener ninguno, HU-4.1.2 se reduce a documentar las métricas.

---

## 2. Diseño experimental propuesto (HU-4.1.1)

### 2.1 Pregunta que responde el experimento

Dada la lectura de un sensor de bajo costo (por ejemplo el PM2.5 del Honeywell de una estación casera) y la lectura de otra estación registrada que se toma como referencia, ¿qué modelo reproduce mejor el valor de la referencia a partir de la lectura del sensor y de variables auxiliares, y con qué costo computacional?

El modelo es **f(x, z₁, …, zₙ)**, no f(x): recibe la lectura x y las variables auxiliares z (humedad, temperatura, presión…). Por eso no se dibuja una "curva de calibración" en función de x cuando hay auxiliares.

### 2.2 Variables

| Rol | Cuál | Notas |
|-----|------|-------|
| A calibrar (x) | Una variable de un sensor de una estación | Una por ejecución |
| Referencia (y) | La misma magnitud física y unidad, de otra estación registrada | Debe ser distinta de la anterior; se avisa si las unidades no coinciden |
| Auxiliares (z) | Cero o más variables de la estación a calibrar | **Propuesto:** solo variables que mide la propia estación de bajo costo, porque son las únicas que existirían si el modelo se usara fuera de la co-ubicación; se avisa si se elige una variable de la estación de referencia (fuga de información) |
| Variable prioritaria | **PM2.5 (µg/m³)** (propuesto) | Es la variable de la figura del documento fuente y la de mayor interés para calidad del aire (`PCAL-06`, pendiente de confirmar) |

### 2.3 Datos y preparación

1. **Alineación:** promedio **por minuto** de cada variable de cada estación (`RN-36`), unificando zona horaria a UTC. Solo se usan los minutos con datos de **todas** las variables elegidas.
2. **Minutos con una sola lectura y lecturas con marca de tiempo corregida:** *propuesto* usar los minutos con una sola lectura y **excluir** las lecturas marcadas como corregidas (`RN-33`), informando cuántas se excluyeron. Es la pregunta `Q-17`.
3. **Limpieza visible, no automática:** no se eliminan datos en silencio. Se muestra cuántos registros se excluyeron y por qué (faltantes, fuera de rango físico, corregidos). Los criterios son configurables; no se descartan valores levemente negativos de la referencia por defecto, porque pueden ser ruido normal del instrumento.
4. **Cantidad mínima:** *propuesto* **500 pares válidos** (unas 8 horas continuas a un minuto) para entrenar; por debajo se avisa y no se entrena. Es un punto de partida que hay que ajustar con datos reales.
5. **Periodo recomendado de co-ubicación:** *propuesto* **al menos 2 semanas continuas**, idealmente cubriendo valores bajos y altos de la variable. El periodo útil lo dicta la dinámica de la variable, no el calendario; se confirma con Ambiental.

### 2.4 Separación entre entrenamiento y prueba

- **Por bloques de tiempo, no al azar:** *propuesto* el **70 % inicial** del periodo para entrenar y el **30 % final** para probar. La razón: en series de tiempo las mediciones vecinas son casi iguales, y una división aleatoria infla el R² porque el modelo "recuerda" vecinos.
- Misma división para todos los modelos de una ejecución.
- El R² y las gráficas se calculan sobre el conjunto de **prueba**, y la pantalla lo indica. (Está en `PA-52`: confirmar que el R² se calcula sobre prueba.)
- Se avisa cuando los datos de prueba salen del rango de los de entrenamiento (Random Forest, AdaBoost y similares no extrapolan).

### 2.5 Modelos y su configuración

| Modelo | Tipo | Configuración inicial propuesta | Se descarga como |
|--------|------|-------------------------------|------------------|
| Regresión lineal múltiple (RLM) | Lineal | Mínimos cuadrados; variables estandarizadas | Coeficientes en JSON (propuesto) |
| Regresión polinomial | Lineal con términos de grado 2 | Grado 2 y estandarización | JSON (propuesto) |
| Red neuronal (ANN) | Perceptrón multicapa | 2 capas ocultas pequeñas (por ejemplo 16 y 8 neuronas), parada temprana con validación del bloque de entrenamiento | `.keras` (`PCAL-14`) |
| Random Forest | Árboles | 200 árboles, profundidad limitada | Por definir (`PA-54`) |
| SVM (regresión) | Núcleo RBF | Estandarización obligatoria; `C` y `epsilon` fijos | Por definir (`PA-54`) |
| AdaBoost | Ensamble | 100 estimadores sobre árboles poco profundos | Por definir (`PA-54`) |

Reglas comunes: configuración **fija y documentada** por modelo (sin ajuste automático de hiperparámetros en la primera versión), variables escaladas cuando el modelo lo exige, **semilla aleatoria fija** y mostrada, y cualquier ajuste futuro hecho solo con datos de entrenamiento. **Modelos mínimos de la primera versión (propuesto, `Q-11`):** regresión lineal múltiple y red neuronal, que son los de la historia HU-4.3.2; los demás se agregan sin rediseñar (la lista es abierta).

### 2.6 Qué es una "intercalibración"

Si la referencia es otra estación de bajo costo, el resultado **no es una calibración contra un patrón**, sino una intercalibración: se aprende a imitar a otro sensor. Esto se indica en la pantalla y se documenta la precisión conocida de la referencia (nota de riesgo de la especificación). La plataforma no valida la calidad de la referencia: la elige el investigador.

---

## 3. Salidas y gráficas

Por cada modelo, una gráfica con: valores **crudos** frente a la referencia (un marcador), valores **calibrados** frente a la referencia (otro marcador), la **diagonal g(x) = x**, el **R² calibrado** y el **R² crudo** rotulados, título del modelo, leyenda, ejes con unidades y **la misma escala en ambos ejes** (para que la diagonal se vea a 45°). Convención: referencia en el eje x, lecturas del sensor en el eje y. La gráfica se puede descargar.

Los resultados no se guardan (`PCAL-13`): al salir de la vista se pierden, y la pantalla lo avisa antes de salir si hay un modelo sin descargar.

---

## 4. Métricas y valores de referencia (HU-4.1.2)

### 4.1 Métricas de precisión (sobre el conjunto de prueba)

| Métrica | Qué mide | Cómo se calcula | Por qué |
|---------|----------|-----------------|---------|
| **R² contra la diagonal** | Cercanía a g(x) = x | 1 − SSres/SStot, comparando cada valor directamente con su referencia (no el cuadrado de la correlación) | Es lo que pide el documento fuente. Puede ser negativo en datos crudos muy alejados de la diagonal |
| **RMSE** | Tamaño típico del error | Raíz del error cuadrático medio, en las unidades de la variable | R² no dice cuántos µg/m³ se equivoca el modelo y depende del rango de los datos |
| **MAE** | Error medio absoluto | En las unidades de la variable | Menos sensible a picos que el RMSE |
| **Sesgo medio** | Subestima o sobrestima en promedio | Media de (calibrado − referencia), con signo | R² no distingue error sistemático |
| **Pendiente del ajuste calibrado** | Encogimiento hacia la media | Pendiente de la recta de los calibrados frente a la referencia | Un buen modelo suele quedar con pendiente menor que 1; sirve para interpretar el R² |

El **R² crudo** se calcula igual y se muestra junto al calibrado para ver cuánto mejoró el sensor. `PCAL-12` pide el R² de los datos calibrados; el RMSE, el MAE y el sesgo son complementos que el director debe confirmar.

### 4.2 Métricas de costo computacional

| Métrica | Cómo se mide |
|---------|--------------|
| Tiempo de entrenamiento | Segundos de reloj durante el entrenamiento del modelo |
| Memoria máxima | Pico de memoria del proceso durante el entrenamiento |
| Tamaño del modelo descargado | Bytes del archivo exportado |
| Tiempo de predicción | Milisegundos por 1.000 predicciones (relevante si el modelo llegara a correr en un microcontrolador) |

Límite de la plataforma: el entrenamiento debe poder correr en la máquina del proyecto en **minutos, no horas** (`SPK-06`) y respetar el tope de memoria (`RNF-11`).

### 4.3 Valores de aceptación: opciones

Como `PCAL-11` no fija un valor de R², se ofrecen dos formas de cumplir HU-4.1.2:

| Opción | Descripción | Observación |
|--------|-------------|-------------|
| **A. Sin umbral** (la vigente) | La plataforma muestra las métricas y el investigador decide | Coincide con `PCAL-11`; los criterios de éxito del objetivo 4 se redactan sin número |
| B. Valores de referencia orientativos (**propuesto**) | La plataforma señala, sin bloquear nada, si el modelo cumple: R² calibrado ≥ 0,75 **y** R² calibrado mayor que el crudo **y** sesgo medio (en valor absoluto) pequeño frente al RMSE | Los números son una propuesta para discutir con Ambiental; no vienen de las fuentes del proyecto |

Una advertencia que aparece con cualquiera de las dos: **un R² calibrado muy alto con un R² crudo muy bajo es sospechoso** (puede venir de las variables auxiliares, de sobreajuste o de fuga de información). La pantalla lo señala; opcionalmente se entrena un modelo solo con las auxiliares como comparación.

---

## 5. Cómo encaja en la arquitectura

- **Cálculo:** biblioteca de Python con scikit-learn para todos los modelos y Keras solo para la ANN, para poder exportar `.keras` (`INC-05`). Alternativa más ligera a discutir: scikit-learn para la ANN con exportación a ONNX; no cumple `.keras` tal cual.
- **Ejecución:** un proceso *worker* aparte, con **límite de memoria** (`RNF-11`), cola persistente, cancelación y estados `Queued → Training → Completed / Error / Canceled` (`ADR-0010`, `SPK-05`). La Épica 4 es lo que obliga a tener el *worker*: el desvío temporal de las descargas (`ADR-0022`) no sirve para entrenar.
- **Endpoints (propuesta):** crear una calibración (devuelve un identificador), consultar el estado y el avance, cancelar, obtener resultados y descargar el modelo elegido. Los resultados viven en memoria o en un almacenamiento temporal con vencimiento corto, para no incumplir `PCAL-13`.
- **Datos de entrada:** se leen de las lecturas ya almacenadas (el emparejamiento por minuto se calcula en la base de datos). No se capturan datos nuevos.
- **Trazabilidad:** aunque no se guarde el historial, cada resultado mostrado incluye las variables, los modelos, la configuración, la semilla y el periodo usados, para poder repetirlo.

---

## 6. Riesgos

| Riesgo | Efecto | Mitigación propuesta |
|--------|--------|----------------------|
| Referencia de bajo costo o en otro lugar | El resultado es una intercalibración; diferencias por ubicación se confunden con error del sensor | Rotularlo en pantalla; recomendar co-ubicación cuando se pueda |
| Pocos datos o periodos cortos | Modelos sobreajustados o poco representativos | Mínimo de pares y de duración; avisos |
| División aleatoria o evaluación sobre entrenamiento | R² inflado | División por bloques de tiempo; evaluar siempre sobre prueba |
| Variables auxiliares que filtran la referencia | Resultado inválido | Mostrar la estación de origen y advertir |
| ANN y `.keras` pesados en la máquina del proyecto (ARM) | No arranca o consume la memoria | Probar en la VM antes de comprometerse (`SPK-06`); límite de memoria del *worker* |
| Sin datos reales todavía | No se puede validar la metodología | Probar el flujo con datos del simulador y esperar semanas de datos reales |

---

## 7. Preguntas para el director y Ambiental

Cada una con la recomendación de este borrador. Las marcadas ★ bloquean el avance.

| # | Pregunta | Recomendación | Código |
|---|----------|---------------|--------|
| 1 ★ | ¿Qué modelos son el **mínimo de la primera versión**? ¿Entra ElasticNet? | Regresión lineal múltiple y red neuronal primero; el resto después | `Q-11`, `PA-52`, `PCAL-09` |
| 2 ★ | ¿Se fijan **valores de referencia** (R², RMSE) o se deja sin umbral como en `PCAL-11`? | Sin umbral como compuerta; opción B solo como señal visual | `PC-17`, `PCAL-11` |
| 3 ★ | ¿Qué **formato de descarga** tienen los modelos que no son redes neuronales? | Coeficientes en JSON para los lineales; `joblib` para los de scikit-learn con aviso de que solo sirve en Python | `Q-13`, `PA-54` |
| 4 | ¿Qué significa "subir el modelo y calibrar las estaciones"? ¿Se carga en el microcontrolador? | Aclararlo: determina el formato y el tamaño máximo del modelo | `Q-14` |
| 5 | ¿El R² se calcula sobre un conjunto de **prueba**? ¿Se aceptan RMSE, MAE y sesgo como complemento? | Sí a ambas | `PA-52`, `PCAL-10` |
| 6 | ¿Cómo se reporta el **efecto de cada variable** (valor p)? | Para la regresión lineal; para los demás, importancia de variables | `PA-52` |
| 7 | En el emparejamiento por minuto, ¿se usan los minutos con **una sola lectura** y las lecturas con **marca de tiempo corregida**? | Sí a lo primero; excluir lo segundo e informar cuántas | `Q-17` |
| 8 | ¿Cuál es la **variable prioritaria** y el periodo mínimo de co-ubicación? | PM2.5 y al menos 2 semanas | `PCAL-06` |
| 9 | ¿La **estimación de variables** (F4.5) sigue en el alcance? | Dejarla para el final o retirarla | `Q-12`, `PC-18` |
| 10 | ¿Se acepta la nota de riesgo sobre la calidad de la referencia **por escrito**? | Sí | `Q-10` |

---

## 8. Qué se puede construir sin esperar respuestas

Aunque las preguntas estén abiertas, hay trabajo que no se pierde con ninguna respuesta:

1. **Alineación por minuto de series de dos estaciones** (HU-4.2.2): lógica pura sobre lecturas ya almacenadas.
2. **Cálculo de métricas** (R² contra la diagonal, RMSE, MAE, sesgo, pendiente) con pruebas contra casos conocidos.
3. **División por bloques de tiempo** y avisos de rango.
4. **Prototipo de regresión lineal** sobre datos del simulador para validar el flujo de extremo a extremo.

Lo que **sí** debe esperar: el *worker* con límite de memoria (necesita Docker y `SPK-05`), la ANN con `.keras` (necesita `SPK-06` en la máquina real), el formato de descarga de los demás modelos y los valores de aceptación.
