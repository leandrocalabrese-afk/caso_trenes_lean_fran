"""
evals.py — Harness de Evaluación Offline (sin llamadas a la API).

Compara salida/items_<EXP>.json y salida/veredictos_<EXP>.json contra
referencia/<EXP>/referencia.json y calcula las 3 métricas oficiales:
1. Acierto de Extracción
2. Acierto de Ítem (Estado del veredicto)
3. Acierto de Fuente (Documento y Página citada)
"""

import sys
import json
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent


def evaluar_expediente(expediente_id: str = "C1", usar_base64: bool = False) -> dict:
    sufijo = "_base64" if usar_base64 else ""
    etiqueta_modo = " [MODO PDF BASE64]" if usar_base64 else ""
    print(f"=== EVALUANDO RESULTADOS PARA EXPEDIENTE {expediente_id}{etiqueta_modo} ===")

    ref_file = ROOT_DIR / f"referencia/{expediente_id}/referencia.json"
    items_file = ROOT_DIR / f"salida/items_{expediente_id}{sufijo}.json"
    veredictos_file = ROOT_DIR / f"salida/veredictos_{expediente_id}{sufijo}.json"

    if not ref_file.exists():
        print(f"Error: No existe el archivo de referencia {ref_file}")
        return {}
    if not items_file.exists() or not veredictos_file.exists():
        cmd_sugerido = f"python orquestador.py {expediente_id} --base64" if usar_base64 else f"python orquestador.py {expediente_id}"
        print(f"Error: Faltan archivos de salida ({veredictos_file.name}). Corré primero: {cmd_sugerido}")
        return {}

    ref_data = json.loads(ref_file.read_text(encoding="utf-8"))
    ref_items = {i["id"]: i for i in ref_data.get("items", [])}
    ref_veredictos = {v["item_id"]: v for v in ref_data.get("veredictos", [])}

    prod_items = {i["id"]: i for i in json.loads(items_file.read_text(encoding="utf-8"))}
    prod_veredictos = {v["item_id"]: v for v in json.loads(veredictos_file.read_text(encoding="utf-8"))}

    total_ref = len(ref_items)
    aciertos_extraccion = 0
    aciertos_item = 0
    aciertos_fuente = 0
    evaluables_fuente = 0

    revisar_baja_confianza = []
    discrepancias = []

    for item_id, ref_v in ref_veredictos.items():
        # 1. Extracción
        if item_id in prod_items:
            aciertos_extraccion += 1

        # 2. Ítem / Veredicto
        prod_v = prod_veredictos.get(item_id)
        if prod_v:
            if prod_v.get("confianza") == "baja":
                revisar_baja_confianza.append(item_id)

            estado_prod = prod_v.get("estado")
            estado_ref = ref_v.get("estado")
            if estado_prod == estado_ref:
                aciertos_item += 1
            else:
                discrepancias.append(
                    f"  - {item_id}: esperado='{estado_ref}', obtenido='{estado_prod}'"
                )

            # 3. Fuente / Cita (solo si la referencia esperaba cita)
            ref_docs = ref_v.get("documento_esperado") or [
                e.get("documento_id") for e in ref_v.get("evidencia", []) if e.get("documento_id")
            ]
            ref_paginas = (
                ref_v.get("paginas_aceptadas")
                or ref_v.get("paginas_admitidas")
                or [e.get("pagina") for e in ref_v.get("evidencia", []) if e.get("pagina")]
            )

            if ref_docs and estado_ref != "sin_respaldo":
                evaluables_fuente += 1
                prod_evs = prod_v.get("evidencia", [])
                cita_correcta = False
                for ev in prod_evs:
                    ev_doc = ev.get("documento_id")
                    ev_pag = ev.get("pagina")
                    if ev_doc in ref_docs and ev_pag in ref_paginas:
                        cita_correcta = True
                        break
                if cita_correcta:
                    aciertos_fuente += 1

    pct_ext = (aciertos_extraccion / total_ref) * 100 if total_ref else 0.0
    total_evaluados = len(prod_veredictos) if 0 < len(prod_veredictos) < total_ref else total_ref
    pct_item = (aciertos_item / total_evaluados) * 100 if total_evaluados else 0.0
    pct_fuente = (aciertos_fuente / evaluables_fuente) * 100 if evaluables_fuente else 0.0

    print(f"\n--- RESULTADOS METRICAS ---")
    print(f"Acierto de Extracción : {aciertos_extraccion}/{total_ref} ({pct_ext:.1f}%)")
    print(f"Acierto de Ítem        : {aciertos_item}/{total_evaluados} ({pct_item:.1f}%)")
    print(f"Acierto de Fuente      : {aciertos_fuente}/{evaluables_fuente} ({pct_fuente:.1f}%)")

    if discrepancias:
        print("\n[i] Detalle de diferencias de estado:")
        for d in discrepancias:
            print(d)

    if revisar_baja_confianza:
        print(f"\n[!] Ítems marcados con CONFIANZA BAJA para revisión humana: {revisar_baja_confianza}")

    return {
        "expediente_id": expediente_id,
        "total_ref": total_ref,
        "aciertos_extraccion": aciertos_extraccion,
        "pct_extraccion": round(pct_ext, 1),
        "aciertos_item": aciertos_item,
        "pct_item": round(pct_item, 1),
        "aciertos_fuente": aciertos_fuente,
        "evaluables_fuente": evaluables_fuente,
        "pct_fuente": round(pct_fuente, 1),
        "baja_confianza": revisar_baja_confianza,
    }


def evaluar_todos(usar_base64: bool = False) -> list[dict]:
    """Evalúa todos los expedientes que ya tienen resultados en salida/ y muestra el resumen global."""
    sufijo = "_base64" if usar_base64 else ""
    etiqueta_modo = " [MODO PDF BASE64]" if usar_base64 else ""
    salida_dir = ROOT_DIR / "salida"
    ref_dir = ROOT_DIR / "referencia"
    expedientes = sorted([d.name for d in ref_dir.iterdir() if d.is_dir()]) if ref_dir.exists() else []

    resultados = []
    tot_ref = tot_ext = tot_item = tot_fuente = tot_eval_fuente = 0

    for exp_id in expedientes:
        if not (salida_dir / f"veredictos_{exp_id}{sufijo}.json").exists():
            print(f"[i] Saltando {exp_id} (aún no fue corrido en salida/veredictos_{exp_id}{sufijo}.json)")
            continue
        m = evaluar_expediente(exp_id, usar_base64=usar_base64)
        if m:
            resultados.append(m)
            tot_ref += m["total_ref"]
            tot_ext += m["aciertos_extraccion"]
            tot_item += m["aciertos_item"]
            tot_fuente += m["aciertos_fuente"]
            tot_eval_fuente += m["evaluables_fuente"]
        print("-" * 60)

    if resultados:
        pct_ext_g = (tot_ext / tot_ref * 100) if tot_ref else 0.0
        pct_item_g = (tot_item / tot_ref * 100) if tot_ref else 0.0
        pct_fuente_g = (tot_fuente / tot_eval_fuente * 100) if tot_eval_fuente else 0.0
        print("\n============================================================")
        print(f"=== RESUMEN GLOBAL ({len(resultados)} EXPEDIENTES EVALUADOS){etiqueta_modo} ===")
        print("============================================================")
        for r in resultados:
            print(
                f"  • {r['expediente_id']}: Extracción={r['pct_extraccion']:5.1f}% "
                f"| Ítem={r['pct_item']:5.1f}% ({r['aciertos_item']}/{r['total_ref']}) "
                f"| Fuente={r['pct_fuente']:5.1f}% ({r['aciertos_fuente']}/{r['evaluables_fuente']})"
            )
        print("------------------------------------------------------------")
        print(f"  TOTAL EXTRACCIÓN : {tot_ext}/{tot_ref} ({pct_ext_g:.1f}%)")
        print(f"  TOTAL ÍTEM       : {tot_item}/{tot_ref} ({pct_item_g:.1f}%)")
        print(f"  TOTAL FUENTE     : {tot_fuente}/{tot_eval_fuente} ({pct_fuente_g:.1f}%)")
        print("============================================================")
    return resultados


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Harness de Evaluación Offline — Proyecto Final Trenes")
    parser.add_argument("expediente", nargs="?", default="C1", help="Expediente a evaluar (C1..C6 o 'todos')")
    parser.add_argument("--todos", action="store_true", help="Evaluar todos los expedientes disponibles en salida/")
    parser.add_argument("--base64", action="store_true", help="Evaluar los resultados corridos en modo PDF Base64 (*_base64.json)")
    args = parser.parse_args()

    if args.todos or args.expediente in ("--todos", "todos", "all", "ALL"):
        evaluar_todos(usar_base64=args.base64)
    else:
        evaluar_expediente(args.expediente, usar_base64=args.base64)

