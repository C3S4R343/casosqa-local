"""Crea el paquete de entrega (zip) con su checksum SHA-256, o lo verifica.

Excluye modelos, entornos virtuales, .env, logs y salidas.

Uso:
    python scripts/empaquetar.py
    python scripts/empaquetar.py --verificar dist/casosqa-local-v1.0.zip
"""

import hashlib
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VERSION = "1.0"
EXCLUIR = {".venv", "modelos", "logs", "salida", "dist", "__pycache__", ".git", ".env"}


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def empaquetar() -> None:
    dist = RAIZ / "dist"
    dist.mkdir(exist_ok=True)
    paquete = dist / f"casosqa-local-v{VERSION}.zip"
    with zipfile.ZipFile(paquete, "w", zipfile.ZIP_DEFLATED) as z:
        for ruta in sorted(RAIZ.rglob("*")):
            relativa = ruta.relative_to(RAIZ)
            if ruta.is_file() and not set(relativa.parts) & EXCLUIR:
                z.write(ruta, Path("casosqa-local") / relativa)
    huella = sha256(paquete)
    paquete.with_suffix(".zip.sha256").write_text(f"{huella}  {paquete.name}\n", encoding="utf-8")
    print(f"Paquete: {paquete.relative_to(RAIZ)}")
    print(f"SHA-256: {huella}")


def verificar(ruta: str) -> int:
    paquete = Path(ruta).resolve()
    esperado = paquete.with_suffix(".zip.sha256").read_text(encoding="utf-8").split()[0]
    actual = sha256(paquete)
    print(f"Esperado: {esperado}")
    print(f"Actual:   {actual}")
    print("Paquete verificado." if actual == esperado else "ALERTA: el paquete fue modificado.")
    return 0 if actual == esperado else 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--verificar":
        sys.exit(verificar(sys.argv[2]))
    empaquetar()
