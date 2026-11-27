"""
orquestador.py — Orquestador Multi-Agente (Patrón Fan-out / Fan-in paralelo).

Coordina el flujo completo para un expediente:
1. Ejecuta el Sub-agente Extractor sobre la demanda (DEM) o reutiliza salida/items_<EXP>.json.
2. Ejecuta el Fan-out paralelo de Sub-agentes Verificadores con ThreadPoolExecutor (max_workers=5).
3. Consolida (Fan-in) los veredictos en salida/veredictos_<EXP>.json y genera salida/informe_<EXP>.json
   con el conteo de afirmaciones por estado al pie.
"""

import os
import sys
import json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import time
import argparse
from pathlib import Path
from typing import Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import anthropic
from dotenv import load_dotenv

from contrato import Item, Veredicto
from subagentes import extraer_items, verificar_item, ULTIMO_USO_POR_ITEM

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env", override=True)
SALIDA_DIR = ROOT_DIR / "salida"
SALIDA_DIR.mkdir(exist_ok=True)


def _obtener_cliente() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY no encontrada. Configúrala en el archivo .env.")
    return anthropic.Anthropic(
        api_key=api_key,
        default_headers={"Accept-Encoding": "gzip, deflate"},
    )


def _verificar_con_cronometro(
    client: anthropic.Anthropic,
    expediente_id: str,
    item: Item,
    usar_base64: bool = False,
):
    """Wrapper interno que mide el tiempo real de ejecución de cada worker en su hilo."""
    t_inicio = time.time()
    veredicto_pydantic = verificar_item(client, expediente_id, item, usar_base64=usar_base64)
    duracion = time.time() - t_inicio
    return veredicto_pydantic, duracion


def generar_informe_respaldo(expediente_id: str, items: list[Item], veredictos: list[dict]) -> dict:
    """
    Construye el artefacto final 'Informe de respaldo probatorio':
    Una fila por afirmación con su estado, la cita que lo sostiene o contradice, y una nota.
    Al pie, el conteo de cuántas caen en cada estado.
    """
    veredictos_por_id = {v["item_id"]: v for v in veredictos}
    filas = []
    conteo = {
        "respaldada": 0,
        "sin_respaldo": 0,
        "contradicha": 0,
    }
    baja_confianza = []

    for item in items:
        iid = item["id"]
        v = veredictos_por_id.get(iid)
        if not v:
            continue
        estado = v["estado"]
        if estado in conteo:
            conteo[estado] += 1
        if v.get("confianza") == "baja":
            baja_confianza.append(iid)

        evidencias = v.get("evidencia", [])
        cita_principal = evidencias[0] if evidencias else {"documento_id": "", "pagina": "", "fragmento": ""}

        filas.append({
            "item_id": iid,
            "afirmacion": item["texto"],
            "origen_demanda_pagina": item.get("origen", {}).get("pagina"),
            "estado": estado,
            "documento_id": cita_principal.get("documento_id", ""),
            "pagina": cita_principal.get("pagina", ""),
            "fragmento": cita_principal.get("fragmento", ""),
            "confianza": v.get("confianza", "alta"),
            "nota": v.get("nota", ""),
        })

    return {
        "expediente_id": expediente_id,
        "total_afirmaciones_evaluadas": len(filas),
        "filas": filas,
        "resumen_estados": conteo,
        "requieren_revision_humana": baja_confianza,
    }


def ejecutar_orquestador(
    expediente_id: str = "C1",
    forzar_extraccion: bool = False,
    limite: Optional[int] = None,
    max_iteraciones: int = 5,
    usar_base64: bool = False,
):
    client = _obtener_cliente()
    sufijo = "_base64" if usar_base64 else ""
    etiqueta_modo = " [MODO PDF BASE64]" if usar_base64 else ""
    print(f"=== INICIANDO ORQUESTADOR PARA EXPEDIENTE {expediente_id}{etiqueta_modo} ===")

    items_file = SALIDA_DIR / f"items_{expediente_id}{sufijo}.json"
    veredictos_file = SALIDA_DIR / f"veredictos_{expediente_id}{sufijo}.json"
    informe_file = SALIDA_DIR / f"informe_{expediente_id}{sufijo}.json"

    # 1. Reuso de ítems si ya fueron extraídos (Optimización de Presupuesto)
    if items_file.exists() and not forzar_extraccion:
        print(f"[Orquestador] Cargando ítems guardados desde {items_file}...")
        todos_los_items: list[Item] = json.loads(items_file.read_text(encoding="utf-8"))
    else:
        print(f"[Orquestador] Ejecutando Extractor sobre DEM{etiqueta_modo}...")
        todos_los_items = extraer_items(client, expediente_id, max_iteraciones=max_iteraciones, usar_base64=usar_base64)
        items_file.write_text(json.dumps(todos_los_items, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[Orquestador] Guardados {len(todos_los_items)} ítems en {items_file}.")

    items = todos_los_items
    if limite is not None and limite > 0:
        print(f"[Orquestador] Aplicando límite de depuración: verificando primeras {limite} afirmaciones.")
        items = todos_los_items[:limite]

    if not items:
        print("[Orquestador] No hay ítems para verificar.")
        return []

    # 2. Fan-out en paralelo con ThreadPoolExecutor (máx. 5 simultáneos para cuidar rate-limits)
    print(f"[Orquestador] Lanzando Verificadores en paralelo (hasta 5 simultáneos) para {len(items)} afirmaciones...")
    t0 = time.time()

    veredictos_dict = {}
    tiempos_secuenciales = 0.0

    # Calentamiento de caché con el primer ítem para maximizar cache_read en el resto del lote paralelo
    primer_item = items[0]
    items_restantes = items[1:]
    try:
        v_pydantic, t_elapsed = _verificar_con_cronometro(client, expediente_id, primer_item, usar_base64=usar_base64)
        v_dict = v_pydantic.model_dump()
        veredictos_dict[primer_item["id"]] = v_dict
        tiempos_secuenciales += t_elapsed
        print(f"  [✓] {primer_item['id']}: {v_dict['estado']} (confianza: {v_dict['confianza']}, tomó {t_elapsed:.1f}s) [Cache Warmup]")
    except Exception as e:
        print(f"  [✗] Error verificando {primer_item['id']}: {e}")

    if items_restantes:
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_item = {
                executor.submit(_verificar_con_cronometro, client, expediente_id, item, usar_base64): item
                for item in items_restantes
            }

            for future in as_completed(future_to_item):
                item = future_to_item[future]
                try:
                    veredicto_pydantic, t_elapsed = future.result()
                    veredicto_dict = veredicto_pydantic.model_dump()
                    veredictos_dict[item["id"]] = veredicto_dict
                    tiempos_secuenciales += t_elapsed
                    print(f"  [✓] {item['id']}: {veredicto_dict['estado']} (confianza: {veredicto_dict['confianza']}, tomó {t_elapsed:.1f}s)")
                except Exception as e:
                    print(f"  [✗] Error verificando {item['id']}: {e}")

    tiempo_real = time.time() - t0

    # 3. Fan-in y Guardado (si se usó --limite y ya existían veredictos previos, se preservan los restantes)
    existentes_dict = {}
    if limite is not None and veredictos_file.exists():
        try:
            for v_old in json.loads(veredictos_file.read_text(encoding="utf-8")):
                existentes_dict[v_old["item_id"]] = v_old
        except Exception:
            pass
    existentes_dict.update(veredictos_dict)

    lista_veredictos = [existentes_dict[i["id"]] for i in todos_los_items if i["id"] in existentes_dict]
    veredictos_file.write_text(json.dumps(lista_veredictos, indent=2, ensure_ascii=False), encoding="utf-8")

    # 4. Generación del Informe de Respaldo Probatorio (con conteo por estado al pie)
    informe = generar_informe_respaldo(expediente_id, todos_los_items, lista_veredictos)
    informe_file.write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding="utf-8")

    resumen = informe["resumen_estados"]
    # Cálculo de métricas de Prompt Caching y Costo real por afirmación
    tot_in = tot_out = tot_cw = tot_cr = 0
    for i in items:
        u = ULTIMO_USO_POR_ITEM.get(f"{expediente_id}{sufijo}__{i['id']}", {})
        tot_in += u.get("input_tokens", 0)
        tot_out += u.get("output_tokens", 0)
        tot_cw += u.get("cache_write", 0)
        tot_cr += u.get("cache_read", 0)

    # Tarifas Haiku (USD por millón de tokens: input=$0.80, cache_write=$1.00, cache_read=$0.08, output=$4.00)
    costo_total_usd = (
        (tot_in * 0.80) + (tot_cw * 1.00) + (tot_cr * 0.08) + (tot_out * 4.00)
    ) / 1_000_000
    costo_por_afirmacion = costo_total_usd / max(1, len(items))

    print("\n=== RESUMEN DE EJECUCIÓN ===")
    print(f"Tiempo Total Real (Paralelo): {tiempo_real:.1f} segundos")
    print(f"Suma de Tiempos (Secuencial): {tiempos_secuenciales:.1f} segundos")
    print(f"Aceleración                 : {tiempos_secuenciales / max(0.1, tiempo_real):.2f}x")
    print(
        f"Prompt Caching (Tokens)     : "
        f"cache_write={tot_cw:,} | cache_read={tot_cr:,} | input_no_cache={tot_in:,} | output={tot_out:,}"
    )
    print(
        f"Costo Real Medido           : "
        f"${costo_total_usd:.4f} USD total (${costo_por_afirmacion:.5f} USD / afirmación)"
    )
    print(
        f"Conteo por Estado           : "
        f"respaldada={resumen['respaldada']} | "
        f"contradicha={resumen['contradicha']} | "
        f"sin_respaldo={resumen['sin_respaldo']}"
    )
    print(f"Veredictos guardados en     : {veredictos_file}")
    print(f"Informe final guardado en   : {informe_file}")
    return lista_veredictos


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Orquestador Multi-Agente Trenes")
    parser.add_argument("expediente", nargs="?", default="C1", help="ID del expediente (ej: C1, C2, ..., C6)")
    parser.add_argument("--forzar", action="store_true", help="Forzar re-extracción de ítems de la demanda")
    parser.add_argument("--limite", type=int, default=None, help="Limitar cantidad de afirmaciones a verificar")
    parser.add_argument("--base64", action="store_true", help="Enviar PDFs codificados en Base64 en vez de texto pypdf")
    args = parser.parse_args()

    ejecutar_orquestador(
        args.expediente,
        forzar_extraccion=args.forzar,
        limite=args.limite,
        usar_base64=args.base64,
    )
