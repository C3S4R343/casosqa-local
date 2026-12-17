"""Descarga el modelo en FP16 (formato OpenVINO) y lo comprime a INT4 con NNCF.

Es el unico paso que requiere internet. Despues el agente trabaja sin red.

Uso:
    python scripts/preparar_modelo.py
"""

import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REPO_FP16 = "OpenVINO/Qwen2.5-1.5B-Instruct-fp16-ov"
DIR_FP16 = RAIZ / "modelos" / "qwen2.5-1.5b-instruct-fp16"
DIR_INT4 = RAIZ / "modelos" / "qwen2.5-1.5b-instruct-int4"


def tamano_mb(ruta: Path) -> float:
    return round(ruta.stat().st_size / 1024**2, 1)


def main() -> None:
    from huggingface_hub import snapshot_download
    import nncf
    import openvino as ov

    print(f"[1/3] Descargando {REPO_FP16} ...")
    snapshot_download(REPO_FP16, local_dir=DIR_FP16)

    print("[2/3] Comprimiendo pesos a INT4 con NNCF (INT4_ASYM, group_size=128) ...")
    modelo = ov.Core().read_model(DIR_FP16 / "openvino_model.xml")
    comprimido = nncf.compress_weights(
        modelo,
        mode=nncf.CompressWeightsMode.INT4_ASYM,
        group_size=128,
        ratio=1.0,
    )
    DIR_INT4.mkdir(parents=True, exist_ok=True)
    ov.save_model(comprimido, DIR_INT4 / "openvino_model.xml")

    # Tokenizador, configuracion y plantilla de chat se copian sin cambios
    for archivo in DIR_FP16.iterdir():
        if archivo.is_file() and not archivo.name.startswith("openvino_model."):
            shutil.copy2(archivo, DIR_INT4 / archivo.name)

    antes = tamano_mb(DIR_FP16 / "openvino_model.bin")
    despues = tamano_mb(DIR_INT4 / "openvino_model.bin")
    print("[3/3] Tamano de los pesos (openvino_model.bin):")
    print(f"      FP16: {antes} MB")
    print(f"      INT4: {despues} MB")
    print(f"      Reduccion: {round((1 - despues / antes) * 100, 1)} %")


if __name__ == "__main__":
    main()
