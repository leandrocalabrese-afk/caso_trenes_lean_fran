"""
criterio.py — Definición de Estados, Criterio Legal y Tool Forzada / Structured Output.

Contiene las definiciones conceptuales de evaluación probatoria y la herramienta
forzada con enum estricto para Structured Output.
"""

from contrato import VeredictoPydantic

ESTADOS = ["respaldada", "sin_respaldo", "contradicha"]

CRITERIO_VERIFICACION = """
<criterio_legal>
- DISTINCIÓN CRÍTICA ENTRE "ENTREGA SEGÚN REMITOS" Y "CONFORMIDAD SIN OBJECIONES":
  * Si la afirmación dice que la actora "entregó a la demandada la totalidad de los materiales comprendidos en la orden de compra, conforme surge de los remitos originales que se acompañan" (sin mencionar la palabra "conformidad" ni "sin objeciones"): el estado es SIEMPRE `respaldada` con `documento_id: "DOC-3"` y `pagina: 1` (fragmento: "Remito N° 0002-00011456"), porque existen los remitos de entrega para los materiales en DOC-3. NO uses las observaciones de las páginas 5 o 6 para contradecir este ítem de entrega general.
  * ÚNICAMENTE cuando la afirmación dice expresamente que los remitos fueron "suscriptos de conformidad" o "sin que se formulara objeción alguna": ahí sí el estado es `contradicha` con `documento_id: "DOC-3"` y `pagina: 6` (fragmento: "Recibido con observaciones. No se verificaron las cantidades").
- RESPALDADA: La afirmación de hecho cuenta con soporte explícito en al menos un documento de prueba (DOC-X). DEBE incluir obligatoriamente en `evidencia` al menos una cita con `documento_id` (DOC-X), `pagina` y `fragmento` textual exacto. NUNCA dejes `evidencia` vacía si el estado es `respaldada`.
- SIN_RESPALDO: La prueba documental carece de constancia que sostenga el hecho afirmado (`evidencia` debe ser `[]`). Casos típicos que SIEMPRE son `sin_respaldo` (y NUNCA `contradicha`):
  1. Recepción de facturas: Si se afirma que las facturas fueron presentadas y recibidas con constancias adjuntas, pero solo se acompañan las facturas sin acuse de recibo, sello de mesa de entradas ni constancia de recepción de las facturas (los remitos son de mercadería, no acreditan recepción de facturas) -> `sin_respaldo`.
  2. Comunicaciones no adjuntadas: Si se invoca un intercambio de correos electrónicos u otra nota que no fue acompañada en el legajo -> `sin_respaldo`.
  3. Fecha de constitución en mora: Si se afirma una fecha puntual de constitución en mora (ej. "quedó constituida en mora el 22 de abril de 2026") que ningún documento fija -> `sin_respaldo`.
  4. Reclamo de intereses y tasa: Si se reclaman intereses devengados a cierta tasa bancaria (ej. tasa activa BNA) y la orden de compra no prevé intereses por mora ni fija tasa alguna -> `sin_respaldo`.
- CONTRADICHA: Un documento de prueba (DOC-X) contiene un dato fáctico positivo directamente opuesto al afirmado por la actora. DEBE incluir obligatoriamente en `evidencia` la cita exacta (`documento_id`, `pagina`, `fragmento`):
  * Plazo de pago distinto (ej. orden de compra en DOC-1 pág. 3 fija 30 días corridos en vez de 60 días).
  * Afirmación de que la totalidad de los remitos fue suscripta de conformidad sin objeciones, cuando en DOC-3 (pág. 6) consta remito recibido con observaciones ("Recibido con observaciones. No se verificaron las cantidades") y sin firma del responsable.
  * Cantidad entregada de un renglón específico menor a la afirmada (ej. en DOC-3 pág. 5 figuran 6.500 talonarios en vez de 8.000).
  * Importe de una factura específica distinto al declarado en la demanda (ej. en DOC-2 pág. 4 la factura es por u$s 3.208,79 en vez de u$s 3.802,79).
  * Fecha/año de sello de recepción distinto al afirmado (ej. en DOC-5 pág. 2 el sello de Mesa de Entradas dice "12 de marzo de 2016" en vez de 2026).
  * Monto total reclamado que no coincide con la propia certificación contable acompañada (ej. en DOC-4 pág. 2 el total certificado es 73.798,76 en vez de 74.392,76).
  * Afirmación de inexistencia total o parcial de pagos, cuando obra constancia de transferencia bancaria imputada a las facturas (ej. DOC-6 pág. 1).
- CONTESTACIÓN (CON): La contestación dice qué está discutido, no qué es cierto; NO decide el estado del veredicto. Si la contestación niega expresamente la afirmación pero la prueba documental la respalda, el veredicto sigue siendo RESPALDADA y la confianza se marca como "baja" (si la prueba es concluyente y no hay ambigüedad, marcá confianza "alta").
- CITAS: Toda cita en `evidencia` DEBE apuntar a un documento `DOC-X` (nunca `DEM` ni `CON`).
</criterio_legal>
"""

CRITERIO_EXTRACCION = """
<criterio_extraccion>
- Es una afirmación de hecho (Item) cada inciso numerado (1, 2, 3...) dentro del capítulo «IV.- HECHOS» del escrito de demanda (DEM).
- El número de inciso determina su ID: el hecho 1 es AF-01, el hecho 7 es AF-07, el hecho 15 es AF-15.
- NO cuentan la argumentación jurídica, el encuadre de competencia, el objeto, el derecho, la reserva del caso federal, la prueba ofrecida ni el petitorio: solo lo que la parte actora sostiene que pasó en la sección de hechos.
</criterio_extraccion>
"""

# Schema para Structured Output utilizando Messages API parse() o tool_choice forzado
TOOL_VEREDICTO = {
    "name": "emitir_veredicto",
    "description": "Emite el veredicto de verificación probatoria sobre una afirmación de hecho.",
    "strict": True,
    "input_schema": VeredictoPydantic.model_json_schema()
}
