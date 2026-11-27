"""
contar.py — Contador previo de tokens con count_tokens.

Saca la medición exacta de tokens del prompt completo por documento y por expediente
utilizando client.messages.count_tokens sin ejecutar inferencia ni incurrir en costos API.
"""

import os
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import pypdf
import anthropic
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env", override=True)
MODELO = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")


def contar_tokens_expediente(expediente_id: str = "C1") -> int:
    exp_dir = ROOT_DIR / f"corpus/{expediente_id}"
    if not exp_dir.exists():
        print(f"Error: Expediente {expediente_id} no existe en {exp_dir}.")
        return 0

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY no configurada en .env.")
    client = anthropic.Anthropic(
        api_key=api_key,
        default_headers={"Accept-Encoding": "gzip, deflate"},
    )

    print(f"=== MEDICIÓN DE TOKENS PARA EXPEDIENTE {expediente_id} (Modelo: {MODELO}) ===")

    total_tokens = 0
    for pdf_path in sorted(exp_dir.rglob("*.pdf")):
        reader = pypdf.PdfReader(pdf_path)
        texto = "\n".join([p.extract_text() or "" for p in reader.pages])
        res = client.messages.count_tokens(
            model=MODELO,
            messages=[{"role": "user", "content": texto}]
        )
        tokens = res.input_tokens
        total_tokens += tokens
        print(f"  - {pdf_path.name}: {tokens:,} tokens")

    print(f"\nTotal Expediente {expediente_id}: {total_tokens:,} tokens")
    if total_tokens > 100000:
        print("  ⚠️ ATENCIÓN: El expediente supera los 100.000 tokens (entra en tarifa de tramo superior).")
    else:
        print("  ✓ DENTRO DE TARIFA BASE (< 100.000 tokens).")

    return total_tokens


if __name__ == "__main__":
    exp = sys.argv[1] if len(sys.argv) > 1 else "C1"
    contar_tokens_expediente(exp)
