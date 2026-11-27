"""
servidor_mcp.py — Servidor FastMCP exponiendo las tools y prompts del corpus judicial.

Expone las 3 herramientas requeridas:
- listar_documentos(expediente_id)
- leer_documento(expediente_id, documento_id, pagina)
- buscar(expediente_id, termino)

Adicionalmente expone el prompt MCP con el criterio de extracción y verificación legal.
Todas las salidas de diagnóstico se envían a sys.stderr para no contaminar el transporte stdio.
"""

import sys
import json
from pathlib import Path
from typing import Optional, Dict, Any
from fastmcp import FastMCP
import pypdf

from criterio import CRITERIO_VERIFICACION, CRITERIO_EXTRACCION

mcp = FastMCP("Servidor MCP Expediente Judicial Trenes")

ROOT_DIR = Path(__file__).resolve().parent
BASE_CORPUS = ROOT_DIR / "corpus"
BASE_REFERENCIA = ROOT_DIR / "referencia"


def get_expediente_dir(expediente_id: str) -> Path:
    """Resuelve el directorio del expediente dentro de corpus/."""
    p = BASE_CORPUS / expediente_id
    if not p.exists():
        p_rel = Path("corpus") / expediente_id
        if p_rel.exists():
            return p_rel
        raise FileNotFoundError(f"Expediente '{expediente_id}' no encontrado en {BASE_CORPUS}.")
    return p


def _obtener_titulos_referencia(expediente_id: str) -> Dict[str, Dict[str, Any]]:
    """Obtiene metadatos descriptivos (título, tipo) si están disponibles en el índice del expediente."""
    ref_file = BASE_REFERENCIA / expediente_id / "referencia.json"
    if not ref_file.exists():
        ref_file = Path("referencia") / expediente_id / "referencia.json"
    if ref_file.exists():
        try:
            data = json.loads(ref_file.read_text(encoding="utf-8"))
            return {d["id"]: d for d in data.get("documentos", []) if "id" in d}
        except Exception as e:
            print(f"[MCP WARN] No se pudo leer índice de títulos para {expediente_id}: {e}", file=sys.stderr)
    return {}


@mcp.prompt()
def prompt_criterio_legal() -> str:
    """Devuelve el criterio oficial de extracción de hechos y los 3 estados de verificación probatoria."""
    return f"{CRITERIO_EXTRACCION}\n\n{CRITERIO_VERIFICACION}"


@mcp.tool()
def listar_documentos(expediente_id: str = "C1") -> str:
    """Devuelve el índice completo de documentos del expediente (id, titulo, tipo, path, paginas)."""
    try:
        exp_dir = get_expediente_dir(expediente_id)
    except FileNotFoundError as e:
        return json.dumps({"is_error": True, "error": str(e)}, ensure_ascii=False)

    meta = _obtener_titulos_referencia(expediente_id)
    docs = []

    dem = exp_dir / f"demanda_{expediente_id}.pdf"
    if dem.exists():
        titulo_dem = meta.get("DEM", {}).get("titulo", "Demanda")
        docs.append({
            "id": "DEM",
            "titulo": titulo_dem,
            "tipo": "demanda",
            "path": str(dem.relative_to(ROOT_DIR) if dem.is_relative_to(ROOT_DIR) else dem),
            "paginas": len(pypdf.PdfReader(dem).pages)
        })

    con = exp_dir / f"contestacion_{expediente_id}.pdf"
    if con.exists():
        titulo_con = meta.get("CON", {}).get("titulo", "Contestación")
        docs.append({
            "id": "CON",
            "titulo": titulo_con,
            "tipo": "contestacion",
            "path": str(con.relative_to(ROOT_DIR) if con.is_relative_to(ROOT_DIR) else con),
            "paginas": len(pypdf.PdfReader(con).pages)
        })

    prueba_dir = exp_dir / "prueba"
    if prueba_dir.exists():
        for f in sorted(prueba_dir.glob("*.pdf")):
            doc_id = f.stem
            titulo_doc = meta.get(doc_id, {}).get("titulo", doc_id)
            tipo_doc = meta.get(doc_id, {}).get("tipo", "prueba")
            docs.append({
                "id": doc_id,
                "titulo": titulo_doc,
                "tipo": tipo_doc,
                "path": str(f.relative_to(ROOT_DIR) if f.is_relative_to(ROOT_DIR) else f),
                "paginas": len(pypdf.PdfReader(f).pages)
            })

    return json.dumps(docs, ensure_ascii=False)


@mcp.tool()
def leer_documento(expediente_id: str, documento_id: str, pagina: Optional[int] = None) -> str:
    """Lee el texto completo o una página específica (1-indexed) del PDF indicado."""
    try:
        exp_dir = get_expediente_dir(expediente_id)
    except FileNotFoundError as e:
        return json.dumps({"is_error": True, "error": str(e)}, ensure_ascii=False)

    target_pdf = (
        exp_dir / f"demanda_{expediente_id}.pdf"
        if documento_id == "DEM"
        else (
            exp_dir / f"contestacion_{expediente_id}.pdf"
            if documento_id == "CON"
            else exp_dir / "prueba" / f"{documento_id}.pdf"
        )
    )

    if not target_pdf.exists():
        return json.dumps(
            {"is_error": True, "error": f"Documento {documento_id} no existe en el expediente {expediente_id}."},
            ensure_ascii=False
        )

    try:
        reader = pypdf.PdfReader(target_pdf)
    except Exception as e:
        return json.dumps(
            {"is_error": True, "error": f"PDF ilegible o corrupto ({documento_id}): {e}"},
            ensure_ascii=False
        )

    total_paginas = len(reader.pages)
    if pagina is not None:
        if 1 <= pagina <= total_paginas:
            texto_pag = reader.pages[pagina - 1].extract_text() or ""
            return json.dumps(
                {
                    "documento_id": documento_id,
                    "pagina": pagina,
                    "total_paginas": total_paginas,
                    "texto": texto_pag
                },
                ensure_ascii=False
            )
        return json.dumps(
            {"is_error": True, "error": f"Página {pagina} fuera de rango (1..{total_paginas})."},
            ensure_ascii=False
        )

    texto_full = []
    for idx, page in enumerate(reader.pages, 1):
        texto_full.append(f"--- PÁGINA {idx} ---\n" + (page.extract_text() or ""))
    return json.dumps(
        {
            "documento_id": documento_id,
            "total_paginas": total_paginas,
            "contenido": "\n\n".join(texto_full)
        },
        ensure_ascii=False
    )


@mcp.tool()
def buscar(expediente_id: str, termino: str) -> str:
    """Búsqueda léxica directa para identificadores exactos (monto, fecha, factura, remito, orden de compra)."""
    try:
        exp_dir = get_expediente_dir(expediente_id)
    except FileNotFoundError as e:
        return json.dumps({"is_error": True, "error": str(e)}, ensure_ascii=False)

    termino_clean = (termino or "").strip()
    if not termino_clean:
        return json.dumps([], ensure_ascii=False)

    coincidencias = []
    pdfs = sorted(list(exp_dir.glob("*.pdf")) + list((exp_dir / "prueba").glob("*.pdf")))

    for pdf_path in pdfs:
        doc_id = (
            "DEM"
            if "demanda" in pdf_path.name.lower()
            else ("CON" if "contestacion" in pdf_path.name.lower() else pdf_path.stem)
        )
        try:
            reader = pypdf.PdfReader(pdf_path)
            for idx, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                pos = text.lower().find(termino_clean.lower())
                if pos != -1:
                    inicio = max(0, pos - 120)
                    fin = min(len(text), pos + len(termino_clean) + 230)
                    frag = text[inicio:fin].strip()
                    coincidencias.append({
                        "documento_id": doc_id,
                        "pagina": idx,
                        "fragmento": frag
                    })
        except Exception as e:
            print(f"[MCP WARN] Error buscando en {pdf_path.name}: {e}", file=sys.stderr)

    return json.dumps(coincidencias, ensure_ascii=False)


# Definiciones de esquemas de tools para inyección en llamadas a Anthropic API
TOOLS_EXTRACTOR = [
    {
        "name": "leer_documento",
        "description": "Lee el texto completo o una página específica del PDF indicado (ej. documento_id='DEM').",
        "input_schema": {
            "type": "object",
            "properties": {
                "expediente_id": {"type": "string", "description": "ID del expediente, ej: C1"},
                "documento_id": {"type": "string", "description": "ID del documento, únicamente 'DEM' para el extractor"},
                "pagina": {"type": ["integer", "null"], "description": "Número de página opcional (1-indexed)"}
            },
            "required": ["expediente_id", "documento_id"]
        }
    }
]

TOOLS_VERIFICADOR = [
    {
        "name": "listar_documentos",
        "description": "Devuelve el índice completo de documentos del expediente (DEM, CON y documentos de prueba DOC-X).",
        "input_schema": {
            "type": "object",
            "properties": {
                "expediente_id": {"type": "string", "description": "ID del expediente, ej: C1"}
            },
            "required": ["expediente_id"]
        }
    },
    {
        "name": "leer_documento",
        "description": "Lee el texto completo o una página específica del PDF indicado (DOC-1, DOC-2, CON, etc.).",
        "input_schema": {
            "type": "object",
            "properties": {
                "expediente_id": {"type": "string", "description": "ID del expediente, ej: C1"},
                "documento_id": {"type": "string", "description": "ID del documento a leer, ej: DOC-1, DOC-2, CON"},
                "pagina": {"type": ["integer", "null"], "description": "Número de página opcional (1-indexed)"}
            },
            "required": ["expediente_id", "documento_id"]
        }
    },
    {
        "name": "buscar",
        "description": "Búsqueda léxica directa para identificadores exactos (monto, fecha, número de factura, remito, orden de compra).",
        "input_schema": {
            "type": "object",
            "properties": {
                "expediente_id": {"type": "string", "description": "ID del expediente, ej: C1"},
                "termino": {"type": "string", "description": "Término exacto a buscar en el corpus"}
            },
            "required": ["expediente_id", "termino"]
        }
    }
]


def ejecutar_tool_local(nombre: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
    """Despacha una llamada de tool hacia las funciones del servidor MCP con manejo defensivo."""
    try:
        if nombre == "listar_documentos":
            salida = listar_documentos(expediente_id=inputs.get("expediente_id", "C1"))
        elif nombre == "leer_documento":
            salida = leer_documento(
                expediente_id=inputs.get("expediente_id", "C1"),
                documento_id=inputs.get("documento_id", ""),
                pagina=inputs.get("pagina")
            )
        elif nombre == "buscar":
            salida = buscar(
                expediente_id=inputs.get("expediente_id", "C1"),
                termino=inputs.get("termino", "")
            )
        else:
            return {"content": json.dumps({"is_error": True, "error": f"Tool desconocida: {nombre}"}), "is_error": True}

        parsed = json.loads(salida)
        es_error = isinstance(parsed, dict) and bool(parsed.get("is_error"))
        return {"content": salida, "is_error": es_error}
    except Exception as e:
        err_json = json.dumps({"is_error": True, "error": str(e)}, ensure_ascii=False)
        return {"content": err_json, "is_error": True}


if __name__ == "__main__":
    mcp.run()

