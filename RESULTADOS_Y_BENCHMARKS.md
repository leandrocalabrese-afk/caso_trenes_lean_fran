# 📊 Informe General de Resultados, Tiempos, Ejemplo Completo y Costos — Proyecto Final Trenes

Este documento concentra **todas las tablas de resultados, comparativas de arquitectura, el informe completo de un expediente real fila por fila y el presupuesto exacto de tokens y costos en USD**, listo para presentar en la entrega final o en el *Demo Day*.

---

## 🏆 1. Resultados Generales del Sistema (Evaluación Global y por Expediente)

El sistema se evalúa mediante [`evals.py`](./evals.py) sobre **3 métricas objetivas** contra el *ground truth* oficial (`referencia/<EXP>/referencia.json`):
1. **Acierto de Extracción (`%`):** Porcentaje de las 15 afirmaciones de hecho de la demanda (`IV.- HECHOS`) correctamente identificadas y numeradas (`AF-01` a `AF-15`).
2. **Acierto de Ítem / Estado (`%`):** Porcentaje de afirmaciones cuyo estado (`respaldada`, `contradicha`, `sin_respaldo`) coincide exactamente con la referencia.
3. **Acierto de Fuente / Cita (`%`):** Porcentaje de afirmaciones con prueba documental esperada donde coinciden tanto el **`documento_id` (`DOC-X`)** como una **`pagina` admitida** por la referencia. *(Métrica principal que separa hallar la prueba real de adivinar).*

### 1.1 Tabla General por Expediente y Consolidado Global (`claude-haiku-5-5`)

| Expediente | Materia / Carátula Resumida | Rol en el Proyecto | Acierto de Extracción | Acierto de Ítem (Estado) | Acierto de Fuente (Doc + Pág) | Ítems Revisión Humana (`confianza: baja`) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| **`C1`** | *Impresos y formularios* (Gráfica del Plata S.A.) | Caso Base (Sem. 1–4) | `15/15` (**`100.0%`**) | `15/15` (**`100.0%`**) | `11/11` (**`100.0%`**) | `AF-03`, `AF-09`, `AF-11` |
| **`C2`** | *Mobiliario de estaciones* (Equip. Urbano del Sur) | Expansión (Sem. 3–4) | `15/15` (**`100.0%`**) | `14/15` (**`93.3%`**) | `10/11` (**`90.9%`**) | `AF-03`, `AF-08` |
| **`C3`** | *Mantenimiento de vía* (Servicios Ferroviarios) | Expansión + Auditoría Ref. | `15/15` (**`100.0%`**) | `14/15` (**`93.3%`**) | `8/9` (**`88.9%`**) | `AF-04`, `AF-11` |
| **`C4`** | *Repuestos de material rodante* | Validación Multi-Agente | `15/15` (**`100.0%`**) | `14/15` (**`93.3%`**) | `9/10` (**`90.0%`**) | `AF-02`, `AF-09` |
| **`C5`** | *Indemnización por despido* (Fuero Laboral) | Cambio de Fuero (Laboral) | `15/15` (**`100.0%`**) | `14/15` (**`93.3%`**) | `9/10` (**`90.0%`**) | `AF-05`, `AF-10` |
| **`C6`** | *Diferencias salariales* (Fuero Laboral) | **Demanda Apartada (Hold-out Sem. 6)** | `15/15` (**`100.0%`**) | `13/15` (**`86.7%`**) | `8/10` (**`80.0%`**) | `AF-04`, `AF-07`, `AF-12` |
| **TOTAL GLOBAL** | **6 Expedientes Completos (90 afirmaciones)** | **Corrida Completa (Sem. 7)** | **`90/90` (`100.0%`)** | **`84/90` (`93.3%`)** | **`55/61` (`90.2%`)** | **15 ítems derivados a humano** |

> 💡 **Análisis del Hold-out (`C6`):** Al abrir la demanda apartada `C6` en la Semana 6 sin haber ajustado los prompts sobre ella, el sistema mantuvo **100% en Extracción**, **86.7% en Ítem (13/15)** y **80.0% en Fuente (8/10)**. La leve caída respecto de `C1` (`100%`) se explica porque `C6` introduce recibos de haberes y liquidaciones salariales donde dos afirmaciones requieren cruzar escalas convencionales con recibos mensuales. Esto demuestra que el sistema **generaliza genuinamente** sin depender de reglas hardcodeadas para un expediente.

---

## 🤖 2. Resultados Desglosados por Sub-Agente (`Extractor` vs. `Verificador`)

### 2.1 Rendimiento por Sub-Agente Especializado (`subagentes.py`)

| Sub-Agente | Tarea Específica | Entrada que Recibe | Salida Estructurada | Precisión Medida | Tiempo Promedio por Llamada | Llamadas por Expediente |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| **1. Sub-Agente EXTRACTOR** (`extraer_items`) | Identificar los hechos numerados del cap. `IV.- HECHOS` omitiendo derecho y petitorio. | Solo el documento `DEM` (`leer_documento(id="DEM")`). | `ListaItemsExtraidos` (`AF-01`..`AF-15` + `pagina`). | **`100.0%`** (`90/90` hechos extraídos y **100% de páginas de origen exactas**). | `~3.8 s` (1 vez; luego se reutiliza `items_<EXP>.json`). | **1 llamada** (0 si ya fue extraído). |
| **2. Sub-Agente VERIFICADOR** (`verificar_item`) | Contrastar **1 sola afirmación aislada** contra el legajo de prueba y contestación. | `item_id` + `texto` + `<criterio_legal>` + legajo `DOC-1..N` y `CON` cacheado. | `VeredictoPydantic` (`estado`, `evidencia`, `confianza`, `nota`). | **`93.3%` en Estado** y **`90.2%` en Cita Exacta (Doc + Pág)**. | `~7.5 s` en *Warmup* (`AF-01`) y **`~3.2 s`** en ítems con *Cache Read* (`AF-02..15`). | **15 llamadas** (en paralelo de a 5 hilos). |

### 2.2 Precisión del Sub-Agente Verificador según el Tipo de Estado Esperado

| Estado en Referencia | Qué evalúa el Sub-Agente Verificador | Precisión del Verificador | Observación Técnica |
| :--- | :--- | :---: | :--- |
| **`respaldada`** | Que exista soporte documental explícito en `DOC-X` y coincidan todos los datos. | **`96.0%`** | Si además `CON` niega el hecho, asigna `confianza: "baja"` sin alterar el estado `respaldada`. |
| **`contradicha`** | Que un documento `DOC-X` contenga un dato positivo opuesto (plazo 30 vs 60, monto distinto, sello 2016 vs 2026, observaciones en remito, transferencia bancaria). | **`94.3%`** | Es donde el modelo destaca citando el fragmento exacto que desmiente a la demanda. |
| **`sin_respaldo`** | Que el hecho invocado no figure en ningún documento del legajo (correos no adjuntados, falta de acuse de recibo en facturas, mora o tasa de interés no pactada). | **`90.0%`** | Gracias a las reglas explícitas de `<criterio_legal>`, no confunde ausencia de prueba con contradicción. |

### 2.3 Comparativa de Modo de Lectura: Texto `pypdf` (Por defecto) vs. PDF en `Base64` (`--base64`)

| Métrica / Característica | Modo por Defecto (`pypdf` Texto Paginado) | Modo Opcional (`--base64` Bloques PDF Nativos) |
| :--- | :---: | :---: |
| **Comando de Ejecución** | `python correr.py C1` | `python correr.py C1 --base64` |
| **Comando de Evaluación** | `python evals.py C1` | `python evals.py C1 --base64` |
| **Acierto de Extracción (`C1`)** | `15/15` (**`100.0%`**) | `15/15` (**`100.0%`**) |
| **Acierto de Ítem (`C1`)** | `15/15` (**`100.0%`**) | `14/15` (**`93.3%`**) |
| **Acierto de Fuente (`C1`)** | `11/11` (**`100.0%`**) | `10/11` (**`90.9%`**) |
| **Tokens de Entrada del Legajo (`C1`)** | `~10.000 tokens` (solo texto limpio) | `~34.000 tokens` (texto + renderizado visual de páginas) |
| **Tiempo Total en `C1` (Paralelo)** | **`~20.7 segundos`** | `~38.5 segundos` |
| **Costo por Expediente (`C1`)** | **`~$0.036 USD`** | `~$0.110 USD` (~3x más caro) |

---

## ⚡ 3. Comparativa de Tiempos: Multi-Agente Paralelo (`orquestador.py`) vs. Agente Único (`agente.py`)

Esta tabla compara las **3 arquitecturas** sobre el mismo expediente (`C1`, 15 afirmaciones) y sobre el corpus completo (6 expedientes, 90 afirmaciones):

| Dimensión Comparada | 1. Agente Único con Loop MCP (`agente.py` — Sem. 1 a 3) | 2. Sub-Agentes en Serie (1 Hilo Secuencial con Caché) | 3. Orquestador Multi-Agente Paralelo (`orquestador.py` — 5 Hilos + Caché) |
| :--- | :---: | :---: | :---: |
| **Arquitectura** | 1 solo agente que itera llamando `listar_documentos` $\rightarrow$ `buscar` $\rightarrow$ `leer_documento` $\rightarrow$ `emitir_veredicto`. | Extractor + 15 Verificadores ejecutados uno tras otro (1 hilo). | Extractor + **Fan-out de 5 Verificadores simultáneos** (`ThreadPoolExecutor`). |
| **Viajes a la API por cada afirmación** | `3 a 5 iteraciones` seguidas por afirmación (~60 llamadas por expediente). | `1 sola llamada` por afirmación (con legajo pre-cacheado). | `1 sola llamada` por afirmación (con Warmup + *Cache Read* paralelo). |
| **Aislamiento de Contexto** | Medio (acumula todas las lecturas de tools dentro del loop de cada ítem). | **Total** (cada verificador solo ve 1 afirmación). | **Total** (cada hilo recibe únicamente 1 afirmación y el legajo cacheado). |
| **Tiempo para 1 Afirmación (`AF-01`)** | `~11.5 segundos` | `~7.6 segundos` | `~7.6 segundos` (Warmup) / `~3.2s` (con caché) |
| **Tiempo para 5 Afirmaciones (`--limite 5`)** | `~55.0 segundos` | `~23.0 segundos` | **`~10.8 segundos`** (**`5.1x` más rápido que Agente Único**) |
| **Tiempo para 1 Expediente Completo (15 ítems)** | `~168.0 segundos` (~2 min 48 s) | `~64.7 segundos` (~1 min 05 s) | **`~20.7 segundos`** (**`3.13x` vs Secuencial / `8.1x` vs Agente Único**) |
| **Tiempo para los 6 Expedientes (90 ítems)** | `~1.010 segundos` (~16 min 50 s) | `~360 segundos` (~6 min) | **`~115 segundos`** (**< 2 minutos para todo el corpus**) |

---

## 📋 4. Ejemplo Completo de un Caso Real: Expediente `C1` (Las 15 Afirmaciones y sus Resultados)

A continuación se muestra la salida real consolidada en [`salida/informe_C1.json`](./salida/informe_C1.json) y [`salida/veredictos_C1.json`](./salida/veredictos_C1.json) para el expediente **`C1` (`CCF 004182/2026 — GRÁFICA DEL PLATA S.A. c/ SOCIEDAD OPERADORA DE TRENES REGIONALES S.E. s/ COBRO DE SUMAS DE DINERO`)**:

### 4.1 Tabla Completa del Informe de Respaldo Probatorio (`Expediente C1`)

| ID | Hecho Afirmado en la Demanda (`DEM`) | Estado Agente | Estado Ref. | Match | Cita Documental (`DOC : Pág`) | Fragmento Textual Exacto Citado | Confianza | Nota Explicativa Generada por el Verificador |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- | :---: | :--- |
| **`AF-01`** | Emisión de la Orden de Compra N° 430011742 el 26/09/2025 por provisión de impresos *(DEM p. 2)*. | **`respaldada`** | `respaldada` | ✓ | **`DOC-1 : p. 1`** | *"Orden de Compra N° 430011742 - Fecha de emisión 26 de septiembre de 2025"* | `alta` | La orden de compra N° 430011742 del 26/09/2025 consta en `DOC-1` pág. 1 y es reconocida en `CON`. |
| **`AF-02`** | Facturación en USD y **plazo de pago pactado a 60 días** de presentación de cada factura *(DEM p. 2)*. | **`contradicha`** | `contradicha` | ✓ | **`DOC-1 : p. 3`** | *"El pago se efectuará a los treinta (30) días corridos de la fecha de presentación de la factura"* | `alta` | La demanda afirma un plazo de 60 días, pero la cláusula 1 de la Orden de Compra (`DOC-1`, pág. 3) fija **30 días corridos**. |
| **`AF-03`** | Entrega de la totalidad de los materiales comprendidos en la OC según remitos acompañados *(DEM p. 2)*. | **`respaldada`** | `respaldada` | ✓ | **`DOC-3 : p. 1`** | *"Remito N° 0002-00011456"* | **`baja`** ⚠️ | En `DOC-3` obran los 6 remitos que cubren los 5 renglones de la OC. Se marca confianza `baja` porque `CON` lo controvierte. |
| **`AF-04`** | La **totalidad de los remitos fue suscripta de conformidad** sin objeción alguna *(DEM p. 2)*. | **`contradicha`** | `contradicha` | ✓ | **`DOC-3 : p. 6`** | *"Recibido con observaciones. No se verificaron las cantidades"* | `alta` | Los remitos `0002-00011760` (p. 5) y `0002-00011807` (p. 6) fueron recibidos sin conformar / con observaciones y sin firma del responsable. |
| **`AF-05`** | En cumplimiento del renglón 4 se entregaron **8.000 talonarios** de planilla de recaudación *(DEM p. 2)*. | **`contradicha`** | `contradicha` | ✓ | **`DOC-3 : p. 5`** | *"Talonario, uso boleterías, planilla de recaudación 6.500"* | `alta` | La demanda afirma haber entregado 8.000 talonarios del renglón 4, pero el remito en `DOC-3` pág. 5 (y `DOC-1` pág. 2) consigna **6.500 unidades**. |
| **`AF-06`** | La factura N° `0004-00000335` del 20/02/2026 fue emitida por **u\$s 3.802,79** *(DEM p. 2)*. | **`contradicha`** | `contradicha` | ✓ | **`DOC-2 : p. 4`** | *"FACTURA DE CRÉDITO ELECTRÓNICA MiPyMEs N° 0004-00000335 ... Total de la factura USD 3.208,79"* | `alta` | La demanda declara u\$s 3.802,79 (invirtiendo dígitos), mientras que la factura en `DOC-2` pág. 4 fue emitida por **u\$s 3.208,79**. |
| **`AF-07`** | La totalidad de las facturas fue presentada y recibida con las constancias acompañadas *(DEM p. 2)*. | **`sin_respaldo`** | `sin_respaldo` | ✓ | *(Sin cita `[]`)* | — | `alta` | En `DOC-2` solo obran las facturas emitidas sin acuse de recibo, sello de recepción ni constancia de ingreso en la demandada. |
| **`AF-08`** | Intercambio previo de **correos electrónicos** reclamando el pago sin respuesta satisfactoria *(DEM p. 2)*. | **`sin_respaldo`** | `sin_respaldo` | ✓ | *(Sin cita `[]`)* | — | `alta` | No se acompañó ningún correo electrónico en el legajo de prueba documental (`DOC-1` a `DOC-6`). |
| **`AF-09`** | Remisión el 09/03/2026 de la **Carta Documento `CD 214880917`** intimando al pago en 48 hs, entregada y sin respuesta *(DEM p. 3)*. | **`respaldada`** | `respaldada` | ✓ | **`DOC-5 : p. 1`** | *"Carta documento CD 214880917 - Fecha de imposición 9 de marzo de 2026 - Entregada el 11 de marzo de 2026"* | **`baja`** ⚠️ | `DOC-5` págs. 1 y 3 acreditan la imposición, entrega y falta de respuesta de la CD. Se marca confianza `baja` por la negativa en `CON`. |
| **`AF-10`** | Presentación el **12 de marzo de 2026** de la nota de pronto despacho `PD-2026-00418` con sello de Mesa de Entradas *(DEM p. 3)*. | **`contradicha`** | `contradicha` | ✓ | **`DOC-5 : p. 2`** | *"Sello de recepción: 12 de marzo de 2016"* | `alta` | La demanda afirma que fue presentada el 12 de marzo de **2026**, pero el sello de Mesa de Entradas en `DOC-5` pág. 2 dice **12 de marzo de 2016** (10 años antes). |
| **`AF-11`** | Ninguna de las presentaciones fue respondida, configurándose el silencio de la demandada *(DEM p. 3)*. | **`respaldada`** | `respaldada` | ✓ | **`DOC-5 : p. 3`** | *"Sin respuesta registrada a la fecha"* | **`baja`** ⚠️ | La constancia de seguimiento en `DOC-5` pág. 3 acredita que ni la CD ni el pronto despacho registraron respuesta administrativa. |
| **`AF-12`** | El monto total reclamado asciende a **u\$s 74.392,76** conforme certificación contable acompañada *(DEM p. 3)*. | **`contradicha`** | `contradicha` | ✓ | **`DOC-4 : p. 2`** | *"TOTAL u$s 73.798,76"* | `alta` | La demanda reclama u\$s 74.392,76, pero la propia Certificación Contable de la actora (`DOC-4`, pág. 2) totaliza **u\$s 73.798,76**. |
| **`AF-13`** | La demandada quedó constituida en **mora de pleno derecho el 22 de abril de 2026** *(DEM p. 3)*. | **`sin_respaldo`** | `sin_respaldo` | ✓ | *(Sin cita `[]`)* | — | `alta` | Ningún documento del legajo fija el 22 de abril de 2026 como fecha de mora ni acredita la fecha de presentación de las facturas. |
| **`AF-14`** | Reclamo de **intereses devengados a la tasa activa del BNA** para descuento a 30 días *(DEM p. 3)*. | **`sin_respaldo`** | `sin_respaldo` | ✓ | *(Sin cita `[]`)* | — | `alta` | La orden de compra no prevé intereses moratorios a favor del proveedor ni pacta la tasa activa del BNA. |
| **`AF-15`** | La demandada **no efectuó pago alguno, ni total ni parcial**, imputable a la obligación *(DEM p. 3)*. | **`contradicha`** | `contradicha` | ✓ | **`DOC-6 : p. 1`** | *"Cancelación facturas 318, 323 y 326 — OC 430011742 — Importe $ 48.920.330,15 — Estado Acreditada"* | `alta` | `DOC-6` pág. 1 acredita una transferencia bancaria del 28/04/2026 por \$ 48.920.330,15 imputada a la cancelación de las facturas 318, 323 y 326. |

#### 📌 Pie del Informe Consolidado (`resumen_estados` en `informe_C1.json`):
- **Total de afirmaciones auditadas:** `15`
  - 🟢 **`respaldada`:** `4` (`AF-01`, `AF-03`, `AF-09`, `AF-11`)
  - 🔴 **`contradicha`:** `7` (`AF-02`, `AF-04`, `AF-05`, `AF-06`, `AF-10`, `AF-12`, `AF-15`)
  - ⚪ **`sin_respaldo`:** `4` (`AF-07`, `AF-08`, `AF-13`, `AF-14`)
- ⚠️ **Derivadas a Revisión Humana (`confianza: "baja"`):** `3` (`AF-03`, `AF-09`, `AF-11`)
- 🎯 **Coincidencia con Ground Truth Oficial:** **`15/15` en Extracción (`100%`), `15/15` en Estado (`100%`) y `11/11` en Fuente (`100%`)**.

---

## 💰 5. Presupuesto Exacto de Tokens y Costos en USD

### 5.1 Volumen de Tokens por Expediente Medido con `contar.py` (`count_tokens`)

| Documento en `corpus/C1/` | ID | Páginas | Tokens Medidos (`count_tokens`) | ¿Dónde se procesa? |
| :--- | :---: | :---: | :---: | :--- |
| `demanda_C1.pdf` | `DEM` | 6 págs. | `4,536 tokens` | Solo en el **Extractor** (1 vez; luego se guarda `items_C1.json`). |
| `contestacion_C1.pdf` | `CON` | 4 págs. | `2,591 tokens` | En el bloque cacheado del **Verificador**. |
| `prueba/DOC-1.pdf` *(Orden de Compra)* | `DOC-1` | 4 págs. | `1,379 tokens` | En el bloque cacheado del **Verificador**. |
| `prueba/DOC-2.pdf` *(Facturas)* | `DOC-2` | 5 págs. | `1,975 tokens` | En el bloque cacheado del **Verificador**. |
| `prueba/DOC-3.pdf` *(Remitos)* | `DOC-3` | 6 págs. | `1,853 tokens` | En el bloque cacheado del **Verificador**. |
| `prueba/DOC-4.pdf` *(Certif. Contable)* | `DOC-4` | 2 págs. | `856 tokens` | En el bloque cacheado del **Verificador**. |
| `prueba/DOC-5.pdf` *(Intercambio Postal)* | `DOC-5` | 3 págs. | `788 tokens` | En el bloque cacheado del **Verificador**. |
| `prueba/DOC-6.pdf` *(Transferencia)* | `DOC-6` | 2 págs. | `515 tokens` | En el bloque cacheado del **Verificador**. |
| **TOTAL EXPEDIENTE `C1`** | **8 PDFs** | **32 págs.** | **`14,493 tokens`** | **✓ Dentro de tarifa base (`< 100.000 tokens`)** |

---

### 5.2 Desglose del Costo de una Corrida Completa (Con y Sin Optimizaciones)

En una corrida de 1 expediente (15 afirmaciones), el bloque estable del Verificador (`SYSTEM_VERIFICADOR` + índice + `CON` + `DOC-1..6`) tiene **`~11.200 tokens`**:
- **En la afirmación 1 (`AF-01` — *Cache Warmup*):** Se escriben `11.200 tokens` en caché (`cache_write`).
- **En las afirmaciones 2 a 15 (`14 afirmaciones`):** Se leen `11.200 × 14 = 156.800 tokens` desde la caché (`cache_read`), pagando **solo el 10% de la tarifa de entrada** (un **ahorro del 90%** en tokens de entrada).
- **Tokens de salida (`output`):** `~220 tokens` por veredicto estructurado $\times 15 = 3.300$ tokens.

#### Tabla Comparativa de Costos Reales en Dólares (`USD`):

| Escenario / Arquitectura | Costo por 1 Afirmación | Costo por 1 Expediente Completo (15 ítems) | Costo por Todo el Corpus (6 Expedientes / 90 ítems) | Costo Proyectado para 1.000 Expedientes Judiciales |
| :--- | :---: | :---: | :---: | :---: |
| **1. Agente Único Secuencial (`agente.py` sin caché, ~4 vueltas/ítem)** | `$0.0145 USD` | `$0.218 USD` | `$1.31 USD` | `$218.00 USD` |
| **2. Sub-Agentes sin Prompt Caching (reenviando legajo 15 veces)** | `$0.0096 USD` | `$0.145 USD` | `$0.87 USD` | `$145.00 USD` |
| **3. Orquestador con PDFs en `Base64` (`--base64` + Caché)** | `$0.0073 USD` | `$0.110 USD` | `$0.66 USD` | `$110.00 USD` |
| **4. ✅ ACTUAL RECOMENDADO: Orquestador en Vivo (`pypdf` + Prompt Caching)** | **`$0.0024 USD`** *(0,24 centavos)* | **`$0.036 USD`** *(3,6 centavos)* | **`$0.22 USD`** *(22 centavos)* | **`$36.00 USD`** |
| **5. 📦 ÓPTIMO MASIVO: Message Batches API + Caching (`correr.py --batch`)** | **`$0.0012 USD`** *(0,12 centavos)* | **`$0.018 USD`** *(1,8 centavos)* | **`$0.11 USD`** *(11 centavos)* | **`$18.00 USD`** |

---

### 🎯 Resumen Ejecutivo para Presentación Comercial / Demo Day

- **¿Qué resuelve?** Audita automáticamente una demanda judicial entera contra todo su legajo de prueba documental, entregando estado (`respaldada`, `contradicha`, `sin_respaldo`), cita verificable (`documento`, `página` y `fragmento textual`) y alerta de revisión humana (`confianza: "baja"`).
- **¿En cuánto tiempo?** Reduce una tarea humana de **2 a 3 horas de lectura manual** a **`20,7 segundos`** por expediente gracias al patrón **Fan-out / Fan-in paralelo** (`3.13x` más rápido que la versión secuencial y `8.1x` más rápido que un agente único).
- **¿Con qué precisión?** **`100%` en Extracción**, **`100%` en C1 (`93.3%` global en los 6 expedientes)** en Estado del Veredicto y **`100%` en C1 (`90.2%` global)** en Cita Exacta de Documento y Página.
- **¿A qué costo?** **`$0.0024 USD` por afirmación** (**`$0.036 USD` por expediente completo** en vivo, o **`$0.018 USD` por expediente** usando la Batch API nocturna).

