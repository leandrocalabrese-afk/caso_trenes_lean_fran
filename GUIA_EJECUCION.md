BuN# 🚀 Guía Completa de Instalación y Ejecución — Proyecto Final Trenes

Esta guía explica **paso a paso y desde cero** cómo preparar el entorno, qué hace cada script y cómo ejecutar todas las pruebas del sistema multi-agente de verificación probatoria judicial (**Proyecto Final Trenes**), para que cualquier persona pueda correrlo en su computadora sin conocimientos previos del repositorio.

---

## 📋 1. Requisitos Previos

1. **Python 3.11 o superior** instalado en el sistema (o **Miniconda / Anaconda** / **`uv`**).
2. **Clave de API de Anthropic (`ANTHROPIC_API_KEY`)** activa.
3. Terminal de **PowerShell**, **CMD** o **Terminal integrada de VS Code**.

---

## 🛠️ 2. Preparación del Entorno (Una sola vez)

### Paso 2.1: Ubicarse en la carpeta del proyecto
Abrí una terminal en VS Code (`Ctrl + Ñ` o `Ctrl + Shift + P` $\rightarrow$ `Terminal: Create New Terminal`) y entrá a la carpeta `caso-trenes`:

```powershell
cd C:\Users\TALIGENT\Documents\tali_curso\caso-trenes
```

### Paso 2.2: Activar o crear el entorno virtual de Python
Tenés **3 opciones** según lo que prefieras usar en tu máquina:

#### Opción A — Reutilizar el entorno virtual ya instalado del curso (¡La más rápida!)
Si estás dentro de `tali_curso`, ya tenés todas las librerías instaladas en `modulo_4\.venv`. Podés activarlo directamente:
```powershell
..\modulo_4\.venv\Scripts\Activate.ps1
```
*(Si PowerShell bloquea la activación de scripts, podés invocar `..\modulo_4\.venv\Scripts\python.exe` directamente en lugar de `python`).*

#### Opción B — Crear un entorno propio con `uv`
```powershell
uv venv
.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
```
*(También se copió `requirements.txt` en la raíz `tali_curso\`, así que funciona tanto si corrés `uv pip install -r requirements.txt` desde `tali_curso` como desde `tali_curso\caso-trenes`).*

#### Opción C — Crear un entorno estándar con `venv` + `pip`
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

### Paso 2.3: Configurar las Variables de Entorno (`.env`)
En la raíz de `caso-trenes/` debe existir un archivo llamado **`.env`** (podés copiarlo desde `.env.example`):

```powershell
Copy-Item .env.example .env
```

Abrí el archivo `.env` y asegurate de que contenga tu API Key real de Anthropic y el modelo a utilizar (`claude-haiku-5-5`):

```env
ANTHROPIC_API_KEY=sk-ant-api03-tu-clave-real-aqui
CLAUDE_MODEL=claude-haiku-5-5
```

> 💡 **Nota:** En este workspace el archivo `caso-trenes/.env` **ya está creado y configurado**, por lo que no necesitás volver a crearlo a menos que quieras cambiar la API Key o el modelo (por ejemplo, a `claude-sonnet-4-5`).

---

## 🧪 3. Cómo Ejecutar Cada Prueba Paso a Paso

A continuación están todos los comandos ordenados desde la verificación más simple (sin gastar tokens) hasta la corrida completa de los 6 expedientes.

> 📌 **Tip:** Todos los comandos siguientes asumen que estás parado dentro de `caso-trenes/` con tu entorno activado (o reemplazando `python` por `..\modulo_4\.venv\Scripts\python.exe`).

---

### Prueba 1: Medir Tokens del Expediente sin gastar inferencia (`contar.py`)
Antes de lanzar los agentes, este script lee todos los PDFs de un expediente (`demanda`, `contestacion` y `prueba/DOC-1..N`) y consulta el endpoint gratuito `count_tokens` de Anthropic para saber cuántos tokens consumirá y verificar que esté debajo de los 100.000 tokens.

```powershell
# Medir tokens del Expediente C1 (por defecto)
python contar.py C1

# Medir tokens de cualquier otro expediente (C2, C3, C4, C5 o C6)
python contar.py C3
```

**Qué vas a ver en pantalla:**
- El desglose exacto de tokens por cada archivo PDF (`demanda_C1.pdf`, `contestacion_C1.pdf`, `DOC-1.pdf`, etc.).
- El total del expediente (ej. `14,493 tokens` en `C1`) y la confirmación `✓ DENTRO DE TARIFA BASE (< 100.000 tokens)`.

---

### Prueba 2: Ejecutar el Orquestador Multi-Agente en un Expediente (`orquestador.py`)
Este comando corre el flujo principal **Fan-out / Fan-in**:
1. **Paso 1 (Extractor):** Lee `demanda_<EXP>.pdf` y extrae las 15 afirmaciones de hecho numeradas del capítulo `IV.- HECHOS`, guardándolas en `salida/items_<EXP>.json`. *(Si el archivo `items_<EXP>.json` ya existe de una corrida previa, lo reutiliza automáticamente para ahorrar tokens y tiempo).*
2. **Paso 2 (Fan-out Paralelo):** Lanza **hasta 5 Sub-Agentes Verificadores en simultáneo** (`ThreadPoolExecutor`), donde cada verificador recibe una única afirmación aislada y la contrasta contra el legajo de prueba usando **Prompt Caching** (`cache_control={"type": "ephemeral"}`) y **Structured Output** validado con Pydantic (`VeredictoPydantic`).
3. **Paso 3 (Fan-in e Informe):** Guarda los veredictos en `salida/veredictos_<EXP>.json` y genera el informe final con el conteo por estado en `salida/informe_<EXP>.json`.

```powershell
# Correr el expediente C1 completo (15 afirmaciones)
python orquestador.py C1

# Correr el expediente C3 completo
python orquestador.py C3

# MODO DEPURACIÓN RÁPIDA: Verificar solo las primeras 5 afirmaciones para probar rápido y barato
python orquestador.py C1 --limite 5

# FORZAR RE-EXTRACCIÓN: Volver a ejecutar el Extractor sobre la demanda aunque ya exista items_C1.json
python orquestador.py C1 --forzar
```

**Qué vas a ver en pantalla:**
- El progreso en tiempo real de cada afirmación (`[✓] AF-01: respaldada (confianza: alta, tomó 6.1s)`).
- El **Tiempo Total Real (Paralelo)** comparado contra la **Suma de Tiempos (Secuencial)** y el factor de **Aceleración** (típicamente entre `2.4x` y `3.5x`).
- El conteo final de cuántas afirmaciones quedaron como `respaldada`, `contradicha` y `sin_respaldo`.

---

### Prueba 3: Ejecutar el Evaluador Offline (`evals.py`)
Una vez que el orquestador generó los archivos en `salida/`, este script compara tus resultados contra la verdad de referencia (`referencia/<EXP>/referencia.json`) **100% offline (sin llamadas a la API ni costo)**.

```powershell
# Evaluar el expediente C1
python evals.py C1

# Evaluar el expediente C3
python evals.py C3

# EVALUACIÓN GLOBAL: Evaluar todos los expedientes ya corridos y ver el consolidado global
python evals.py --todos
```

**Qué métricas reporta:**
1. **Acierto de Extracción (`%`):** Cuántas de las 15 afirmaciones oficiales de la demanda fueron extraídas (`15/15 = 100.0%`).
2. **Acierto de Ítem (`%`):** En cuántas afirmaciones el estado del veredicto (`respaldada`, `sin_respaldo`, `contradicha`) coincide exactamente con la referencia.
3. **Acierto de Fuente (`%`):** En cuántas afirmaciones que requerían cita probatoria coinciden tanto el **documento (`DOC-X`)** como el **número de página** con las páginas aceptadas por la referencia. *(Esta es la métrica clave que distingue encontrar la prueba real de adivinar el estado).*
4. **Alertas de Revisión Humana:** Lista los ítems marcados con `confianza: "baja"` (por ejemplo, hechos respaldados por la prueba pero negados en la contestación de demanda).

---

### Prueba 4: Ejecutar Todo en un Solo Comando (`correr.py`)
El script `correr.py` integra la medición de tokens, el orquestador paralelo, la generación del informe y la evaluación de métricas en un único comando CLI:

```powershell
# 1. Correr y evaluar un expediente completo (ej. C1) en un solo paso
python correr.py C1

# 2. Medir tokens + correr orquestador + evaluar C1
python correr.py C1 --contar

# 3. Correr un expediente específico (ej. C2, C3, C4, C5 o el apartado C6)
python correr.py C2
python correr.py C6

# 4. CORRIDA COMPLETA DE TODO EL CORPUS (C1 a C6 de corrido con promedio global al final)
python correr.py --todos
```

---

### Prueba 5: Corrida Asíncrona a Mitad de Precio con Batch API (`correr.py --batch`)
Para corridas masivas donde no hay un usuario esperando en pantalla, podés enviar el lote a la **Message Batches API** de Anthropic (con **50% de descuento** en tokens y emparejamiento seguro por `custom_id` del tipo `C1__AF-01`):

```powershell
# Enviar el expediente C1 a procesamiento por Batch API
python correr.py C1 --batch

# Enviar TODOS los expedientes (C1 a C6) por Batch API
python correr.py --todos --batch
```
El ID del lote queda guardado automáticamente en `salida/batch_<EXP>.json`.

---

### Prueba 6: Explorar Resultados y Hacer Preguntas en Lenguaje Natural (`explorar.py`)
Para inspeccionar cómodamente qué decidió el modelo en cada afirmación comparándolo lado a lado con la referencia oficial (sin necesidad de leer el JSON crudo), o hacer preguntas en lenguaje natural sobre el informe (**Capa Conversacional** de la Sección 7):

```powershell
# 1. Ver la tabla completa comparativa (Agente vs. Referencia) de un expediente
python explorar.py C1

# 2. Ver la lupa detallada de una afirmación puntual (texto, cita, nota del agente vs. nota de referencia)
python explorar.py C1 AF-04

# 3. Filtrar únicamente las afirmaciones contradichas (o respaldada / sin_respaldo)
python explorar.py C1 --estado contradicha

# 4. CAPA CONVERSACIONAL: Preguntar en lenguaje natural sobre los veredictos ya calculados
python explorar.py C1 --preguntar "¿Por qué se rechazaron o contradijeron los remitos y cuál es la diferencia en el monto total reclamado?"
```

---

### Prueba 7: Probar el Servidor MCP (`servidor_mcp.py`)
El servidor FastMCP expone las 3 herramientas del corpus (`listar_documentos`, `leer_documento`, `buscar`) y el prompt legal (`prompt_criterio_legal`):

```powershell
# Iniciar el servidor MCP en transporte stdio
python servidor_mcp.py
```
Además, podés probar las 3 funciones del servidor MCP directamente desde la terminal con este comando de verificación rápida:

```powershell
python -c "from servidor_mcp import listar_documentos, buscar; print(listar_documentos('C1')); print(buscar('C1', '430011742'))"
```

---

## 📂 4. Dónde Ver los Resultados Generados (`salida/`)

Cada vez que corrés `orquestador.py` o `correr.py` sobre un expediente (por ejemplo `C1`), se generan tres archivos JSON legibles en la carpeta [`salida/`](./salida):

| Archivo Generado | Qué Contiene |
| :--- | :--- |
| `salida/items_C1.json` | Las 15 afirmaciones de hecho (`AF-01` a `AF-15`) extraídas de la demanda con su página de origen. |
| `salida/veredictos_C1.json` | Los 15 veredictos detallados con `estado`, lista de `evidencia` (`documento_id`, `pagina`, `fragmento`), `confianza` y `nota`. |
| `salida/informe_C1.json` | El **Informe de Respaldo Probatorio** final consolidado (una fila por afirmación + el resumen con el conteo por estado al pie y la lista de ítems para revisión humana). |

---

## 🗂️ 5. Mapa de los 6 Expedientes Disponibles en `corpus/` y `referencia/`

| ID | Carátula / Tema del Expediente | Rol en el Proyecto |
| :---: | :--- | :--- |
| **`C1`** | *Impresos y formularios* (Gráfica del Plata S.A.) | Expediente base de desarrollo y benchmark inicial (Semana 1 a 4). |
| **`C2`** | *Mobiliario de estaciones* (Equipamiento Urbano del Sur S.R.L.) | Expediente de expansión del corpus (Semana 3 y 4). |
| **`C3`** | *Mantenimiento de vía* | Expediente de expansión (con corrección auditada en `AF-14` de referencia). |
| **`C4`** | *Repuestos de material rodante* | Expediente de validación multi-agente (Semana 4). |
| **`C5`** | *Indemnización por despido* (Fuero Laboral) | Expediente de validación en dominio laboral (Semana 4). |
| **`C6`** | *Diferencias salariales* (Fuero Laboral) | **Expediente Apartado (Hold-out):** reservado sin tocar hasta la Semana 6 para medir generalización real. |

