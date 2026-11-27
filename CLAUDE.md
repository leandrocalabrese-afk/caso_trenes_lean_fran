# CONVENCIONES Y COMANDOS DEL PROYECTO TRENES

## Comandos Principales
- Medir tokens: `python contar.py`
- Ejecutar Orquestador: `python orquestador.py`
- Ejecutar Evaluador Offline: `python evals.py C1`
- Ejecutar CLI de Corrida Completa: `python correr.py C1` (o `python correr.py --todos`)
- Levantar Servidor MCP: `python servidor_mcp.py`

## Convenciones de Código
- Todo el código y los prompts están en español rioplatense, con tipado estricto (`Pydantic` y `TypedDict`) en `contrato.py`.
- No modificar los nombres de campos en `contrato.py` (`id`, `estado`, `evidencia`, `confianza`, `nota`, `documento_id`, `pagina`, `fragmento`).
- Logging de operaciones a `stderr` en `servidor_mcp.py` para no alterar transportes `stdio` de MCP.
- Expediente apartado (Hold-out de Semana 1 a 6): `C6` se reserva sin tocar durante el ajuste de prompts en `C1`–`C5` y se abre recién en la validación de Semana 6 para medir generalización real sin sobreajuste.

## Decisiones de Diseño (el por qué, no el qué)
- **Aislamiento de contexto en Sub-Agentes (`subagentes.py`):** El Verificador recibe únicamente una afirmación (`Item`) y el criterio legal, nunca el historial del orquestador ni las otras 14 afirmaciones de la demanda. Esto evita contaminación cruzada entre hechos similares y permite paralelizar con `ThreadPoolExecutor`.
- **Prompt Caching sobre el legajo de prueba (`cache_control: {"type": "ephemeral"}`):** Un system prompt corto (~300 tokens) no supera el mínimo cacheable de Haiku 4.5 (4.096 tokens). Al incluir los documentos de prueba (`DOC-1..N` y `CON`) como prefijo estático cacheado, la primera afirmación del expediente escribe el caché (`cache_write`) y las 14 restantes leen del caché (`cache_read` al 10% del costo), logrando máxima precisión de páginas y ahorro real.
- **Structured Output (`messages.parse` / `TOOL_VEREDICTO`):** En lugar de parsear JSON de texto libre propenso a errores de formato, forzamos el esquema validado con `VeredictoPydantic` y el enum de los 3 estados (`respaldada`, `sin_respaldo`, `contradicha`).

