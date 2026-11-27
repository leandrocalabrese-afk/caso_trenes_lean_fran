"""
correr.py — CLI Ejecutor Principal de Corridas (Individual, Corpus Completo o Batch API).

Permite ejecutar:
1. Un expediente específico o todos los expedientes del corpus en modo paralelo interactivo.
2. Envío y recuperación de corridas completas mediante la Message Batches API de Anthropic
   (50% de descuento en costos, emparejando resultados estrictamente por custom_id).
3. Generación del Informe de Respaldo Probatorio consolidado y evaluación automática contra referencia.
"""

import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import json
import argparse
from pathlib import Path
from typing import List, Dict, Any
import anthropic
from dotenv import load_dotenv

from contrato import Item, VeredictoPydantic
from criterio import TOOL_VEREDICTO
from subagentes import (
    MODELO,
    SYSTEM_VERIFICADOR,
    extraer_items,
    construir_contexto_prueba_cacheable,
)
from orquestador import ejecutar_orquestador, generar_informe_respaldo, SALIDA_DIR
from evals import evaluar_expediente
from contar import contar_tokens_expediente

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env", override=True)


def listar_expedientes_disponibles() -> List[str]:
    corpus_dir = ROOT_DIR / "corpus"
    if not corpus_dir.exists():
        return []
    return sorted([d.name for d in corpus_dir.iterdir() if d.is_dir()])


def enviar_corrida_batch(expediente_id: str) -> str:
    """
    Envía las verificaciones de un expediente completo a la Message Batches API.
    Cada request lleva custom_id = '<EXP>__<ITEM_ID>' para emparejar resultados por custom_id,
    nunca por posición (Módulo 6 §7.2).
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(
        api_key=api_key,
        default_headers={"Accept-Encoding": "gzip, deflate"},
    )

    items_file = SALIDA_DIR / f"items_{expediente_id}.json"
    if items_file.exists():
        items: List[Item] = json.loads(items_file.read_text(encoding="utf-8"))
    else:
        items = extraer_items(client, expediente_id)
        items_file.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    contexto_legajo = construir_contexto_prueba_cacheable(expediente_id)
    tool_strict = {
        "name": TOOL_VEREDICTO["name"],
        "description": TOOL_VEREDICTO["description"],
        "input_schema": TOOL_VEREDICTO["input_schema"],
    }

    requests_batch = []
    for item in items:
        custom_id = f"{expediente_id}__{item['id']}"
        user_prompt = (
            f"<afirmacion>\nID: {item['id']}\nTexto: \"{item['texto']}\"\n</afirmacion>\n\n"
            f"Verifica esta afirmación en el expediente '{expediente_id}' y emite el veredicto."
        )
        requests_batch.append({
            "custom_id": custom_id,
            "params": {
                "model": MODELO,
                "max_tokens": 4096,
                "system": [
                    {"type": "text", "text": SYSTEM_VERIFICADOR},
                    {
                        "type": "text",
                        "text": contexto_legajo,
                        "cache_control": {"type": "ephemeral"},
                    },
                ],
                "tools": [tool_strict],
                "tool_choice": {"type": "tool", "name": TOOL_VEREDICTO["name"]},
                "messages": [{"role": "user", "content": user_prompt}],
            },
        })

    batch = client.messages.batches.create(requests=requests_batch)
    batch_meta_file = SALIDA_DIR / f"batch_{expediente_id}.json"
    batch_meta_file.write_text(
        json.dumps({"batch_id": batch.id, "expediente_id": expediente_id, "status": batch.processing_status}, indent=2),
        encoding="utf-8"
    )
    print(f"[Batch API] Lote enviado exitosamente para {expediente_id}: batch_id={batch.id}")
    return batch.id


def recolectar_resultados_batch(expediente_id: str, batch_id: str, esperar: bool = True) -> List[Dict[str, Any]]:
    """
    Recupera los resultados de un Batch terminado y los empareja estrictamente por custom_id.
    Si el batch sigue 'in_progress' y esperar=True, aguarda consultando cada 5 segundos.
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(
        api_key=api_key,
        default_headers={"Accept-Encoding": "gzip, deflate"},
    )

    while True:
        estado_batch = client.messages.batches.retrieve(batch_id)
        counts = estado_batch.request_counts
        print(
            f"[Batch API] Estado de {batch_id}: {estado_batch.processing_status} "
            f"(procesando={counts.processing}, completados={counts.succeeded}, errores={counts.errored})"
        )
        if estado_batch.processing_status == "ended":
            break
        if not esperar:
            print("[Batch API] El lote sigue en cola en Anthropic. Volvé a consultar en unos minutos.")
            return []
        print("  ⏳ Esperando 10 segundos a que Anthropic finalice el lote asíncrono (Ctrl+C para salir y consultar luego)...")
        time.sleep(10)

    items_file = SALIDA_DIR / f"items_{expediente_id}.json"
    items: List[Item] = json.loads(items_file.read_text(encoding="utf-8"))

    por_custom_id: Dict[str, Dict[str, Any]] = {}
    for entry in client.messages.batches.results(batch_id):
        cid = entry.custom_id  # Ej: "C1__AF-01"
        if entry.result.type == "succeeded":
            for block in entry.result.message.content:
                if block.type == "tool_use" and block.name == TOOL_VEREDICTO["name"]:
                    veredicto = VeredictoPydantic.model_validate(block.input)
                    por_custom_id[cid] = veredicto.model_dump()

    veredictos_ordenados = []
    for item in items:
        cid = f"{expediente_id}__{item['id']}"
        if cid in por_custom_id:
            v = por_custom_id[cid]
            v["item_id"] = item["id"]
            veredictos_ordenados.append(v)

    veredictos_file = SALIDA_DIR / f"veredictos_{expediente_id}.json"
    veredictos_file.write_text(json.dumps(veredictos_ordenados, indent=2, ensure_ascii=False), encoding="utf-8")

    informe = generar_informe_respaldo(expediente_id, items, veredictos_ordenados)
    informe_file = SALIDA_DIR / f"informe_{expediente_id}.json"
    informe_file.write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding="utf-8")
    return veredictos_ordenados


def main():
    parser = argparse.ArgumentParser(description="CLI Ejecutor Principal — Proyecto Final Trenes")
    parser.add_argument("expediente", nargs="?", default="C1", help="Expediente a correr (ej. C1, C2, ..., C6)")
    parser.add_argument("--todos", action="store_true", help="Correr todos los expedientes del corpus")
    parser.add_argument("--forzar", action="store_true", help="Forzar re-extracción de afirmaciones de DEM")
    parser.add_argument("--limite", type=int, default=None, help="Límite opcional de afirmaciones por expediente")
    parser.add_argument("--contar", action="store_true", help="Medir tokens previos con count_tokens antes de correr")
    parser.add_argument("--base64", action="store_true", help="Correr y evaluar enviando los PDFs en Base64 en vez de texto pypdf")
    parser.add_argument("--batch", action="store_true", help="Enviar corrida asíncrona mediante Message Batches API")
    parser.add_argument("--recolectar-batch", type=str, default=None, help="ID del batch terminado para recolectar y emparejar por custom_id")
    args = parser.parse_args()

    if args.recolectar_batch:
        print(f"[Batch API] Recolectando resultados del batch {args.recolectar_batch} para {args.expediente}...")
        recolectar_resultados_batch(args.expediente, args.recolectar_batch)
        evaluar_expediente(args.expediente)
        return

    expedientes = listar_expedientes_disponibles() if args.todos else [args.expediente]
    t_global = time.time()
    resumen_global = []

    for exp_id in expedientes:
        if args.contar:
            contar_tokens_expediente(exp_id)
            print()

        if args.batch:
            enviar_corrida_batch(exp_id)
            continue

        ejecutar_orquestador(
            expediente_id=exp_id,
            forzar_extraccion=args.forzar,
            limite=args.limite,
            usar_base64=args.base64,
        )
        print()
        metricas = evaluar_expediente(exp_id, usar_base64=args.base64)
        if metricas:
            resumen_global.append(metricas)
        print("-" * 65)

    if len(resumen_global) > 1:
        print("\n=== RESUMEN CONSOLIDADO DEL CORPUS COMPLETO ===")
        for m in resumen_global:
            print(
                f"  Expediente {m['expediente_id']}: "
                f"Extracción={m['pct_extraccion']:.1f}% | "
                f"Ítem={m['pct_item']:.1f}% | "
                f"Fuente={m['pct_fuente']:.1f}%"
            )
        prom_ext = sum(m["pct_extraccion"] for m in resumen_global) / len(resumen_global)
        prom_item = sum(m["pct_item"] for m in resumen_global) / len(resumen_global)
        prom_fuente = sum(m["pct_fuente"] for m in resumen_global) / len(resumen_global)
        print(f"\n  PROMEDIO GLOBAL ({len(resumen_global)} expedientes):")
        print(f"    Acierto de Extracción : {prom_ext:.1f}%")
        print(f"    Acierto de Ítem       : {prom_item:.1f}%")
        print(f"    Acierto de Fuente     : {prom_fuente:.1f}%")
        print(f"    Tiempo Total          : {time.time() - t_global:.1f}s")


if __name__ == "__main__":
    main()
