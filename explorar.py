"""
explorar.py — Explorador Interactivo y Capa Conversacional sobre los Veredictos (Sección 7 del Proyecto).

Permite:
1. Ver una tabla resumen clara de todos los veredictos de un expediente (estado, cita, confianza, comparación con referencia).
2. Filtrar por estado (contradicha, sin_respaldo, respaldada) o por confianza (baja).
3. Ver el detalle lado a lado (Agente vs. Referencia) de un ítem puntual (ej: python explorar.py C1 AF-04).
4. Hacer preguntas en lenguaje natural sobre los veredictos calculados (--preguntar "...").
"""

import os
import sys
import json
import argparse
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent
MODELO = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")


def explorar_expediente(expediente_id: str = "C1", item_filtro: str = None, estado_filtro: str = None):
    informe_file = ROOT_DIR / f"salida/informe_{expediente_id}.json"
    ref_file = ROOT_DIR / f"referencia/{expediente_id}/referencia.json"

    if not informe_file.exists():
        print(f"No existe {informe_file}. Corré primero: python correr.py {expediente_id}")
        return

    informe = json.loads(informe_file.read_text(encoding="utf-8"))
    ref_data = json.loads(ref_file.read_text(encoding="utf-8")) if ref_file.exists() else {}
    ref_veredictos = {v["item_id"]: v for v in ref_data.get("veredictos", [])}
    ref_items = {i["id"]: i for i in ref_data.get("items", [])}

    caratula = ref_data.get("caratula", expediente_id)
    print(f"\n=====================================================================================")
    print(f" EXPEDIENTE {expediente_id}: {caratula}")
    print(f"=====================================================================================")

    filas = informe.get("filas", [])
    if item_filtro:
        filas = [f for f in filas if f["item_id"].upper() == item_filtro.upper()]
    if estado_filtro:
        filas = [f for f in filas if f["estado"].lower() == estado_filtro.lower()]

    if item_filtro and len(filas) == 1:
        f = filas[0]
        iid = f["item_id"]
        rv = ref_veredictos.get(iid, {})
        ri = ref_items.get(iid, {})
        print(f"\n🔍 DETALLE COMPLETO DEL ÍTEM {iid} ({ri.get('titulo', '')})")
        print("-" * 85)
        print(f"📌 Afirmación (DEM pág. {f.get('origen_demanda_pagina')}):")
        print(f"   \"{f['afirmacion']}\"")
        print("-" * 85)
        print(f"🤖 VEREDICTO DEL AGENTE:")
        print(f"   • Estado    : {f['estado'].upper()} (Confianza: {f['confianza']})")
        print(f"   • Cita      : {f['documento_id']} (pág. {f['pagina']}) -> \"{f['fragmento']}\"")
        print(f"   • Nota      : {f['nota']}")
        print("-" * 85)
        if rv:
            ev_ref = rv.get("evidencia", [{}])[0] if rv.get("evidencia") else {}
            print(f"🎯 REFERENCIA OFICIAL (GROUND TRUTH):")
            print(f"   • Estado    : {rv.get('estado', '').upper()}")
            print(f"   • Cita esp. : {ev_ref.get('documento_id', '-')} (págs. admitidas: {rv.get('paginas_admitidas', [])})")
            print(f"   • Nota ref. : {rv.get('nota', '(sin nota)')}")
            print(f"   • Niega CON : {rv.get('niega_la_contestacion', '-')}")
        return

    print(f"{'ID':<7} | {'ESTADO AGENTE':<14} | {'REF':<14} | {'MATCH':<5} | {'CITA (DOC:PÁG)':<14} | {'CONF':<5} | {'TÍTULO / NOTA RESUMIDA'}")
    print("-" * 110)

    for f in filas:
        iid = f["item_id"]
        rv = ref_veredictos.get(iid, {})
        ri = ref_items.get(iid, {})
        est_ag = f["estado"]
        est_ref = rv.get("estado", "-")
        ok = "  ✓  " if est_ag == est_ref else "  ✗  "
        cita = f"{f['documento_id']}:p.{f['pagina']}" if f["documento_id"] else "-"
        titulo = ri.get("titulo", f["afirmacion"][:40])
        print(f"{iid:<7} | {est_ag:<14} | {est_ref:<14} | {ok:<5} | {cita:<14} | {f['confianza']:<5} | {titulo}")

    res = informe.get("resumen_estados", {})
    print("-" * 110)
    print(
        f"Conteo por estado: respaldada={res.get('respaldada', 0)} | "
        f"contradicha={res.get('contradicha', 0)} | "
        f"sin_respaldo={res.get('sin_respaldo', 0)}"
    )
    if informe.get("requieren_revision_humana"):
        print(f"Ítems con confianza BAJA (revisión humana): {informe['requieren_revision_humana']}")


def preguntar_sobre_veredictos(expediente_id: str, pregunta: str):
    """Capa conversacional (Sección 7): responde preguntas en lenguaje natural sobre el informe ya calculado."""
    import anthropic
    from dotenv import load_dotenv
    load_dotenv(ROOT_DIR / ".env", override=True)
    modelo_actual = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")

    informe_file = ROOT_DIR / f"salida/informe_{expediente_id}.json"
    if not informe_file.exists():
        print(f"No existe {informe_file}. Corré primero: python correr.py {expediente_id}")
        return

    informe_json = informe_file.read_text(encoding="utf-8")
    client = anthropic.Anthropic(
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        default_headers={"Accept-Encoding": "gzip, deflate"},
    )
    resp = client.messages.create(
        model=modelo_actual,
        max_tokens=1024,
        system=(
            "Sos un asistente de auditoría probatoria judicial. Respondé preguntas en español rioplatense "
            "basándote exclusivamente en el Informe de Respaldo Probatorio ya calculado que se adjunta. "
            "Citá siempre los IDs de afirmación (AF-XX), documentos (DOC-X) y páginas."
        ),
        messages=[
            {
                "role": "user",
                "content": f"<informe_expediente>\n{informe_json}\n</informe_expediente>\n\nPregunta: {pregunta}",
            }
        ],
    )
    print(f"\n💬 Respuesta sobre Expediente {expediente_id}:\n")
    print(resp.content[0].text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Explorador de Veredictos e Informe Probatorio")
    parser.add_argument("expediente", nargs="?", default="C1", help="Expediente a explorar (C1..C6)")
    parser.add_argument("item", nargs="?", default=None, help="ID de afirmación opcional (ej. AF-04)")
    parser.add_argument("--estado", type=str, default=None, help="Filtrar por estado (respaldada, contradicha, sin_respaldo)")
    parser.add_argument("--preguntar", type=str, default=None, help="Hacer una pregunta en lenguaje natural sobre los veredictos")
    args = parser.parse_args()

    if args.preguntar:
        preguntar_sobre_veredictos(args.expediente, args.preguntar)
    else:
        explorar_expediente(args.expediente, item_filtro=args.item, estado_filtro=args.estado)
