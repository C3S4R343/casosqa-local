"""Genera o verifica la huella SHA-256 de los archivos del agente.

Uso:
    python scripts/integridad.py --generar     # crea integridad.json
    python scripts/integridad.py               # verifica contra integridad.json
"""

import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVOS = ["agente.py", "policy.json", "skills/casos-prueba/SKILL.md", "requirements.txt"]
REGISTRO = RAIZ / "integridad.json"


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def main() -> int:
    actuales = {a: sha256(RAIZ / a) for a in ARCHIVOS}

    if "--generar" in sys.argv:
        REGISTRO.write_text(json.dumps(actuales, indent=2) + "\n", encoding="utf-8")
        print(f"Huellas guardadas en {REGISTRO.name}")
        for archivo, huella in actuales.items():
            print(f"  {huella}  {archivo}")
        return 0

    esperadas = json.loads(REGISTRO.read_text(encoding="utf-8"))
    ok = True
    for archivo, huella in actuales.items():
        coincide = esperadas.get(archivo) == huella
        ok &= coincide
        print(f"[{'OK' if coincide else 'MODIFICADO'}] {archivo}  {huella[:16]}")
    print("Integridad verificada." if ok else "ALERTA: hay archivos modificados.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
