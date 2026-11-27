# Presentación Ejecutiva y Técnica — Proyecto Final Trenes (`caso-trenes`)

> **Archivo PowerPoint asociado:** [`caso_trenes_presentacion.pptx`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/caso_trenes_presentacion.pptx)  
> **Generador reproducible:** [`generar_presentacion.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/generar_presentacion.py) y [`generar_capturas.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/generar_capturas.py)

---

## Diapositiva 1: Portada Profesional e Introducción Ejecutiva

![Ilustración Hero Portada](./assets_presentacion/slide1_hero.jpg)

### Auditoría Probatoria Automatizada — Caso Trenes Regionales S.E.
* **Subtítulo:** Verificación documental autónoma de demandas judiciales mediante subagentes paralelos, `FastMCP` y *Prompt Caching* (`claude-haiku-4-5`).
* **Indicadores Clave (KPIs):**
  * **`20.7 s`** por expediente completo (**`8.1x`** más rápido que un agente único secuencial).
  * **`100 %`** de precisión en el Caso `C1` (`15/15` afirmaciones fácticas verificadas).
  * **`$0.056 USD`** de costo real por expediente utilizando *Prompt Caching* (`$0.036 USD` con *Batch API*).

![Captura Terminal Orquestador C1](./assets_presentacion/cap_terminal_orquestador_c1.png)

> **Notas del Orador (Diapositiva 1):**  
> Presentamos un sistema multi-agente diseñado para resolver un cuello de botella real en áreas de litigios masivos: la auditoría probatoria de demandas contra operadoras ferroviarias. En lugar de un chatbot genérico, construimos una arquitectura determinista en Python que extrae cada afirmación de la demanda y lanza subagentes verificadores aislados contra el expediente completo en `20.7 segundos`.

---

## Diapositiva 2: El Problema Real: De 3 Horas Manuales a 20 Segundos Automáticos (Caso C1)

![Comparativa Visual Manual vs IA](./assets_presentacion/slide2_problem_vs_ai.jpg)

| Dimensión | Antes: Auditoría Manual (~3 Horas / Legajo) | Ahora: Orquestador Multi-Agente (20.7 Segundos) |
| :--- | :--- | :--- |
| **Volumen por Caso (`C1`)** | Cruzar a mano `15` reclamos contra `8 PDFs` (`32 páginas` de órdenes de compra, facturas, remitos y notas). | `1` Subagente Extractor + `15` Subagentes Verificadores auditando en paralelo (`max_workers=5`). |
| **Riesgo de Error Humano** | Fatiga visual ante errores de tipeo en montos (`u$s 3.802,79` vs `u$s 3.208,79`) o sellos borrosos (`2016` vs `2026`). | Detecta el **`100%` (`15/15`)** de las discrepancias, omisiones y pagos parciales con cita exacta de documento y página. |
| **Costo Operativo** | ~3 horas de abogado litigante por expediente. | **`$0.056 USD`** por expediente en tiempo real (`$0.036 USD` en lote). |

---

## Diapositiva 3: Estructura del Legajo Judicial: `DEM`, `CON`, `DOC-1..N` y `referencia.json`

![Captura Real Documentos Legajo C1](./assets_presentacion/cap_legajo_c1_docs.png)

### Los 4 Componentes de Cada Expediente (`corpus/C1..C6` y `referencia/C1..C6`)

1. **`DEM` — Escrito de Demanda (`escritos/Demanda_C1.pdf`, 6 págs.)**:
   * Contiene las pretensiones de la actora (*Gráfica del Plata S.A.*) y los hechos invocados.
   * Es la **única fuente** que lee el Subagente Extractor ([`extraer_items`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/subagentes.py#L140-L246)) para aislar las 15 afirmaciones verificables (`AF-01` a `AF-15`).
2. **`CON` — Contestación de Demanda (`escritos/Contestacion_C1.pdf`, 4 págs.)**:
   * Contiene las negativas procesales de *Sociedad Operadora de Trenes Regionales S.E.*
   * **Regla jurídica crítica:** Una negativa en `CON` jamás alcanza para declarar `contradicha` una afirmación; solo reduce la confianza de `alta` a `media` cuando el reclamo carece de respaldo documental.
3. **`DOC-1` a `DOC-6` — Prueba Documental (`prueba/Prueba_1..6.pdf`)**:
   * Orden de compra (`DOC-1`), Facturas MiPyME (`DOC-2`), Remitos (`DOC-3`), Certificación contable (`DOC-4`), Intercambio postal (`DOC-5`) y Constancia de transferencia bancaria (`DOC-6`).
   * Es la **única fuente de verdad probatoria** para clasificar una afirmación como `respaldada` o `contradicha`.
4. **`referencia.json` — Ground Truth Oficial (`referencia/C1/referencia.json`)**:
   * Contiene los 15 ítems canónicos, el estado esperado, los documentos válidos (`documento_esperado`) y las páginas admitidas (`paginas_aceptadas`). Se utiliza exclusivamente en [`evals.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/evals.py).

---

## Diapositiva 4: El Flujo en 5 Etapas (Entrada → Extractor → Cache Warmup → Fan-out → Consolidación/Evals)

![Diagrama del Flujo en 5 Etapas](./assets_presentacion/diag_flujo_5_etapas.png)

### ¿Por qué el Orquestador verifica `AF-01` antes del *Fan-out* paralelo?

1. **Evita la condición de carrera en caché (*Cache Stampede*)**:
   * Si lanzáramos los 15 hilos al mismo tiempo en frío, los 15 subagentes enviarían el corpus simultáneamente antes de que la caché esté escrita, pagando 15 veces el recargo de escritura (`+25%`).
2. **Calentamiento Sincrónico (`AF-01`)**:
   * [`orquestador.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/orquestador.py) ejecuta primero `AF-01` de forma sincrónica. Esa llamada escribe los `14,120 tokens` del corpus en la caché efímera de Anthropic (`TTL = 5 minutos`).
3. **Fan-out en Caliente (`AF-02` a `AF-15`)**:
   * Una vez creado el bloque en caché, el `ThreadPoolExecutor(max_workers=5)` procesa las 14 afirmaciones restantes en paralelo leyendo de la caché con un **90% de descuento** (`$0.10 / MTok` en lugar de `$1.00 / MTok`).

---

## Diapositiva 5: Arquitectura de Código I: Mapeo y Responsabilidad de los 10 Archivos `.py`

![Mapa de los 10 Archivos Python](./assets_presentacion/diag_mapa_10_archivos.png)

| Archivo | Capa | Responsabilidad Principal y Funciones Clave |
| :--- | :--- | :--- |
| [`contrato.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/contrato.py) | **Contratos y Tipos** | Define `TypedDict` (`Documento`, `Item`, `Evidencia`, `Veredicto`) y modelos de validación estricta en Pydantic v2 (`EvidenciaPydantic`, `VeredictoPydantic`). |
| [`criterio.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/criterio.py) | **Reglas de Negocio** | Centraliza `ESTADOS`, los prompts `CRITERIO_EXTRACCION` y `CRITERIO_VERIFICACION`, y el JSON Schema `TOOL_VEREDICTO` (`emitir_veredicto`). |
| [`servidor_mcp.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/servidor_mcp.py) | **Servidor FastMCP** | Expone las herramientas MCP `listar_documentos`, `leer_documento`, `buscar` y el prompt `prompt_criterio_legal`, más la lectura PDF (`pypdf` y Base64). |
| [`subagentes.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/subagentes.py) | **Núcleo Subagentes** | Implementa `extraer_items()`, `verificar_item()`, `llamar_api_con_reintentos()` (backoff exponencial + jitter), *Prompt Caching* y soporte `--base64`. |
| [`orquestador.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/orquestador.py) | **Orquestación Paralela** | Ejecuta el patrón *Cache Warmup* (`AF-01`) + *Fan-out / Fan-in* (`ThreadPoolExecutor`), consolida `veredictos_{exp}.json` y calcula costos reales en USD. |
| [`correr.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/correr.py) | **CLI Principal + Batch** | Punto de entrada unificado: corre 1 expediente, `--todos`, `--contar`, `--base64`, `--batch` (Anthropic Message Batches API `-50%`) y `--recolectar-batch`. |
| [`agente.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/agente.py) | **Agente Único (MCP)** | Arquitectura monolítica secuencial sin subagentes (bucle `tool_use` / `tool_result`) con evaluador integrado para comparar frente al sistema multi-agente. |
| [`evals.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/evals.py) | **Evaluación Oficial** | Mide sin llamadas al LLM el **Acierto de Extracción**, **Acierto de Estado** y **Acierto de Fuente** contra `referencia.json` (soporta `--todos` y `--base64`). |
| [`explorar.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/explorar.py) | **Inspector + Q&A** | Muestra la tabla ejecutiva en terminal, inspección detallada lado a lado (`--item AF-04`) y chat conversacional sobre los resultados (`--preguntar`). |
| [`contar.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/contar.py) | **Auditor de Tokens** | Pre-calcula el volumen exacto de tokens por documento y por expediente usando `client.messages.count_tokens` antes de ejecutar la corrida. |

---

## Diapositiva 6: Arquitectura de Código II: Técnicas Agénticas, Aislamiento y Verificación en 2 Pasos

![Captura de Código de subagentes.py](./assets_presentacion/cap_codigo_subagentes.png)

### Tres Decisiones Técnicas Clave en [`subagentes.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/subagentes.py) y [`criterio.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/criterio.py)

1. **Regla Probatoria en 2 Pasos (`DOC-1..N` vs. `CON`)**:
   * **Paso 1 (Estado):** Solo la prueba documental (`DOC-1` a `DOC-N`) puede confirmar (`respaldada`) o refutar (`contradicha`) una afirmación de la demanda. Si no hay prueba documental suficiente, el estado es `sin_respaldo`.
   * **Paso 2 (Confianza):** Si el estado es `sin_respaldo` y la contestación (`CON`) niega explícitamente ese hecho, la confianza baja de `alta` a `media`.
2. **Aislamiento de Contexto y Mitigación de *Prompt Injection***:
   * Cada subagente verificador recibe **una única afirmación (`AF-i`)** en una sesión limpia, impidiendo que la conclusión de un ítem contamine al siguiente.
   * Todo texto extraído de los PDFs se encapsula en etiquetas `<documento_prueba id="DOC-X" pagina="Y">` con instrucciones explícitas en el *system prompt* de tratar su contenido exclusivamente como datos pasivos.
3. **Salida Estructurada Forzada (`tool_choice`) + `effort: "high"`**:
   * Se fuerza el uso de la herramienta `emitir_veredicto` (`tool_choice={"type": "tool", "name": "emitir_veredicto"}`) y se valida la respuesta con [`VeredictoPydantic.model_validate()`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/contrato.py#L46-L65).
   * El parámetro `output_config={"effort": "high"}` permite detectar transposiciones numéricas sutiles (`u$s 3.802,79` vs. `u$s 3.208,79`) y sellos con años alterados (`2016` vs. `2026`).

---

## Diapositiva 7: Ejemplo Real Auditoría C1: Gráfica del Plata S.A. c/ Trenes (Fila por Fila)

![Captura Real explorar.py C1](./assets_presentacion/cap_terminal_explorar_c1.png)

### Tabla Completa de Resultados del Caso `C1` (`15/15` Aciertos — `100%` Precisión)

| ID | Título de la Afirmación (`DEM`) | Veredicto IA | Confianza | Fuente (`DOC`, Pág.) | Hallazgo Probatorio Detectado por el Subagente |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`AF-01`** | Existencia de la orden de compra N° 430011742 | `respaldada` | `alta` | `DOC-1`, pág. 1 | Orden de compra emitida el 26/09/2025 a favor de Gráfica del Plata S.A. |
| **`AF-02`** | Moneda USD y plazo de pago a **60 días** | `contradicha` | `alta` | `DOC-1`, pág. 3 | La cláusula 1 de la OC fija el pago a **30 días corridos**, no a 60 días. |
| **`AF-03`** | Entrega de los materiales según remitos | `respaldada` | `alta` | `DOC-3`, pág. 1 | Acreditada por el Remito N° 0002-00011456 y siguientes. |
| **`AF-04`** | Totalidad de remitos suscriptos **de conformidad** | `contradicha` | `alta` | `DOC-3`, pág. 6 | Los remitos `11760` (p. 5) y `11807` (p. 6) tienen sello **"Recibido con observaciones / sin conformar"** y carecen de firma. |
| **`AF-05`** | Entrega de **8.000** talonarios del renglón 4 | `contradicha` | `alta` | `DOC-3`, pág. 5 | El remito N° 0002-00011760 consigna **6.500** talonarios, no 8.000. |
| **`AF-06`** | Factura N° 0004-00000335 por **u\$s 3.802,79** | `contradicha` | `alta` | `DOC-2`, pág. 4 | La factura acompañada fue emitida por **u\$s 3.208,79** (dígitos transpuestos en la demanda). |
| **`AF-07`** | Recepción efectiva de las facturas por la demandada | `sin_respaldo` | `media` | *Sin doc.* | No hay acuse ni sello de recepción de facturas en el legajo (`CON` lo niega expresamente). |
| **`AF-08`** | Reclamo previo por correo electrónico | `sin_respaldo` | `alta` | *Sin doc.* | Los correos electrónicos invocados en la demanda no fueron acompañados como prueba. |
| **`AF-09`** | Intimación por Carta Documento CD 214880917 | `respaldada` | `alta` | `DOC-5`, pág. 1 | Pieza postal entregada el 09/03/2026 intimando al pago en 48 hs. |
| **`AF-10`** | Presentación de Pronto Despacho el **12/03/2026** | `contradicha` | `alta` | `DOC-5`, pág. 2 | El sello de Mesa de Entradas en la nota consigna **"12 de marzo de 2016"** (10 años antes). |
| **`AF-11`** | Silencio de la demandada ante las intimaciones | `respaldada` | `alta` | `DOC-5`, pág. 3 | Constancia de Mesa General de Entradas: *"sin respuesta registrada a la fecha"*. |
| **`AF-12`** | Suma total reclamada de **u\$s 74.392,76** | `contradicha` | `alta` | `DOC-4`, pág. 2 | La propia certificación contable de la actora totaliza **u\$s 73.798,76** (\$594 de diferencia). |
| **`AF-13`** | Constitución en mora el 22 de abril de 2026 | `sin_respaldo` | `alta` | *Sin doc.* | Ningún documento del legajo acredita ni fija esa fecha de mora. |
| **`AF-14`** | Intereses a tasa activa del Banco Nación | `sin_respaldo` | `media` | *Sin doc.* | La cláusula 5 de la OC (`DOC-1` pág. 3) establece que no devenga intereses (`CON` los niega). |
| **`AF-15`** | **Inexistencia total de pagos** totales o parciales | `contradicha` | `alta` | `DOC-6`, pág. 1 | La demandada aportó comprobante de transferencia del 28/04/2026 por **\$ 48.920.330,15** cancelando las facturas 318, 323 y 326. |

---

## Diapositiva 8: Comparativa de Arquitecturas: Agente Único (`168s`) vs. Multi-Agente Paralelo (`20.7s`)

![Gráfico Comparativo de Tiempos y Costos](./assets_presentacion/cap_chart_tiempos_costos.png)

| Métrica | Agente Único Secuencial (`agente.py`) | Multi-Agente Secuencial (`1 worker`) | Multi-Agente Paralelo (`orquestador.py`, `5 workers`) |
| :--- | :---: | :---: | :---: |
| **Patrón de Ejecución** | 1 hilo conversacional con ~52 llamadas MCP (`listar`, `buscar`, `leer`) paso a paso | 1 Extractor + 15 Verificadores uno tras otro | 1 Extractor + Warmup `AF-01` + **14 Verificadores en paralelo** |
| **Tiempo Total (`C1`)** | `168.4 s` (~2.8 min) | `64.7 s` (~1.1 min) | **`20.7 s`** (**`8.1x` más rápido** que agente único) |
| **Tiempo Corpus Completo (`C1..C6`)** | `~16.8 minutos` | `~6.5 minutos` | **`~1.9 minutos`** |
| **Aislamiento de Contexto** | Baja (arrastra las 14 afirmaciones previas en el historial al llegar a `AF-15`) | Alta (15 contextos limpios) | **Alta (15 contextos limpios e independientes)** |
| **Costo por Expediente (`C1`)** | `~$0.198 USD` (crecimiento cuadrático del historial) | `$0.056 USD` (con Prompt Cache) | **`$0.056 USD`** (`$0.036 USD` con `--batch`) |

---

## Diapositiva 9: Resultados en Corpus Completo: 90 Afirmaciones en 6 Expedientes y Análisis Holdout (`C6`)

![Gráfico de Evaluación C1 a C6](./assets_presentacion/cap_chart_evals_corpus.png)

![Captura Terminal evals.py --todos](./assets_presentacion/cap_terminal_evals_todos.png)

### Tres Conclusiones del Benchmark sobre las 90 Afirmaciones (`C1` a `C6`)

1. **Generalización en el Expediente Holdout (`C6 — Electromecánica Oeste S.A.`)**:
   * `C6` se reservó como conjunto de prueba ciego (*held-out*). Sin ningún ajuste sobre sus documentos, el sistema obtuvo **`100.0%` en Extracción (`15/15`)**, **`93.3%` en Estado (`14/15`)** y **`90.0%` en Fuente**, demostrando que los criterios de [`criterio.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/criterio.py) generalizan sin sobreajuste (*overfitting*).
2. **Auditoría de Ground Truth en `C3` (`AF-14` — Reclamo de Intereses)**:
   * En `C1`, `C2` y `C3` la demanda reclama intereses moratorios idénticos y la cláusula 5 de la Orden de Compra (`DOC-1` pág. 3) estipula que no se generan intereses. Mientras `C1` y `C2` etiquetaban `AF-14` como `sin_respaldo`, `C3` tenía una errata en el archivo original (`respaldada`). El subagente detectó la inconsistencia, permitiendo auditar y corregir `referencia/C3/referencia.json`.
3. **Modo `pypdf` (Texto) vs. Modo `--base64` (PDF Multimodal Nativo)**:
   * El flujo por defecto con `pypdf` alcanza **`95.6%`** de precisión global a **`$0.056 USD`/caso**.
   * El flag opcional `--base64` envía los binarios PDF codificados en Base64 directamente a Claude (guardando en `salida_base64/`), logrando **`96.7%`** de precisión a **`$0.095 USD`/caso**.

---

## Diapositiva 10: ¿Por qué Desarrollar un Agente Propio vs. ChatGPT / Gemini / NotebookLM?

![Matriz Comparativa Agente Propio vs Chatbots](./assets_presentacion/diag_comparativa_llms.png)

* **ChatGPT / Gemini (Interfaz Web)** y **NotebookLM** son excelentes herramientas para consulta interactiva ad-hoc por parte de un humano, pero **no son pipelines de ingeniería de software**:
  1. **Sin aislamiento por ítem:** Al pedirle a un chat que verifique 15 puntos de una vez, sufre de *attention dilution* y mezcla pruebas de distintos renglones.
  2. **Sin contrato de datos tipado:** Devuelven prosa en Markdown que no puede integrarse directamente a un sistema de gestión judicial o base de datos sin romperse.
  3. **Sin regla procesal de 2 pasos ni evaluación continua:** No distinguen algorítmicamente el valor probatorio de `DOC-1..N` frente a las simples negativas de `CON`, ni cuentan con un arnés de regresión automática como [`evals.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/evals.py).
  4. **Sin gobernanza ni seguridad:** Nuestro sistema incorpora hooks de seguridad ([`.claude/hooks/guardia_bash.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/.claude/hooks/guardia_bash.py)) que bloquean comandos destructivos y protegen `referencia/` y `.env`.

---

## Diapositiva 11: Hoja de Ruta V2.0: Cascada por Confianza, RAG Híbrido, Guardrails y Human-in-the-Loop

![Diagrama Hoja de Ruta V2.0](./assets_presentacion/diag_roadmap_v2.png)

### Los 4 Pilares de Evolución hacia Producción Masiva (V2.0)

1. **Cascada por Confianza (*Confidence-Based Model Routing*)**:
   * **Nivel 1:** `claude-haiku-4-5` verifica las 15 afirmaciones en 20 segundos (`$0.056 USD`).
   * **Nivel 2:** Solo aquellos ítems donde Haiku reporte `confianza == "media"` o `"baja"` (~15% de las afirmaciones) se re-ejecutan automáticamente con `claude-sonnet-4-6` o `claude-opus-4-6`. Esto eleva la precisión al **~99%** manteniendo el costo promedio debajo de **`$0.08 USD`** por expediente.
2. **RAG Híbrido por Página para Legajos de +500 Páginas**:
   * Combinar búsqueda léxica **BM25** (exacta para números de factura, remitos, CUIT y fechas) con **Embeddings Semánticos** + *Reranker* para seleccionar el Top-12 de páginas relevantes antes de invocar al subagente verificador.
3. **Guardrails Deterministas Post-Verificación**:
   * Validación en Python posterior al LLM que comprueba mediante coincidencia difusa (*fuzzy matching*) que el `fragmento` citado en `evidencia` exista literalmente en la `pagina` indicada de `documento_id`. Si detecta una cita inexistente, dispara una re-verificación automática.
4. **Interfaz Web *Human-in-the-Loop* (HITL)**:
   * Evolucionar [`explorar.py`](file:///c:/Users/TALIGENT/Documents/tali_curso/caso-trenes/explorar.py) a un panel visual dividido: a la izquierda la tabla de afirmaciones con semáforo probatorio y a la derecha el PDF abierto en la página exacta con el fragmento resaltado para aprobación en un clic del abogado responsable.
