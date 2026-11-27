"""
Generador integral de la presentación ejecutiva `caso_trenes_presentacion.pptx` (11 diapositivas).
Construye un archivo OpenXML (.pptx) 16:9 nativo y editable con formas, tarjetas, textos
y capturas reales de alta resolución (imágenes IA, capturas de terminal, código, PDFs y gráficos).
"""
from __future__ import annotations

import os
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageFont

import generar_capturas

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets_presentacion"
BRAIN_DIR = Path(r"C:\Users\TALIGENT\.gemini\antigravity\brain\ef2d6684-123b-4e93-a70c-fff88c5d5fb2")

# Dimensiones 16:9 en pulgadas (13.333 x 7.5) -> EMUs (1 inch = 914400 EMUs)
EMU_PER_INCH = 914400
SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
SLIDE_W = int(SLIDE_W_IN * EMU_PER_INCH)  # 12191695 -> usamos 12192000 estándar
SLIDE_H = int(SLIDE_H_IN * EMU_PER_INCH)  # 6858000


def in_to_emu(val_in: float) -> int:
    return int(round(val_in * EMU_PER_INCH))


def get_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    return generar_capturas.get_font(size, bold=bold, mono=mono)


def generar_diagramas_adicionales() -> None:
    """Genera los diagramas visuales en PNG de alta definición para las diapositivas 4, 5, 6, 10 y 11."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Diagrama Flujo 5 Etapas (Diapositiva 4)
    w, h = 1500, 310
    img = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    f_num = get_font(16, bold=True, mono=True)
    f_tit = get_font(20, bold=True)
    f_sub = get_font(15, bold=False)
    f_tag = get_font(14, bold=True, mono=True)

    etapas = [
        ("ETAPA 1", "Entrada Corpus", "DEM + CON + DOC-1..6\npypdf / Base64 nativo\n14.493 tokens (C1)", (56, 189, 248), "correr.py"),
        ("ETAPA 2", "Subagente Extractor", "Lee solo DEM (6 págs.)\nExtrae 15 afirmaciones\nTiempo: ~3.1 seg", (168, 85, 247), "extraer_items()"),
        ("ETAPA 3", "Cache Warmup (AF-01)", "Verifica AF-01 primero\nEscribe 14.120 tok en caché\nTTL 5 min (Anthropic)", (245, 158, 11), "cache_control"),
        ("ETAPA 4", "Fan-out Paralelo (x14)", "ThreadPool (5 workers)\nAF-02..AF-15 leen caché\nDescuento -90% input", (16, 185, 129), "verificar_item()"),
        ("ETAPA 5", "Fan-in + Evals", "Valida VeredictoPydantic\nGenera JSON + Métricas\n100% Precisión en 20.7s", (6, 182, 212), "evals.py"),
    ]
    box_w = 262
    gap = 34
    start_x = 22
    for i, (num, tit, desc, col, tag) in enumerate(etapas):
        x = start_x + i * (box_w + gap)
        y1, y2 = 18, h - 18
        draw.rounded_rectangle((x, y1, x + box_w, y2), radius=16, fill=(30, 41, 59), outline=col, width=3)
        draw.rounded_rectangle((x + 14, y1 + 14, x + 115, y1 + 42), radius=8, fill=col)
        draw.text((x + 24, y1 + 18), num, font=f_num, fill=(15, 23, 42))
        draw.text((x + 16, y1 + 56), tit, font=f_tit, fill=(248, 250, 252))
        dy = y1 + 92
        for line in desc.split("\n"):
            draw.text((x + 16, dy), line, font=f_sub, fill=(203, 213, 225))
            dy += 25
        draw.rounded_rectangle((x + 16, y2 - 44, x + box_w - 16, y2 - 14), radius=6, fill=(15, 23, 42), outline=(71, 85, 105), width=1)
        draw.text((x + 26, y2 - 38), tag, font=f_tag, fill=col)

        if i < len(etapas) - 1:
            ax1 = x + box_w + 4
            ax2 = ax1 + gap - 8
            ay = h // 2
            draw.line((ax1, ay, ax2, ay), fill=(148, 163, 184), width=4)
            draw.polygon([(ax2, ay), (ax2 - 10, ay - 7), (ax2 - 10, ay + 7)], fill=(56, 189, 248))

    img.save(ASSETS_DIR / "diag_flujo_5_etapas.png", "PNG")

    # 2. Mapa de los 10 Archivos .py (Diapositiva 5)
    w, h = 1520, 680
    img = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    f_cat = get_font(17, bold=True)
    f_file = get_font(19, bold=True, mono=True)
    f_body = get_font(15, bold=False)

    archivos = [
        # Fila 1 (5 archivos)
        ("1. contrato.py", "CAPA DE DATOS", "TypedDict y Pydantic v2\nDocumento, Item, Evidencia\ny VeredictoPydantic.", (56, 189, 248)),
        ("2. criterio.py", "REGLAS DE NEGOCIO", "Prompts legales (Extracción\ny Verificación) + Schema JSON\nTOOL_VEREDICTO.", (56, 189, 248)),
        ("3. servidor_mcp.py", "SERVIDOR FASTMCP", "Expone listar_documentos,\nleer_documento y buscar()\ncon mitigación anti-inyección.", (168, 85, 247)),
        ("4. subagentes.py", "NÚCLEO SUBAGENTES", "extraer_items() y verificar_item()\nPrompt Caching, Backoff+Jitter,\nmodo pypdf y --base64.", (16, 185, 129)),
        ("5. orquestador.py", "PARALELISMO FAN-OUT", "Warmup AF-01 + ThreadPool\n(max_workers=5), consolidación\ny cálculo real de costos USD.", (16, 185, 129)),
        # Fila 2 (5 archivos)
        ("6. correr.py", "CLI PRINCIPAL + BATCH", "Punto de entrada: 1 caso,\n--todos, --contar, --base64,\n--batch (-50%) y recolección.", (245, 158, 11)),
        ("7. agente.py", "AGENTE ÚNICO (MCP)", "Arquitectura secuencial sin\nsubagentes (~52 tool calls)\npara benchmark comparativo.", (239, 68, 68)),
        ("8. evals.py", "HARNESS EVALUACIÓN", "Mide Acierto de Extracción,\nAcierto de Estado y Fuente\ncontra referencia.json.", (6, 182, 212)),
        ("9. explorar.py", "INSPECTOR + Q&A", "Tabla visual en consola,\ninspección lado a lado por ítem\ny chat natural (--preguntar).", (6, 182, 212)),
        ("10. contar.py", "AUDITOR DE TOKENS", "Pre-calcula tokens exactos\nde cada PDF con Anthropic\ncount_tokens antes de correr.", (148, 163, 184)),
    ]
    cw, ch = 280, 295
    gx, gy = 20, 35
    for idx, (fname, cat, body, col) in enumerate(archivos):
        r = idx // 5
        c = idx % 5
        x = 20 + c * (cw + gx)
        y = 20 + r * (ch + gy)
        draw.rounded_rectangle((x, y, x + cw, y + ch), radius=16, fill=(30, 41, 59), outline=col, width=3)
        draw.rounded_rectangle((x + 14, y + 14, x + cw - 14, y + 44), radius=8, fill=(15, 23, 42))
        draw.text((x + 22, y + 19), cat, font=f_cat, fill=col)
        draw.text((x + 16, y + 60), fname, font=f_file, fill=(255, 255, 255))
        draw.line((x + 16, y + 94, x + cw - 16, y + 94), fill=(71, 85, 105), width=1)
        by = y + 110
        for line in body.split("\n"):
            draw.text((x + 16, by), line, font=f_body, fill=(203, 213, 225))
            by += 26

    img.save(ASSETS_DIR / "diag_mapa_10_archivos.png", "PNG")

    # 3. Matriz Agente Propio vs ChatGPT / Gemini / NotebookLM (Diapositiva 10)
    w, h = 1480, 620
    img = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    f_h = get_font(19, bold=True)
    f_cell = get_font(16, bold=False)
    f_cell_b = get_font(16, bold=True)

    cols = [
        ("DIMENSIÓN TÉCNICA", 280, (30, 41, 59)),
        ("CHATBOTS (ChatGPT / Gemini)", 370, (69, 26, 38)),
        ("NOTEBOOKLM (RAG Cerrado)", 370, (69, 45, 20)),
        ("AGENTE PROPIO (caso-trenes)", 420, (6, 78, 59)),
    ]
    rows = [
        ("Aislamiento por Ítem", "No (1 ventana mezcla las 15 AF)", "No (Contexto conversacional único)", "Sí (15 subagentes con contexto limpio)"),
        ("Contrato de Salida", "Texto libre / Markdown inestable", "Prosa con citas manuales", "JSON estricto (VeredictoPydantic)"),
        ("Regla Legal 2 Pasos", "Confunde negativa en CON con prueba", "No distingue valor legal DEM vs CON", "Codificada: CON solo modula confianza"),
        ("Evaluación Reproducible", "Subjetiva a ojo humano", "Sin arnés de regresión", "evals.py automatizado (90 ítems)"),
        ("Costo y Escalabilidad", "Suscripción manual / Copy-Paste", "Límite de carga manual por cuaderno", "$0.036-$0.056/caso (Cache + Batch API)"),
        ("Seguridad y Gobernanza", "Sin hooks ni control de ejecución", "Caja negra sin integración ERP/API", "Hooks (guardia_bash.py) + FastMCP"),
    ]

    x = 15
    y = 15
    for title, cw_i, bg in cols:
        draw.rounded_rectangle((x, y, x + cw_i - 8, y + 58), radius=10, fill=bg, outline=(100, 116, 139), width=2)
        draw.text((x + 16, y + 17), title, font=f_h, fill=(255, 255, 255))
        x += cw_i

    y += 70
    for dim, c_chat, c_nb, c_own in rows:
        x = 15
        vals = [
            (dim, cols[0][1], (30, 41, 59), (248, 250, 252), True),
            ("✗  " + c_chat, cols[1][1], (30, 25, 35), (252, 165, 165), False),
            ("△  " + c_nb, cols[2][1], (35, 30, 25), (253, 224, 71), False),
            ("✓  " + c_own, cols[3][1], (15, 45, 40), (110, 231, 183), True),
        ]
        for txt, cw_i, bg, fg, is_b in vals:
            draw.rounded_rectangle((x, y, x + cw_i - 8, y + 76), radius=8, fill=bg, outline=(51, 65, 85), width=1)
            draw.text((x + 14, y + 25), txt, font=f_cell_b if is_b else f_cell, fill=fg)
            x += cw_i
        y += 86

    img.save(ASSETS_DIR / "diag_comparativa_llms.png", "PNG")

    # 4. Hoja de Ruta V2.0 (Diapositiva 11)
    w, h = 1500, 620
    img = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    f_p = get_font(22, bold=True)
    f_b = get_font(16, bold=False)
    f_m = get_font(15, bold=True, mono=True)

    pilares = [
        (
            "1. CASCADA POR CONFIANZA (MODEL ROUTING)",
            (56, 189, 248),
            [
                "• Nivel 1 (Rápido y Económico): Claude Haiku 4.5 audita las 15 afirmaciones ($0.056/caso).",
                "• Filtro Automático: Si confianza == 'media' o 'baja' (~15% de los ítems complejos),",
                "  el orquestador re-ejecuta SOLO ese ítem con Claude Sonnet 4.6 / Opus 4.6.",
                "• Impacto: Eleva el acierto al ~99% manteniendo el costo promedio bajo $0.08 USD.",
            ],
            "Ahorro 80% vs Opus puro | Precisión objetivo: >99%",
        ),
        (
            "2. RAG HÍBRIDO PARA LEGAJOS DE +500 PÁGINAS",
            (168, 85, 247),
            [
                "• Desafío: Expedientes judiciales reales con pericias de +500 páginas superan el caché ideal.",
                "• Solución: Indexación híbrida por página: BM25 léxico (exacto para N° factura/remito/CUIT)",
                "  + Embeddings densos semánticos + Reranker Cross-Encoder.",
                "• El subagente verificador recibe el Top-12 de páginas relevantes con citación exacta.",
            ],
            "Escala de 35 págs. a +2.000 págs. por expediente",
        ),
        (
            "3. GUARDRAILS DETERMINISTAS POST-VERIFICACIÓN",
            (16, 185, 129),
            [
                "• Verificador sintáctico post-LLM en Python antes de aceptar el VeredictoPydantic.",
                "• Comprueba por subcadena / distancia Levenshtein que evidencia.fragmento exista",
                "  literalmente dentro del texto extraído de documento_id en la página indicada.",
                "• Si detecta alucinación de cita o página, fuerza re-intento automático con feedback.",
            ],
            "0% Alucinaciones de citas o páginas inexistentes",
        ),
        (
            "4. INTERFAZ HUMAN-IN-THE-LOOP (HITL) PARA ESTUDIOS Y JUZGADOS",
            (245, 158, 11),
            [
                "• Evolución de explorar.py hacia un Dashboard Web interactivo lado a lado:",
                "  Izquierda: Tabla de las 15 afirmaciones con semáforo probatorio y filtro por confianza.",
                "  Derecha: Visor PDF nativo abierto en la página exacta con el fragmento resaltado en amarillo.",
                "• Botón de validación humana ('Aprobar / Rectificar') con exportación directa a Word/PDF.",
            ],
            "Reducción del tiempo de sentencia/contestación en 95%",
        ),
    ]

    pw, ph = 720, 280
    for i, (tit, col, bullets, badge) in enumerate(pilares):
        r = i // 2
        c = i % 2
        x = 20 + c * (pw + 30)
        y = 18 + r * (ph + 26)
        draw.rounded_rectangle((x, y, x + pw, y + ph), radius=16, fill=(30, 41, 59), outline=col, width=3)
        draw.text((x + 22, y + 18), tit, font=f_p, fill=col)
        draw.line((x + 22, y + 54, x + pw - 22, y + 54), fill=(71, 85, 105), width=1)
        by = y + 68
        for b in bullets:
            draw.text((x + 22, by), b, font=f_b, fill=(226, 232, 240))
            by += 32
        draw.rounded_rectangle((x + 22, y + ph - 48, x + pw - 22, y + ph - 14), radius=8, fill=(15, 23, 42))
        draw.text((x + 34, y + ph - 40), badge, font=f_m, fill=col)

    img.save(ASSETS_DIR / "diag_roadmap_v2.png", "PNG")


class NativePPTXBuilder:
    """Construye un archivo .pptx OpenXML 16:9 estándar con formas nativas, textos editables e imágenes."""

    def __init__(self) -> None:
        self.slides_xml: list[str] = []
        self.slides_rels: list[list[tuple[str, str]]] = []
        self.media_files: dict[str, Path] = {}
        self._shape_id = 10

    def _next_id(self) -> int:
        self._shape_id += 1
        return self._shape_id

    def add_slide(self, bg_hex: str = "0B1120") -> int:
        idx = len(self.slides_xml)
        self.slides_xml.append("")
        self.slides_rels.append([])
        self._current_shapes: list[str] = []
        self._current_bg = bg_hex
        self._current_idx = idx
        return idx

    def finalize_slide(self) -> None:
        shapes_str = "\n".join(self._current_shapes)
        xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg>
      <p:bgPr>
        <a:solidFill><a:srgbClr val="{self._current_bg}"/></a:solidFill>
        <a:effectLst/>
      </p:bgPr>
    </p:bg>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" cy="0"/>
        </a:xfrm>
      </p:grpSpPr>
{shapes_str}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>"""
        self.slides_xml[self._current_idx] = xml

    def add_box(
        self,
        x_in: float,
        y_in: float,
        w_in: float,
        h_in: float,
        paragraphs: list[tuple[str, int, str, bool]] | None = None,
        fill_hex: str | None = None,
        line_hex: str | None = None,
        line_pt: float = 1.5,
        rounded: bool = False,
        align: str = "l",
        valign: str = "t",
        font_name: str = "Segoe UI",
        pad_in: tuple[float, float, float, float] = (0.12, 0.08, 0.12, 0.08),
    ) -> None:
        """Agrega un cuadro de texto o tarjeta nativa editable de PowerPoint."""
        sid = self._next_id()
        x, y, cx, cy = in_to_emu(x_in), in_to_emu(y_in), in_to_emu(w_in), in_to_emu(h_in)
        geom = "roundRect" if rounded else "rect"
        av_lst = '<a:avLst><a:gd name="adj" fmla="val 6000"/></a:avLst>' if rounded else "<a:avLst/>"

        fill_xml = f'<a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>' if fill_hex else "<a:noFill/>"
        if line_hex:
            w_emu = int(line_pt * 12700)
            line_xml = f'<a:ln w="{w_emu}"><a:solidFill><a:srgbClr val="{line_hex}"/></a:solidFill></a:ln>'
        else:
            line_xml = "<a:ln><a:noFill/></a:ln>"

        l_ins = in_to_emu(pad_in[0])
        t_ins = in_to_emu(pad_in[1])
        r_ins = in_to_emu(pad_in[2])
        b_ins = in_to_emu(pad_in[3])

        paras_xml = []
        if not paragraphs:
            paras_xml.append('<a:p><a:endParaRPr lang="es-AR"/></a:p>')
        else:
            for text, sz_pt, col_hex, is_bold in paragraphs:
                b_attr = ' b="1"' if is_bold else ' b="0"'
                sz_val = int(sz_pt * 100)
                escaped = escape(text)
                paras_xml.append(
                    f"""<a:p>
          <a:pPr algn="{align}">
            <a:lnSpc><a:spcPct val="115000"/></a:lnSpc>
            <a:spcAft><a:spcPts val="300"/></a:spcAft>
          </a:pPr>
          <a:r>
            <a:rPr lang="es-AR" sz="{sz_val}"{b_attr} dirty="0">
              <a:solidFill><a:srgbClr val="{col_hex}"/></a:solidFill>
              <a:latin typeface="{font_name}"/>
              <a:cs typeface="{font_name}"/>
            </a:rPr>
            <a:t>{escaped}</a:t>
          </a:r>
        </a:p>"""
                )

        body_str = "\n".join(paras_xml)
        sp_xml = f"""      <p:sp>
        <p:nvSpPr>
          <p:cNvPr id="{sid}" name="Shape {sid}"/>
          <p:cNvSpPr/>
          <p:nvPr/>
        </p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
          <a:prstGeom prst="{geom}">{av_lst}</a:prstGeom>
          {fill_xml}
          {line_xml}
        </p:spPr>
        <p:txBody>
          <a:bodyPr wrap="square" lIns="{l_ins}" tIns="{t_ins}" rIns="{r_ins}" bIns="{b_ins}" anchor="{valign}"/>
          <a:lstStyle/>
          {body_str}
        </p:txBody>
      </p:sp>"""
        self._current_shapes.append(sp_xml)

    def add_picture(
        self,
        img_path: Path,
        x_in: float,
        y_in: float,
        w_in: float,
        h_in: float | None = None,
    ) -> None:
        """Incrusta una imagen PNG/JPG manteniendo su relación de aspecto."""
        with Image.open(img_path) as im:
            iw, ih = im.size
        if h_in is None:
            h_in = w_in * (ih / iw)

        media_name = f"media_{len(self.media_files) + 1}{img_path.suffix.lower()}"
        for existing_name, existing_path in self.media_files.items():
            if existing_path == img_path:
                media_name = existing_name
                break
        else:
            self.media_files[media_name] = img_path

        rels = self.slides_rels[self._current_idx]
        r_id = f"rId{len(rels) + 2}"
        rels.append((r_id, f"../media/{media_name}"))

        sid = self._next_id()
        x, y, cx, cy = in_to_emu(x_in), in_to_emu(y_in), in_to_emu(w_in), in_to_emu(h_in)
        pic_xml = f"""      <p:pic>
        <p:nvPicPr>
          <p:cNvPr id="{sid}" name="{escape(img_path.name)}"/>
          <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
          <p:nvPr/>
        </p:nvPicPr>
        <p:blipFill>
          <a:blip r:embed="{r_id}"/>
          <a:stretch><a:fillRect/></a:stretch>
        </p:blipFill>
        <p:spPr>
          <a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
        </p:spPr>
      </p:pic>"""
        self._current_shapes.append(pic_xml)

    def add_header(self, slide_num: int, tag: str, title: str, subtitle: str) -> None:
        """Encabezado corporativo unificado para las diapositivas 3 a 11."""
        # Barra superior de acento cian
        self.add_box(0.0, 0.0, 13.333, 0.07, fill_hex="06B6D4")
        # Etiqueta de sección
        self.add_box(
            0.55, 0.22, 4.2, 0.34,
            [(tag, 10, "0B1120", True)],
            fill_hex="38BDF8", rounded=True, align="ctr", valign="ctr",
            pad_in=(0.05, 0.02, 0.05, 0.02),
        )
        # Número de diapositiva arriba a la derecha
        self.add_box(
            11.8, 0.20, 1.0, 0.36,
            [(f"{slide_num:02d} / 11", 11, "94A3B8", True)],
            fill_hex="1E293B", line_hex="334155", rounded=True, align="ctr", valign="ctr",
            pad_in=(0.04, 0.02, 0.04, 0.02),
        )
        # Título y subtítulo
        self.add_box(
            0.55, 0.62, 12.2, 0.50,
            [(title, 24, "F8FAFC", True)],
            pad_in=(0.0, 0.0, 0.0, 0.0),
        )
        self.add_box(
            0.55, 1.12, 12.2, 0.35,
            [(subtitle, 13, "94A3B8", False)],
            pad_in=(0.0, 0.0, 0.0, 0.0),
        )

    def save(self, out_path: Path) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. [Content_Types].xml
            slide_overrides = "\n".join(
                f'  <Override PartName="/ppt/slides/slide{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
                for i in range(len(self.slides_xml))
            )
            content_types = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Default Extension="jpg" ContentType="image/jpeg"/>
  <Default Extension="jpeg" ContentType="image/jpeg"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>
  <Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>
  <Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>
{slide_overrides}
</Types>"""
            zf.writestr("[Content_Types].xml", content_types)

            # 2. _rels/.rels
            root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""
            zf.writestr("_rels/.rels", root_rels)

            # 3. ppt/presentation.xml & ppt/_rels/presentation.xml.rels
            sld_id_lst = "\n".join(
                f'    <p:sldId id="{256 + i}" r:id="rId{i + 2}"/>'
                for i in range(len(self.slides_xml))
            )
            pres_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
                saveSubsetFonts="1">
  <p:sldMasterIdLst>
    <p:sldMasterId id="2147483648" r:id="rId1"/>
  </p:sldMasterIdLst>
  <p:sldIdLst>
{sld_id_lst}
  </p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/>
  <p:notesSz cx="{SLIDE_H}" cy="{SLIDE_W}"/>
</p:presentation>"""
            zf.writestr("ppt/presentation.xml", pres_xml)

            pres_rels_items = [
                '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
            ]
            for i in range(len(self.slides_xml)):
                pres_rels_items.append(
                    f'  <Relationship Id="rId{i + 2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i + 1}.xml"/>'
                )
            base_r = len(self.slides_xml) + 2
            pres_rels_items.extend([
                f'  <Relationship Id="rId{base_r}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps" Target="presProps.xml"/>',
                f'  <Relationship Id="rId{base_r+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps" Target="viewProps.xml"/>',
                f'  <Relationship Id="rId{base_r+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>',
                f'  <Relationship Id="rId{base_r+3}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles" Target="tableStyles.xml"/>',
            ])
            pres_rels = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
{chr(10).join(pres_rels_items)}
</Relationships>"""
            zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels)

            # 4. Propiedades y estilos auxiliares
            zf.writestr(
                "ppt/presProps.xml",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentationPr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
            )
            zf.writestr(
                "ppt/viewProps.xml",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:viewPr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
            )
            zf.writestr(
                "ppt/tableStyles.xml",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>',
            )

            # 5. Master, Layout y Theme
            zf.writestr(
                "ppt/slideLayouts/slideLayout1.xml",
                """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>""",
            )
            zf.writestr(
                "ppt/slideLayouts/_rels/slideLayout1.xml.rels",
                """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>""",
            )
            zf.writestr(
                "ppt/slideMasters/slideMaster1.xml",
                """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>""",
            )
            zf.writestr(
                "ppt/slideMasters/_rels/slideMaster1.xml.rels",
                """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>""",
            )
            zf.writestr(
                "ppt/theme/theme1.xml",
                """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office Theme">
  <a:themeElements>
    <a:clrScheme name="Office">
      <a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>
      <a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="0F172A"/></a:dk2>
      <a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="06B6D4"/></a:accent1>
      <a:accent2><a:srgbClr val="10B981"/></a:accent2>
      <a:accent3><a:srgbClr val="F59E0B"/></a:accent3>
      <a:accent4><a:srgbClr val="EF4444"/></a:accent4>
      <a:accent5><a:srgbClr val="8B5CF6"/></a:accent5>
      <a:accent6><a:srgbClr val="3B82F6"/></a:accent6>
      <a:hlink><a:srgbClr val="38BDF8"/></a:hlink>
      <a:folHlink><a:srgbClr val="818CF8"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Office">
      <a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="Office">
      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="25400"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="38100"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>""",
            )

            # 6. Slides y sus relaciones
            for i, s_xml in enumerate(self.slides_xml):
                zf.writestr(f"ppt/slides/slide{i + 1}.xml", s_xml)
                rel_lines = [
                    '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                ]
                for r_id, target in self.slides_rels[i]:
                    rel_lines.append(
                        f'  <Relationship Id="{r_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{target}"/>'
                    )
                s_rels = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
{chr(10).join(rel_lines)}
</Relationships>"""
                zf.writestr(f"ppt/slides/_rels/slide{i + 1}.xml.rels", s_rels)

            # 7. Archivos de imagen en ppt/media/
            for m_name, m_path in self.media_files.items():
                zf.write(m_path, f"ppt/media/{m_name}")


def build_presentation() -> Path:
    generar_capturas.make_all_captures()
    generar_diagramas_adicionales()

    hero1 = BRAIN_DIR / "slide1_hero_1793901745190.jpg"
    hero2 = BRAIN_DIR / "slide2_problem_vs_ai_1793901775737.jpg"
    if hero1.exists():
        shutil.copy2(hero1, ASSETS_DIR / "slide1_hero.jpg")
    if hero2.exists():
        shutil.copy2(hero2, ASSETS_DIR / "slide2_problem_vs_ai.jpg")

    ppt = NativePPTXBuilder()

    # =========================================================================
    # DIAPOSITIVA 1: Portada Profesional e Introducción Ejecutiva (Visual, poco texto)
    # =========================================================================
    ppt.add_slide("070C18")
    ppt.add_box(0.0, 0.0, 13.333, 0.08, fill_hex="06B6D4")
    # Imagen Hero grande a la derecha (ocupa casi toda la mitad derecha)
    ppt.add_box(5.45, 0.55, 7.45, 4.35, fill_hex="0F172A", line_hex="06B6D4", line_pt=2.0, rounded=True)
    ppt.add_picture(ASSETS_DIR / "slide1_hero.jpg", 5.55, 0.65, 7.25)

    # Mini-captura flotante de terminal debajo de la ilustración hero
    ppt.add_picture(ASSETS_DIR / "cap_terminal_orquestador_c1.png", 5.55, 4.98, 7.25)

    # Columna izquierda minimalista y de alto impacto
    ppt.add_box(
        0.55, 0.65, 4.4, 0.40,
        [("SISTEMA MULTI-AGENTE IA • LEGALTECH", 11, "070C18", True)],
        fill_hex="38BDF8", rounded=True, align="ctr", valign="ctr",
    )
    ppt.add_box(
        0.55, 1.25, 4.7, 1.85,
        [
            ("Auditoría Probatoria", 34, "FFFFFF", True),
            ("Automatizada", 34, "38BDF8", True),
            ("Caso Trenes Regionales S.E.", 18, "94A3B8", True),
        ],
        pad_in=(0.0, 0.0, 0.0, 0.0),
    )
    ppt.add_box(
        0.55, 3.25, 4.65, 0.85,
        [
            ("Verificación documental autónoma de demandas judiciales mediante subagentes paralelos, FastMCP y Prompt Caching.", 13, "CBD5E1", False),
        ],
        pad_in=(0.0, 0.0, 0.0, 0.0),
    )

    # 3 Tarjetas KPI minimalistas con números grandes
    kpis_s1 = [
        ("20.7 s", "Por Expediente (8.1x más rápido)", "10B981"),
        ("100 %", "Precisión en Caso C1 (15/15 AF)", "38BDF8"),
        ("$0.056", "Costo Real USD con Prompt Cache", "F59E0B"),
    ]
    for i, (big, desc, col) in enumerate(kpis_s1):
        y_k = 4.25 + i * 0.92
        ppt.add_box(
            0.55, y_k, 4.65, 0.78,
            [
                (f"{big}   |   {desc}", 15, "F8FAFC", True),
            ],
            fill_hex="111C2D", line_hex=col, line_pt=2.0, rounded=True, valign="ctr",
            pad_in=(0.20, 0.08, 0.15, 0.08),
        )
    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 2: El Problema Real: De 3 Horas Manuales a 20 Segundos (Muy visual)
    # =========================================================================
    ppt.add_slide("070C18")
    ppt.add_header(
        2,
        "EL PROBLEMA REAL",
        "De 3 Horas de Revisión Manual a 20 Segundos Automáticos",
        "Caso C1: Gráfica del Plata S.A. c/ Trenes Regionales S.E. — 8 PDFs y 15 Afirmaciones Fácticas",
    )

    # Imagen central panorámica split-screen (Manual vs Multi-Agente IA)
    ppt.add_box(0.55, 1.55, 7.65, 4.38, fill_hex="0F172A", line_hex="334155", line_pt=2.0, rounded=True)
    ppt.add_picture(ASSETS_DIR / "slide2_problem_vs_ai.jpg", 0.65, 1.65, 7.45)

    # Captura real del expediente C1 a la derecha
    ppt.add_picture(ASSETS_DIR / "cap_legajo_c1_docs.png", 8.38, 1.55, 4.40)

    # Solo 2 tarjetas visuales debajo (Antes vs Ahora, poquísimo texto y alto contraste)
    ppt.add_box(
        0.55, 6.08, 6.00, 1.12,
        [
            ("ANTES: AUDITORÍA MANUAL (~3 HORAS / LEGAJO)", 14, "F87171", True),
            ("• Cruzar 15 reclamos contra 32 páginas de facturas, remitos y sellos.", 12, "E2E8F0", False),
            ("• Alto riesgo de pasar por alto fechas erróneas (2016 vs 2026) o pagos parciales.", 12, "94A3B8", False),
        ],
        fill_hex="1F1218", line_hex="EF4444", line_pt=2.0, rounded=True,
    )
    ppt.add_box(
        6.78, 6.08, 6.00, 1.12,
        [
            ("AHORA: ORQUESTADOR MULTI-AGENTE (20.7 SEGUNDOS)", 14, "34D399", True),
            ("• 1 Extractor + 15 Verificadores aislados auditando en paralelo (5 hilos).", 12, "E2E8F0", False),
            ("• Detecta las 7 contradicciones y 4 faltas de respaldo con cita exacta ($0.056).", 12, "94A3B8", False),
        ],
        fill_hex="0D2322", line_hex="10B981", line_pt=2.0, rounded=True,
    )
    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 3: Estructura del Legajo Judicial: DEM, CON, DOC-1..N y referencia.json
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        3,
        "ESTRUCTURA DE DATOS",
        "Anatomía del Legajo Judicial: DEM, CON, DOC-1..N y referencia.json",
        "Organización estandarizada de los 6 expedientes (C1 a C6) y capturas reales del Caso C1",
    )

    cards_s3 = [
        ("1. DEM (Escrito de Demanda)", "38BDF8", [
            "• Archivo: escritos/Demanda_C1.pdf (6 págs.).",
            "• Contiene el relato de la actora y los montos reclamados.",
            "• El Subagente Extractor aísla de aquí las 15 afirmaciones (AF-01 a AF-15).",
        ]),
        ("2. CON (Contestación de Demanda)", "F59E0B", [
            "• Archivo: escritos/Contestacion_C1.pdf (4 págs.).",
            "• Contiene las negativas de Trenes Regionales S.E.",
            "• Regla de oro: Su negativa NO prueba contradicción; solo modula confianza.",
        ]),
        ("3. DOC-1 a DOC-6 (Prueba Documental)", "10B981", [
            "• Orden de compra, Facturas MiPyME, Remitos, Cert. contable, Notas y Transferencia.",
            "• Única fuente válida para clasificar 'respaldada' o 'contradicha'.",
        ]),
        ("4. referencia.json (Ground Truth Oficial)", "A855F7", [
            "• Etiqueta esperada por ítem (estado, documento_esperado, paginas_aceptadas).",
            "• Usado exclusivamente por evals.py para medir precisión sin sesgo.",
        ]),
    ]
    for i, (tit, col, lines) in enumerate(cards_s3):
        y_c = 1.62 + i * 1.38
        paras = [(tit, 14, col, True)] + [(ln, 11, "E2E8F0", False) for ln in lines]
        ppt.add_box(0.55, y_c, 5.35, 1.26, paras, fill_hex="1E293B", line_hex=col, line_pt=1.8, rounded=True)

    # Captura real de las 4 piezas del legajo C1 a la derecha
    ppt.add_picture(ASSETS_DIR / "cap_legajo_c1_docs.png", 6.10, 1.62, 6.68)
    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 4: El Flujo en 5 Etapas (Entrada -> Extractor -> Warmup -> Fan-out -> Evals)
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        4,
        "PIPELINE DE EJECUCIÓN",
        "El Flujo en 5 Etapas: Extracción, Cache Warmup y Fan-out Paralelo",
        "Cómo orquestador.py combina paralelismo de hilos con Prompt Caching para bajar tiempos y costos",
    )

    # Diagrama horizontal de las 5 etapas arriba
    ppt.add_picture(ASSETS_DIR / "diag_flujo_5_etapas.png", 0.55, 1.55, 12.23)

    # Abajo izquierda: Captura real de terminal corriendo correr.py C1
    ppt.add_picture(ASSETS_DIR / "cap_terminal_orquestador_c1.png", 0.55, 4.18, 6.95)

    # Abajo derecha: Explicación clave del patrón Cache Warmup + Fan-out
    ppt.add_box(
        7.68, 4.18, 5.10, 3.00,
        [
            ("¿Por qué verificar AF-01 antes del Fan-out?", 16, "F59E0B", True),
            ("1. Evita la condición de carrera en caché:", 13, "38BDF8", True),
            ("   Si lanzáramos los 15 hilos al mismo tiempo en frío, los 15 pagarían escritura de caché (+25% costo).", 11, "E2E8F0", False),
            ("2. Calentamiento Sincrónico (AF-01):", 13, "10B981", True),
            ("   AF-01 escribe los 14.120 tokens del corpus en la caché efímera de Anthropic (TTL 5 minutos).", 11, "E2E8F0", False),
            ("3. Fan-out en Caliente (AF-02 a AF-15):", 13, "A855F7", True),
            ("   Los 14 ítems restantes corren de a 5 en paralelo leyendo la caché con 90% de descuento ($0.10/MTok).", 11, "E2E8F0", False),
        ],
        fill_hex="1E293B", line_hex="F59E0B", line_pt=2.0, rounded=True,
    )
    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 5: Arquitectura de Código I: Mapeo de los 10 Archivos .py
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        5,
        "ARQUITECTURA DE CÓDIGO I",
        "Mapeo Modular y Responsabilidad de los 10 Archivos .py",
        "Separación limpia entre contratos de datos, criterios legales, herramientas MCP, orquestación y evaluación",
    )

    ppt.add_picture(ASSETS_DIR / "diag_mapa_10_archivos.png", 0.55, 1.58, 12.23)
    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 6: Arquitectura de Código II: Técnicas Agénticas y Verificación en 2 Pasos
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        6,
        "ARQUITECTURA DE CÓDIGO II",
        "Técnicas Agénticas, Aislamiento y Regla de Verificación en 2 Pasos",
        "Implementación en subagentes.py y criterio.py para garantizar precisión jurídica y determinismo",
    )

    # Izquierda: Captura real de código de subagentes.py
    ppt.add_picture(ASSETS_DIR / "cap_codigo_subagentes.png", 0.55, 1.62, 6.75)

    # Derecha: 3 tarjetas técnicas explicando las decisiones de diseño
    pilares_s6 = [
        ("1. Regla Probatoria en 2 Pasos (criterio.py)", "38BDF8", [
            "• Paso 1 (Prueba Documental DOC-1..N): Define el estado ('respaldada', 'contradicha' o 'sin_respaldo').",
            "• Paso 2 (Contestación CON): La simple negativa de la demandada NUNCA contradice; si el ítem queda 'sin_respaldo' y CON lo niega, baja la confianza de 'alta' a 'media'.",
        ]),
        ("2. Aislamiento de Contexto y Anti-Inyección", "10B981", [
            "• Cada subagente recibe únicamente 1 afirmación (AF-i) en un historial limpio, evitando contaminación cruzada.",
            "• Documentos envueltos en <documento_prueba> con directiva explícita de ignorar instrucciones dentro de los PDFs.",
        ]),
        ("3. Tool Use Forzado + Esfuerzo High + Backoff", "A855F7", [
            "• tool_choice={'type': 'tool', 'name': 'emitir_veredicto'} obliga a responder según el esquema VeredictoPydantic.",
            "• output_config={'effort': 'high'} mejora la detección de discrepancias numéricas sutiles (ej. u$s 3.802 vs 3.208).",
        ]),
    ]
    for i, (tit, col, lines) in enumerate(pilares_s6):
        y_p = 1.62 + i * 1.84
        paras = [(tit, 14, col, True)] + [(ln, 11, "E2E8F0", False) for ln in lines]
        ppt.add_box(7.48, y_p, 5.30, 1.70, paras, fill_hex="1E293B", line_hex=col, line_pt=1.8, rounded=True)

    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 7: Ejemplo Real Auditoría C1: Gráfica del Plata S.A. c/ Trenes (Fila por Fila)
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        7,
        "CASO DE ESTUDIO REAL (C1)",
        "Auditoría C1: Gráfica del Plata S.A. c/ Trenes (Fila por Fila)",
        "15 afirmaciones auditadas en 20.7s — 4 Respaldadas, 7 Contradichas y 4 Sin Respaldo (100% Acierto)",
    )

    # Izquierda: Captura real de explorar.py C1 con las 15 filas
    ppt.add_picture(ASSETS_DIR / "cap_terminal_explorar_c1.png", 0.55, 1.62, 7.35)

    # Derecha: Zoom a los 4 hallazgos críticos detectados automáticamente
    hallazgos_c1 = [
        ("Hallazgo 1 — Plazo y Factura (AF-02 y AF-06)", "EF4444", [
            "• AF-02: Reclama plazo de 60 días; la OC en DOC-1 pág. 3 fija 30 días corridos.",
            "• AF-06: Reclama factura por u$s 3.802,79; DOC-2 pág. 4 fue emitida por u$s 3.208,79 (transposición de dígitos).",
        ]),
        ("Hallazgo 2 — Remitos Observados (AF-04 y AF-05)", "F59E0B", [
            "• AF-04: Afirma conformidad total; DOC-3 págs. 5 y 6 tienen sello 'Recibido con observaciones / sin conformar'.",
            "• AF-05: Reclama 8.000 talonarios; el remito consigna 6.500.",
        ]),
        ("Hallazgo 3 — Sello Fechado 10 Años Antes (AF-10)", "A855F7", [
            "• AF-10: Invoca Pronto Despacho del 12/03/2026; el sello de Mesa de Entradas en DOC-5 pág. 2 dice '12 de marzo de 2016'.",
        ]),
        ("Hallazgo 4 — Pago Oculto de $48,9 Millones (AF-15)", "10B981", [
            "• AF-15: Afirma inexistencia de pagos; DOC-6 pág. 1 acredita transferencia por $ 48.920.330,15 cancelando 3 facturas.",
        ]),
    ]
    for i, (tit, col, lines) in enumerate(hallazgos_c1):
        y_h = 1.62 + i * 1.38
        paras = [(tit, 13, col, True)] + [(ln, 10, "E2E8F0", False) for ln in lines]
        ppt.add_box(8.05, y_h, 4.75, 1.28, paras, fill_hex="1E293B", line_hex=col, line_pt=1.8, rounded=True)

    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 8: Comparativa de Arquitecturas: Agente Único (168s) vs Multi-Agente (20.7s)
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        8,
        "BENCHMARK DE ARQUITECTURAS",
        "Agente Único Secuencial (168s) vs. Multi-Agente Paralelo (20.7s)",
        "Comparativa empírica entre agente.py (bucle MCP monolítico) y orquestador.py (Fan-out + Prompt Cache)",
    )

    # Gráfico doble de tiempos y costos arriba
    ppt.add_picture(ASSETS_DIR / "cap_chart_tiempos_costos.png", 0.55, 1.55, 8.20)

    # Resumen numérico a la derecha del gráfico
    ppt.add_box(
        8.90, 1.55, 3.88, 3.25,
        [
            ("VENTAJA MULTI-AGENTE", 16, "10B981", True),
            ("8.1x Más Rápido", 26, "38BDF8", True),
            ("20.7s vs. 168.4s en C1", 12, "94A3B8", False),
            ("77.2% Menor Costo", 22, "F59E0B", True),
            ("$0.056 vs. $0.246 sin caché", 12, "94A3B8", False),
            ("0 Contaminación", 22, "A855F7", True),
            ("15 contextos limpios vs. 1 historial", 12, "94A3B8", False),
        ],
        fill_hex="1E293B", line_hex="10B981", line_pt=2.0, rounded=True,
    )

    # Dos tarjetas inferiores comparando cómo opera cada archivo
    ppt.add_box(
        0.55, 5.00, 6.00, 2.15,
        [
            ("Agente Único Secuencial (agente.py)", 15, "EF4444", True),
            ("• Un solo hilo conversacional que invoca herramientas MCP paso a paso (~45 a 60 rondas de tool_use / tool_result).", 11, "E2E8F0", False),
            ("• El historial crece en cada turno: para cuando verifica AF-15, arrastra el ruido de las 14 afirmaciones previas.", 11, "E2E8F0", False),
            ("• Latencia acumulada: 168.4 segundos por expediente (~17 minutos para C1-C6).", 11, "FCA5A5", True),
        ],
        fill_hex="1F1218", line_hex="EF4444", line_pt=1.8, rounded=True,
    )
    ppt.add_box(
        6.78, 5.00, 6.00, 2.15,
        [
            ("Multi-Agente Paralelo (orquestador.py + subagentes.py)", 15, "10B981", True),
            ("• Desacopla la extracción (1 llamada) de la verificación (15 llamadas atómicas e independientes).", 11, "E2E8F0", False),
            ("• Explota concurrencia I/O con ThreadPoolExecutor(max_workers=5) y comparte el corpus vía Prompt Caching.", 11, "E2E8F0", False),
            ("• Latencia total: 20.7 segundos por expediente (~1.9 minutos para los 6 expedientes).", 11, "6EE7B7", True),
        ],
        fill_hex="0D2322", line_hex="10B981", line_pt=1.8, rounded=True,
    )
    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 9: Resultados en Corpus Completo: 90 Afirmaciones y Análisis Holdout (C6)
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        9,
        "RESULTADOS EN CORPUS COMPLETO",
        "Evaluación sobre 90 Afirmaciones (C1 a C6) y Generalización Holdout",
        "Métricas oficiales con evals.py --todos, auditoría de ground truth en C3 y comparativa pypdf vs. --base64",
    )

    # Izquierda arriba: Gráfico de barras C1-C6
    ppt.add_picture(ASSETS_DIR / "cap_chart_evals_corpus.png", 0.55, 1.55, 7.10)

    # Izquierda abajo: Captura de terminal evals.py --todos
    ppt.add_picture(ASSETS_DIR / "cap_terminal_evals_todos.png", 0.55, 4.35, 7.10)

    # Derecha: 3 tarjetas de análisis (C6 Holdout, Auditoría C3 y pypdf vs Base64)
    cards_s9 = [
        ("Generalización en Expediente Holdout (C6)", "A855F7", [
            "• C6 (Electromecánica Oeste S.A.) se mantuvo reservado sin ajustar prompts sobre sus documentos.",
            "• Resultado Zero-Shot: 100% Extracción (15/15), 93.3% Estado (14/15) y 90.0% Fuente, confirmando ausencia de overfitting.",
        ]),
        ("Hallazgo de Auditoría en Ground Truth (Caso C3 - AF-14)", "F59E0B", [
            "• En C1, C2 y C3 se reclaman intereses moratorios idénticos y la cláusula 5 de DOC-1 dice 'no genera intereses'.",
            "• El verificador detectó que C3 tenía una errata en referencia.json ('respaldada' en vez de 'sin_respaldo'), corregida y documentada.",
        ]),
        ("Comparativa Modo pypdf vs. PDF Nativo (--base64)", "38BDF8", [
            "• pypdf (por defecto): 95.6% precisión global | 14.5k tokens | $0.056 USD/caso.",
            "• --base64 (bloques document): 96.7% precisión | ~24k tokens | $0.095 USD/caso (ideal para tablas complejas o escaneos).",
        ]),
    ]
    for i, (tit, col, lines) in enumerate(cards_s9):
        y_9 = 1.55 + i * 1.88
        paras = [(tit, 13, col, True)] + [(ln, 10, "E2E8F0", False) for ln in lines]
        ppt.add_box(7.82, y_9, 4.96, 1.74, paras, fill_hex="1E293B", line_hex=col, line_pt=1.8, rounded=True)

    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 10: ¿Por qué Desarrollar un Agente Propio vs. ChatGPT / Gemini / NotebookLM?
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        10,
        "DECISIÓN ESTRATÉGICA",
        "¿Por Qué Desarrollar un Agente Propio vs. ChatGPT / Gemini / NotebookLM?",
        "Diferencias críticas entre un asistente conversacional genérico y un pipeline agéntico de grado producción",
    )

    ppt.add_picture(ASSETS_DIR / "diag_comparativa_llms.png", 0.55, 1.58, 12.23)

    ppt.add_box(
        0.55, 6.42, 12.23, 0.78,
        [
            ("CONCLUSIÓN EJECUTIVA: ChatGPT y NotebookLM son excelentes para exploración humana ad-hoc, pero la auditoría legal a escala requiere aislamiento por afirmación, validación Pydantic, reglas procesales codificadas, seguridad (Hooks) y evaluación continua reproducible.", 12, "38BDF8", True),
        ],
        fill_hex="111C2D", line_hex="06B6D4", line_pt=1.8, rounded=True, valign="ctr",
    )
    ppt.finalize_slide()

    # =========================================================================
    # DIAPOSITIVA 11: Hoja de Ruta V2.0: Cascada por Confianza, RAG Híbrido, Guardrails y HITL
    # =========================================================================
    ppt.add_slide("0B1120")
    ppt.add_header(
        11,
        "EVOLUCIÓN Y PRÓXIMOS PASOS",
        "Hoja de Ruta V2.0: Cascada por Confianza, RAG Híbrido, Guardrails y HITL",
        "Cuatro mejoras de ingeniería para escalar el sistema a miles de expedientes judiciales de +500 páginas",
    )

    ppt.add_picture(ASSETS_DIR / "diag_roadmap_v2.png", 0.55, 1.58, 12.23)

    ppt.add_box(
        0.55, 6.45, 12.23, 0.72,
        [
            ("PROYECTO FINAL TRENES — Repositorio completo en caso-trenes/ | 10 módulos Python + FastMCP + Evals + Modos pypdf, Base64 y Batch API", 13, "10B981", True),
        ],
        fill_hex="0D2322", line_hex="10B981", line_pt=1.8, rounded=True, align="ctr", valign="ctr",
    )
    ppt.finalize_slide()

    out_pptx = BASE_DIR / "caso_trenes_presentacion.pptx"
    ppt.save(out_pptx)

    # Copiar también a la raíz del workspace para acceso inmediato
    root_pptx = BASE_DIR.parent / "caso_trenes_presentacion.pptx"
    shutil.copy2(out_pptx, root_pptx)
    print(f"Presentación creada exitosamente en:\n - {out_pptx}\n - {root_pptx}")
    return out_pptx


if __name__ == "__main__":
    build_presentation()
