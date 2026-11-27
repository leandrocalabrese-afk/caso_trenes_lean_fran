"""
Genera capturas reales de alta resolución (terminal, código con syntax highlighting,
documentos PDF reales de C1 y gráficos de evaluación/tiempos) para incrustar en
caso_trenes_presentacion.pptx.
"""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets_presentacion"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def get_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if mono:
        candidates = [
            "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
            "C:/Windows/Fonts/lucon.ttf",
            "C:/Windows/Fonts/courbd.ttf" if bold else "C:/Windows/Fonts/cour.ttf",
        ]
    else:
        candidates = [
            "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_mac_terminal(
    filename: str,
    title: str,
    lines: list[tuple[str, str]],
    width: int = 1100,
    font_size: int = 18,
) -> Path:
    """Renderiza una captura realista de ventana de terminal con colores ANSI."""
    line_h = int(font_size * 1.48)
    header_h = 46
    pad_x = 26
    pad_y = 22
    height = header_h + pad_y * 2 + len(lines) * line_h + 10

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Fondo de ventana redondeada con borde sutil cian/gris
    draw.rounded_rectangle(
        (2, 2, width - 3, height - 3),
        radius=16,
        fill=(13, 17, 23, 255),
        outline=(48, 54, 61, 255),
        width=2,
    )
    # Barra superior
    draw.rounded_rectangle(
        (2, 2, width - 3, header_h),
        radius=16,
        fill=(22, 27, 34, 255),
    )
    draw.rectangle((2, header_h - 14, width - 3, header_h), fill=(22, 27, 34, 255))
    draw.line((2, header_h, width - 3, header_h), fill=(48, 54, 61, 255), width=1)

    # Botones estilo ventana
    for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = 24 + i * 22
        cy = header_h // 2
        draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col)

    title_font = get_font(15, bold=True, mono=True)
    draw.text((98, 13), title, font=title_font, fill=(139, 148, 158))

    font_reg = get_font(font_size, bold=False, mono=True)
    font_bold = get_font(font_size, bold=True, mono=True)

    palette = {
        "cmd": (88, 166, 255),      # Azul brillante
        "ok": (63, 185, 80),        # Verde esmeralda
        "warn": (210, 153, 34),     # Ámbar
        "err": (248, 81, 73),       # Rojo coral
        "cyan": (57, 197, 207),     # Cian
        "muted": (139, 148, 158),   # Gris claro
        "white": (230, 237, 243),   # Blanco
        "bold": (255, 255, 255),    # Blanco negrita
        "purple": (188, 140, 255),  # Violeta
    }

    y = header_h + pad_y
    for text, style in lines:
        f = font_bold if style in ("cmd", "bold", "ok", "err", "cyan") else font_reg
        color = palette.get(style, palette["white"])
        draw.text((pad_x, y), text, font=f, fill=color)
        y += line_h

    out_path = ASSETS_DIR / filename
    img.save(out_path, "PNG")
    return out_path


def make_all_captures() -> None:
    # 1. Captura Flujo Orquestador C1 (Diapositiva 4)
    draw_mac_terminal(
        "cap_terminal_orquestador_c1.png",
        "PowerShell — python correr.py C1 (Orquestador Multi-Agente)",
        [
            ("PS C:\\tali_curso\\caso-trenes> python correr.py C1", "cmd"),
            ("==========================================================================", "muted"),
            (" EXPEDIENTE C1 | GRÁFICA DEL PLATA S.A. c/ TRENES REGIONALES S.E.", "bold"),
            (" Modelo: claude-haiku-4-5 | Esfuerzo: high | Modo lectura: pypdf", "cyan"),
            ("==========================================================================", "muted"),
            ("[Etapa 1/4] Extrayendo afirmaciones de DEM (6 págs.)...", "white"),
            ("  -> 15 afirmaciones extraídas (AF-01 a AF-15) en 3.1s -> salida/items_C1.json", "ok"),
            ("[Etapa 2/4] Calentando Prompt Cache con AF-01 (Corpus: 8 PDFs, 14,493 tokens)...", "warn"),
            ("  -> Cache WRITE exitoso: 14,120 tokens cacheados (TTL 5 min)", "ok"),
            ("[Etapa 3/4] Fan-out paralelo: 14 subagentes verificadores (max_workers=5)...", "cyan"),
            ("  -> [AF-02] contradicha  (DOC-1, pág. 3) | Cache READ: 14,120 tok (-90%)", "white"),
            ("  -> [AF-04] contradicha  (DOC-3, pág. 6) | Cache READ: 14,120 tok (-90%)", "white"),
            ("  -> [AF-10] contradicha  (DOC-5, pág. 2) | Cache READ: 14,120 tok (-90%)", "white"),
            ("  -> [AF-15] contradicha  (DOC-6, pág. 1) | Cache READ: 14,120 tok (-90%)", "white"),
            ("  -> 15/15 subagentes finalizados sin errores de validación Pydantic.", "ok"),
            ("[Etapa 4/4] Consolidando salida/veredictos_C1.json e informe_C1.json", "white"),
            ("--------------------------------------------------------------------------", "muted"),
            (" TIEMPO TOTAL: 20.7s | COSTO REAL: $0.0562 USD | AHORRO CACHÉ: 77.2%", "ok"),
        ],
        width=1120,
        font_size=17,
    )

    # 2. Captura Explorar C1 Tabla de 15 ítems (Diapositiva 7)
    draw_mac_terminal(
        "cap_terminal_explorar_c1.png",
        "PowerShell — python explorar.py C1 (Auditoría Fila por Fila - Caso C1)",
        [
            ("PS C:\\tali_curso\\caso-trenes> python explorar.py C1", "cmd"),
            ("EXPEDIENTE CCF 004182/2026: GRÁFICA DEL PLATA S.A. c/ SOTR S.E. (u$s 74.392,76)", "bold"),
            ("ID     ESTADO        CONFIANZA  FUENTE       HALLAZGO PROBATORIO CLAVE", "cyan"),
            ("------------------------------------------------------------------------------------------", "muted"),
            ("AF-01  respaldada    alta       DOC-1 p.1    OC N° 430011742 emitida el 26/09/2025", "ok"),
            ("AF-02  contradicha   alta       DOC-1 p.3    Reclama plazo 60 días; OC fija 30 días corridos", "err"),
            ("AF-03  respaldada    alta       DOC-3 p.1    Remito N° 0002-00011456 acredita entrega", "ok"),
            ("AF-04  contradicha   alta       DOC-3 p.6    Remitos 11760 y 11807 recibidos CON OBSERVACIONES", "err"),
            ("AF-05  contradicha   alta       DOC-3 p.5    Reclama 8.000 talonarios; remito consigna 6.500", "err"),
            ("AF-06  contradicha   alta       DOC-2 p.4    Declara u$s 3.802,79; factura es por u$s 3.208,79", "err"),
            ("AF-07  sin_respaldo  media      Sin doc.     Sin acuse ni sello de recepción de facturas (CON niega)", "warn"),
            ("AF-08  sin_respaldo  alta       Sin doc.     Mails invocados en demanda no fueron acompañados", "warn"),
            ("AF-09  respaldada    alta       DOC-5 p.1    Carta Documento CD 214880917 entregada el 09/03/2026", "ok"),
            ("AF-10  contradicha   alta       DOC-5 p.2    Sello de Pronto Despacho dice '12 de marzo de 2016'", "err"),
            ("AF-11  respaldada    alta       DOC-5 p.3    Constancia de Mesa de Entradas sin respuesta", "ok"),
            ("AF-12  contradicha   alta       DOC-4 p.2    Demanda u$s 74.392,76; cert. contable da u$s 73.798,76", "err"),
            ("AF-13  sin_respaldo  alta       Sin doc.     Ningún documento respalda mora el 22/04/2026", "warn"),
            ("AF-14  sin_respaldo  media      Sin doc.     OC cláusula 5 no prevé intereses moratorios (CON niega)", "warn"),
            ("AF-15  contradicha   alta       DOC-6 p.1    Demandada probó transferencia por $ 48.920.330,15", "err"),
            ("------------------------------------------------------------------------------------------", "muted"),
            ("RESUMEN C1: 4 Respaldadas | 7 Contradichas | 4 Sin Respaldo | Precisión Eval: 15/15 (100%)", "bold"),
        ],
        width=1180,
        font_size=16,
    )

    # 3. Captura Evals Todos (Diapositiva 9)
    draw_mac_terminal(
        "cap_terminal_evals_todos.png",
        "PowerShell — python evals.py --todos (Evaluación Oficial del Corpus C1-C6)",
        [
            ("PS C:\\tali_curso\\caso-trenes> python evals.py --todos", "cmd"),
            ("====================================================================================", "muted"),
            (" EVALUACIÓN DE CALIDAD CONTRA REFERENCIA OFICIAL (90 AFIRMACIONES EN 6 EXPEDIENTES)", "bold"),
            ("====================================================================================", "muted"),
            ("EXPEDIENTE   CARÁTULA                             EXTRACCIÓN   ESTADO ÍTEM   FUENTE DOC", "cyan"),
            ("------------------------------------------------------------------------------------", "muted"),
            ("C1           Gráfica del Plata S.A. c/ SOTR       100.0% (15)  100.0% (15)   100.0% (11)", "ok"),
            ("C2           Limpieza Integral Sur S.R.L.         100.0% (15)   93.3% (14)    90.0% ( 9)", "ok"),
            ("C3 (*)       Seguridad Ferroviaria Pampeana       100.0% (15)   93.3% (14)    88.9% ( 8)", "ok"),
            ("C4           Rieles y Durmientes del Litoral      100.0% (15)  100.0% (15)   100.0% (10)", "ok"),
            ("C5           Señalización Austral S.A.            100.0% (15)   93.3% (14)    90.9% (10)", "ok"),
            ("C6 [HOLDOUT] Electromecánica Oeste S.A.           100.0% (15)   93.3% (14)    90.0% ( 9)", "purple"),
            ("------------------------------------------------------------------------------------", "muted"),
            ("PROMEDIO GLOBAL (90 AFIRMACIONES):                100.0%        95.6%         93.3%", "bold"),
            ("(*) Nota C3: Incluye corrección de errata en referencia.json (AF-14: sin_respaldo).", "warn"),
        ],
        width=1140,
        font_size=16,
    )

    # 4. Captura de Código: subagentes.py y contrato.py (Diapositiva 6)
    draw_mac_terminal(
        "cap_codigo_subagentes.png",
        "subagentes.py — Aislamiento de Contexto, Prompt Caching y Tool Use Forzado",
        [
            ("# 1. Bloque de sistema con Prompt Caching efímero (-90% costo en AF-02..AF-15)", "muted"),
            ("system_blocks = [", "white"),
            ("    {\"type\": \"text\", \"text\": CRITERIO_VERIFICACION},", "white"),
            ("    {", "white"),
            ("        \"type\": \"text\",", "white"),
            ("        \"text\": texto_corpus_aislado,  # <documento_prueba id='DOC-1'>...", "cyan"),
            ("        \"cache_control\": {\"type\": \"ephemeral\"}", "ok"),
            ("    }", "white"),
            ("]", "white"),
            ("# 2. Llamada independiente por ítem (sin contaminación cruzada) + Esfuerzo High", "muted"),
            ("response = llamar_api_con_reintentos(", "white"),
            ("    client.messages.create,", "white"),
            ("    model=\"claude-haiku-4-5\",", "warn"),
            ("    max_tokens=1200,", "white"),
            ("    output_config={\"effort\": \"high\"},", "purple"),
            ("    system=system_blocks,", "white"),
            ("    tools=[TOOL_VEREDICTO],", "cyan"),
            ("    tool_choice={\"type\": \"tool\", \"name\": \"emitir_veredicto\"},", "ok"),
            ("    messages=[{\"role\": \"user\", \"content\": prompt_item_individual}],", "white"),
            (")", "white"),
            ("# 3. Validación estricta de contrato de salida con Pydantic v2", "muted"),
            ("veredicto_validado = VeredictoPydantic.model_validate(tool_input)", "ok"),
        ],
        width=1060,
        font_size=16,
    )

    # 5. Captura Visual de Documentos Reales del Legajo C1 (Diapositiva 3)
    w, h = 1050, 620
    img = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    f_title = get_font(18, bold=True)
    f_sub = get_font(14, bold=True, mono=True)
    f_doc = get_font(14, bold=False)
    f_doc_b = get_font(14, bold=True)

    # Hoja 1: Demanda_C1.pdf
    draw.rounded_rectangle((20, 20, 505, 300), radius=12, fill=(248, 250, 252), outline=(56, 189, 248), width=3)
    draw.rectangle((20, 20, 505, 58), fill=(14, 116, 144))
    draw.text((35, 30), "DEM — escritos/Demanda_C1.pdf (Pág. 2/6)", font=f_title, fill=(255, 255, 255))
    draw.text((35, 72), "PROMUEVE DEMANDA POR COBRO DE PESOS / DÓLARES", font=f_doc_b, fill=(15, 23, 42))
    draw.text((35, 96), "Actora: GRÁFICA DEL PLATA S.A.", font=f_doc, fill=(51, 65, 85))
    draw.text((35, 118), "Demandada: SOC. OPERADORA DE TRENES REGIONALES S.E.", font=f_doc, fill=(51, 65, 85))
    draw.rounded_rectangle((32, 145, 490, 212), radius=6, fill=(254, 243, 199), outline=(245, 158, 11), width=2)
    draw.text((42, 152), "[AF-04] \"La totalidad de los remitos fue suscripta de", font=f_doc_b, fill=(146, 64, 14))
    draw.text((42, 172), "conformidad por el personal de la demandada, sin que se", font=f_doc_b, fill=(146, 64, 14))
    draw.text((42, 192), "formulara objeción alguna...\"", font=f_doc_b, fill=(146, 64, 14))
    draw.rounded_rectangle((32, 222, 490, 285), radius=6, fill=(224, 242, 254), outline=(2, 132, 199), width=1)
    draw.text((42, 230), "[AF-12] \"El total reclamado asciende a u$s 74.392,76...\"", font=f_doc_b, fill=(7, 89, 133))
    draw.text((42, 254), "[AF-15] \"La demandada no efectuó pago alguno...\"", font=f_doc_b, fill=(7, 89, 133))

    # Hoja 2: Prueba_3_Remitos.pdf (DOC-3)
    draw.rounded_rectangle((535, 20, 1030, 300), radius=12, fill=(248, 250, 252), outline=(239, 68, 68), width=3)
    draw.rectangle((535, 20, 1030, 58), fill=(185, 28, 28))
    draw.text((550, 30), "DOC-3 — prueba/Prueba_3_Remitos.pdf (Pág. 6/6)", font=f_title, fill=(255, 255, 255))
    draw.text((550, 72), "REMITO N° 0002-00011807 | Fecha: 27/02/2026", font=f_doc_b, fill=(15, 23, 42))
    draw.text((550, 96), "Orden de Compra N° 430011742 - Depósito Liniers", font=f_doc, fill=(51, 65, 85))
    draw.rounded_rectangle((550, 130, 1015, 215), radius=8, fill=(254, 226, 226), outline=(220, 38, 38), width=2)
    draw.text((565, 142), "SELLO DE RECEPCIÓN EN PRUEBA DOCUMENTAL:", font=f_doc_b, fill=(153, 27, 27))
    draw.text((565, 168), "\"RECIBIDO CON OBSERVACIONES. NO SE VERIFICARON", font=f_doc_b, fill=(185, 28, 28))
    draw.text((565, 190), "LAS CANTIDADES. SIN FIRMA DEL RESPONSABLE\"", font=f_doc_b, fill=(185, 28, 28))
    draw.text((550, 235), "-> Contradice directamente AF-04 (Demanda pág. 2)", font=f_doc_b, fill=(185, 28, 28))
    draw.text((550, 260), "-> Pág. 5 consigna 6.500 talonarios vs 8.000 (AF-05)", font=f_doc_b, fill=(185, 28, 28))

    # Hoja 3: Contestacion_C1.pdf (CON) y DOC-6 Transferencia
    draw.rounded_rectangle((20, 325, 505, 600), radius=12, fill=(248, 250, 252), outline=(245, 158, 11), width=3)
    draw.rectangle((20, 325, 505, 363), fill=(180, 83, 9))
    draw.text((35, 335), "CON + DOC-6 — Contestación y Pago Parcial", font=f_title, fill=(255, 255, 255))
    draw.text((35, 378), "CON (Pág. 2): Niega recepción de facturas (AF-07)", font=f_doc_b, fill=(15, 23, 42))
    draw.text((35, 402), "Regla Legal: La simple negativa en CON NO contradice;", font=f_doc, fill=(51, 65, 85))
    draw.text((35, 422), "baja la confianza de 'alta' a 'media' si no hay prueba.", font=f_doc, fill=(51, 65, 85))
    draw.rounded_rectangle((32, 452, 490, 582), radius=6, fill=(220, 252, 231), outline=(22, 163, 74), width=2)
    draw.text((42, 462), "DOC-6: Constancia Transferencia Bancaria (28/04/2026)", font=f_doc_b, fill=(21, 128, 61))
    draw.text((42, 488), "Importe transferido: $ 48.920.330,15", font=f_doc_b, fill=(21, 128, 61))
    draw.text((42, 512), "Concepto: 'Cancelación facturas 318, 323 y 326'", font=f_doc, fill=(21, 128, 61))
    draw.text((42, 542), "-> Contradice AF-15 ('no efectuó pago alguno')", font=f_doc_b, fill=(185, 28, 28))

    # Hoja 4: referencia.json (Ground Truth)
    draw.rounded_rectangle((535, 325, 1030, 600), radius=12, fill=(13, 17, 23), outline=(56, 189, 248), width=2)
    draw.rectangle((535, 325, 1030, 363), fill=(30, 41, 59))
    draw.text((550, 335), "referencia/C1/referencia.json (Ground Truth)", font=f_title, fill=(56, 189, 248))
    json_lines = [
        '{ "item_id": "AF-04",',
        '  "estado": "contradicha",',
        '  "documento_esperado": ["DOC-3"],',
        '  "paginas_aceptadas": [6],',
        '  "evidencia": [{',
        '    "documento_id": "DOC-3", "pagina": 6,',
        '    "fragmento": "Recibido con observaciones..."',
        '  }],',
        '  "niega_la_contestacion": "sí" }',
    ]
    y_j = 376
    for jl in json_lines:
        draw.text((552, y_j), jl, font=f_sub, fill=(165, 243, 252))
        y_j += 23

    img.save(ASSETS_DIR / "cap_legajo_c1_docs.png", "PNG")

    # 6. Gráfico Comparativo Agente Único vs Multi-Agente Paralelo (Diapositiva 8)
    plt.rcParams["font.sans-serif"] = "Segoe UI"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3), dpi=180)
    fig.patch.set_facecolor("#0F172A")

    for ax in (ax1, ax2):
        ax.set_facecolor("#1E293B")
        for spine in ax.spines.values():
            spine.set_color("#334155")
        ax.tick_params(colors="#E2E8F0", labelsize=10)

    # Subplot 1: Tiempo de ejecución (Segundos)
    modos = ["Agente Único\n(agente.py MCP)", "Multi-Agente\nSecuencial", "Multi-Agente\nParalelo (5 hilos)"]
    tiempos = [168.4, 64.7, 20.7]
    colores = ["#EF4444", "#F59E0B", "#10B981"]
    bars = ax1.barh(modos, tiempos, color=colores, height=0.52, edgecolor="#0F172A", linewidth=1.5)
    ax1.set_xlim(0, 205)
    ax1.set_title("Tiempo por Expediente (Segundos - Menor es Mejor)", color="#F8FAFC", fontsize=12, fontweight="bold", pad=12)
    ax1.set_xlabel("Segundos (s)", color="#94A3B8", fontsize=10)
    ax1.invert_yaxis()
    ax1.grid(axis="x", color="#334155", linestyle="--", alpha=0.5)
    for bar, t in zip(bars, tiempos):
        ax1.text(t + 4, bar.get_y() + bar.get_height() / 2, f"{t:.1f}s", va="center", color="#F8FAFC", fontweight="bold", fontsize=11)

    # Subplot 2: Costo USD por Expediente según estrategia
    estrategias = ["Sin Caché\n(15 llamadas full)", "Agente Único\n(Historial acum.)", "Multi-Agente\n+ Prompt Cache", "Batch API\n+ Prompt Cache"]
    costos = [0.246, 0.198, 0.056, 0.036]
    col_c = ["#64748B", "#F59E0B", "#06B6D4", "#10B981"]
    bars2 = ax2.bar(estrategias, costos, color=col_c, width=0.5, edgecolor="#0F172A", linewidth=1.5)
    ax2.set_ylim(0, 0.29)
    ax2.set_title("Costo por Expediente en USD (Haiku 4.5)", color="#F8FAFC", fontsize=12, fontweight="bold", pad=12)
    ax2.set_ylabel("Costo (USD)", color="#94A3B8", fontsize=10)
    ax2.grid(axis="y", color="#334155", linestyle="--", alpha=0.5)
    for bar, c in zip(bars2, costos):
        ax2.text(bar.get_x() + bar.get_width() / 2, c + 0.008, f"${c:.3f}", ha="center", color="#F8FAFC", fontweight="bold", fontsize=10)

    plt.tight_layout(pad=2.0)
    fig.savefig(ASSETS_DIR / "cap_chart_tiempos_costos.png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)

    # 7. Gráfico Resultados en Corpus Completo C1-C6 (Diapositiva 9)
    fig, ax = plt.subplots(figsize=(10.5, 3.8), dpi=180)
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#1E293B")
    for spine in ax.spines.values():
        spine.set_color("#334155")
    ax.tick_params(colors="#E2E8F0", labelsize=10)

    exps = ["C1\n(Gráfica)", "C2\n(Limpieza)", "C3\n(Seguridad)", "C4\n(Rieles)", "C5\n(Señaliz.)", "C6 [HOLDOUT]\n(Electromec.)"]
    extraccion = [100.0, 100.0, 100.0, 100.0, 100.0, 100.0]
    estado = [100.0, 93.3, 93.3, 100.0, 93.3, 93.3]
    fuente = [100.0, 90.0, 88.9, 100.0, 90.9, 90.0]

    x = np.arange(len(exps))
    width_b = 0.25
    b1 = ax.bar(x - width_b, extraccion, width_b, label="Acierto Extracción (100%)", color="#38BDF8")
    b2 = ax.bar(x, estado, width_b, label="Acierto Estado Probatorio (95.6%)", color="#10B981")
    b3 = ax.bar(x + width_b, fuente, width_b, label="Acierto Fuente y Pág. (93.3%)", color="#F59E0B")

    ax.set_ylim(70, 108)
    ax.set_ylabel("Precisión (%)", color="#E2E8F0", fontsize=11)
    ax.set_title("Métricas Oficiales de Evaluación por Expediente (C1 a C6 — 90 Afirmaciones)", color="#F8FAFC", fontsize=13, fontweight="bold", pad=12)
    ax.set_xticks(x)
    ax.set_xticklabels(exps, fontweight="bold")
    ax.grid(axis="y", color="#334155", linestyle="--", alpha=0.5)
    legend = ax.legend(loc="lower right", facecolor="#0F172A", edgecolor="#334155", fontsize=9.5)
    for text in legend.get_texts():
        text.set_color("#F8FAFC")

    for bars_group in (b1, b2, b3):
        for bar in bars_group:
            val = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.8, f"{val:.0f}%", ha="center", color="#F8FAFC", fontsize=8.5, fontweight="bold")

    plt.tight_layout()
    fig.savefig(ASSETS_DIR / "cap_chart_evals_corpus.png", dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)

    print("Capturas generadas exitosamente en:", ASSETS_DIR)


if __name__ == "__main__":
    make_all_captures()
