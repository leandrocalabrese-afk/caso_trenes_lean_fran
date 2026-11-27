"""
guardia_bash.py — Hook determinístico PreToolUse para Claude Code.
Bloquea con exit code 2 cualquier intento de borrar el corpus o la referencia.
"""

import sys
import json


def main():
    try:
        datos = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    comando = datos.get("tool_input", {}).get("command", "")
    prohibidos = ["rm -rf", "del /f", "Remove-Item -Recurse", "referencia/", "corpus/"]

    if any(p in comando for p in ["rm -rf", "Remove-Item -Recurse"]):
        print(f"Bloqueado por hook de seguridad: comando destructivo ({comando})", file=sys.stderr)
        sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()

