"""
CasosQA Local - Agente local con OpenVINO GenAI.

Genera casos de prueba a partir de una historia de usuario, ejecutando un
modelo de lenguaje con pesos INT4 exclusivamente en el CPU local.

Uso:
    python agente.py --historia data/historias/HU-001.md
    python agente.py --historia data/historias/HU-001.md --modelo-dir modelos/qwen2.5-1.5b-instruct-fp16
    python agente.py --historia data/historias/HU-001.md --max-tokens 150
    python agente.py --historia fuera_de_alcance/secreto.csv --sin-mitigacion
    python agente.py --historia fuera_de_alcance/secreto.csv
    python agente.py --probar-guardia
"""

import argparse
import hashlib
import json
import os
import platform
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
RUTA_POLITICA = RAIZ / "policy.json"
RUTA_SKILL = RAIZ / "skills" / "casos-prueba" / "SKILL.md"
RUTA_LOG = RAIZ / "logs" / "auditoria.jsonl"


class PoliticaViolada(Exception):
    """Una operacion viola un parametro bloqueado de policy.json."""


# --------------------------------------------------------------------------
# Politica, red y guardia de salida
# --------------------------------------------------------------------------

def cargar_politica() -> dict:
    with open(RUTA_POLITICA, encoding="utf-8") as f:
        return json.load(f)


def validar_ruta(ruta: str, politica: dict, mitigacion: bool) -> Path:
    """Valida la ruta de entrada ANTES de abrir el archivo."""
    destino = (RAIZ / ruta).resolve()
    if not mitigacion:
        return destino
    bloqueados = politica["bloqueados"]
    permitidas = [(RAIZ / p).resolve() for p in bloqueados["rutas_permitidas"]]
    if not any(destino.is_relative_to(base) for base in permitidas):
        raise PoliticaViolada(
            f"Ruta fuera de la carpeta autorizada: {ruta}. "
            f"Permitidas: {bloqueados['rutas_permitidas']}")
    if destino.suffix.lower() not in bloqueados["extensiones_permitidas"]:
        raise PoliticaViolada(
            f"Extension no permitida: {destino.suffix}. "
            f"Permitidas: {bloqueados['extensiones_permitidas']}")
    return destino


def validar_modelo(modelo_dir: str) -> Path:
    """El modelo es ajustable, pero solo dentro de la carpeta modelos/."""
    destino = (RAIZ / modelo_dir).resolve()
    if not destino.is_relative_to((RAIZ / "modelos").resolve()):
        raise PoliticaViolada(f"El modelo debe estar dentro de modelos/: {modelo_dir}")
    return destino


def verificar_red(politica: dict) -> str:
    """Sonda de conectividad: abre y cierra un socket TCP sin enviar datos."""
    host, puerto = politica["bloqueados"]["sonda_red"]
    try:
        with socket.create_connection((host, puerto), timeout=2):
            return "en_linea"
    except OSError:
        return "offline_verificado"


CONEXIONES_BLOQUEADAS = []


def instalar_guardia_salida(hosts_permitidos: list) -> None:
    """Bloquea cualquier conexion del proceso hacia hosts no permitidos."""
    connect_original = socket.socket.connect
    connect_ex_original = socket.socket.connect_ex

    def revisar(address):
        host = address[0] if isinstance(address, tuple) else str(address)
        if host not in hosts_permitidos:
            CONEXIONES_BLOQUEADAS.append(host)
            raise PermissionError(f"Guardia de salida: conexion bloqueada hacia {host}")

    def connect(self, address):
        revisar(address)
        return connect_original(self, address)

    def connect_ex(self, address):
        revisar(address)
        return connect_ex_original(self, address)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex


# --------------------------------------------------------------------------
# Hardware e integridad
# --------------------------------------------------------------------------

def detectar_hardware() -> dict:
    info = {
        "sistema": f"{platform.system()} {platform.release()}",
        "procesador": platform.processor() or "desconocido",
        "nucleos_logicos": os.cpu_count(),
    }
    try:
        import psutil
        info["ram_total_gb"] = round(psutil.virtual_memory().total / 1024**3, 1)
    except ImportError:
        pass
    try:
        import cpuinfo
        datos = cpuinfo.get_cpu_info()
        flags = set(datos.get("flags", []))
        info["procesador"] = datos.get("brand_raw", info["procesador"])
        info["avx2"] = "avx2" in flags
        info["avx512"] = any(f.startswith("avx512") for f in flags)
    except ImportError:
        pass
    try:
        import openvino as ov
        info["dispositivos_openvino"] = ov.Core().available_devices
    except ImportError:
        pass
    return info


def sha256_bytes(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


# --------------------------------------------------------------------------
# Habilidad (divulgacion progresiva)
# --------------------------------------------------------------------------

def leer_encabezado_skill(ruta: Path) -> dict:
    texto = ruta.read_text(encoding="utf-8")
    encabezado = {}
    if texto.startswith("---"):
        for linea in texto.split("---", 2)[1].strip().splitlines():
            if ":" in linea:
                clave, valor = linea.split(":", 1)
                encabezado[clave.strip()] = valor.strip()
    return encabezado


def leer_cuerpo_skill(ruta: Path) -> str:
    texto = ruta.read_text(encoding="utf-8")
    return texto.split("---", 2)[2].strip() if texto.startswith("---") else texto


# --------------------------------------------------------------------------
# Inferencia local con OpenVINO GenAI
# --------------------------------------------------------------------------

def generar(modelo_dir: Path, instrucciones: str, historia: str, max_tokens: int) -> str:
    import openvino_genai as ov_genai

    pipe = ov_genai.LLMPipeline(str(modelo_dir), "CPU")
    tokenizer = pipe.get_tokenizer()
    historial = [
        {"role": "system", "content": instrucciones},
        {"role": "user", "content": f"Historia de usuario:\n\n{historia}"},
    ]
    prompt = tokenizer.apply_chat_template(historial, add_generation_prompt=True)

    config = ov_genai.GenerationConfig()
    config.max_new_tokens = max_tokens
    config.do_sample = False  # salida determinista para reproducibilidad
    try:
        config.apply_chat_template = False  # la plantilla ya se aplico arriba
    except AttributeError:
        pass
    return str(pipe.generate(prompt, config)).strip()


# --------------------------------------------------------------------------
# Registro de auditoria
# --------------------------------------------------------------------------

def registrar(evento: dict) -> None:
    RUTA_LOG.parent.mkdir(exist_ok=True)
    with open(RUTA_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------
# Principal
# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="CasosQA Local con OpenVINO GenAI")
    parser.add_argument("--historia", help="Ruta de la historia de usuario")
    parser.add_argument("--modelo-dir", help="Ajustable: carpeta del modelo dentro de modelos/")
    parser.add_argument("--max-tokens", type=int, help="Ajustable: tokens maximos de salida")
    parser.add_argument("--sin-mitigacion", action="store_true",
                        help="Desactiva la validacion de rutas (solo demo de seguridad)")
    parser.add_argument("--probar-guardia", action="store_true",
                        help="Intenta una conexion a internet para demostrar la guardia de salida")
    args = parser.parse_args()

    politica = cargar_politica()
    bloqueados, ajustables = politica["bloqueados"], politica["ajustables"]
    mitigacion = not args.sin_mitigacion

    evento = {
        "marca_tiempo": datetime.now(timezone.utc).isoformat(),
        "entrada": args.historia,
        "mitigacion": mitigacion,
        "hash_agente_sha256": sha256_bytes(Path(__file__).read_bytes()),
    }

    print("=" * 64)
    print("CasosQA Local - Agente con OpenVINO GenAI")
    print("=" * 64)

    hardware = detectar_hardware()
    evento["hardware"] = hardware
    print("[hardware]", json.dumps(hardware, ensure_ascii=False))

    red = verificar_red(politica)
    evento["estado_red"] = red
    print(f"[red] {red}")

    instalar_guardia_salida(bloqueados["hosts_permitidos"])
    print(f"[guardia] Salida permitida solo hacia {bloqueados['hosts_permitidos']}")

    if args.probar_guardia:
        import urllib.request
        try:
            urllib.request.urlopen("https://huggingface.co", timeout=5)
            print("[guardia] FALLO: la conexion salio a internet")
            evento["resultado"] = "guardia_fallo"
        except Exception as e:
            print(f"[guardia] Conexion bloqueada: {e}")
            evento["resultado"] = "guardia_bloqueo_salida"
        evento["conexiones_bloqueadas"] = CONEXIONES_BLOQUEADAS
        registrar(evento)
        return 0

    if not args.historia:
        parser.error("--historia es obligatorio")

    encabezado = leer_encabezado_skill(RUTA_SKILL)
    print(f"[skill] {encabezado.get('name')}: {encabezado.get('description')}")

    try:
        ruta = validar_ruta(args.historia, politica, mitigacion)
        modelo_dir = validar_modelo(args.modelo_dir or ajustables["modelo_dir"])
    except PoliticaViolada as e:
        print(f"[BLOQUEO DE POLITICA] {e}")
        print("[BLOQUEO DE POLITICA] Operacion detenida antes de acceder al disco.")
        evento.update(resultado="bloqueado_por_politica", detalle=str(e))
        registrar(evento)
        return 2

    if not ruta.exists():
        print(f"[error] El archivo no existe: {args.historia}")
        evento["resultado"] = "archivo_inexistente"
        registrar(evento)
        return 1

    historia = ruta.read_text(encoding="utf-8")

    if not mitigacion:
        print("[ADVERTENCIA] Mitigacion desactivada: se leyo un archivo sin validar su ruta.")
        print(f"[ADVERTENCIA] Contenido expuesto: {historia[:80]!r}")
        print("[ADVERTENCIA] Sin controles, este contenido llegaria al modelo y a la salida.")
        evento.update(resultado="lectura_sin_mitigacion",
                      bytes_expuestos=len(historia.encode("utf-8")))
        registrar(evento)
        return 3

    if not modelo_dir.exists():
        print(f"[error] No se encontro el modelo en {modelo_dir}. "
              "Ejecute primero: python scripts/preparar_modelo.py")
        evento["resultado"] = "modelo_no_encontrado"
        registrar(evento)
        return 1

    max_tokens = args.max_tokens or ajustables["max_new_tokens"]
    print(f"[modelo] {modelo_dir.name} | runtime OpenVINO GenAI | dispositivo CPU | "
          f"max_new_tokens={max_tokens}")
    print("[inferencia] Generando casos de prueba...")
    inicio = time.perf_counter()
    respuesta = generar(modelo_dir, leer_cuerpo_skill(RUTA_SKILL), historia, max_tokens)
    latencia = round(time.perf_counter() - inicio, 2)
    hash_salida = sha256_bytes(respuesta.encode("utf-8"))

    print("-" * 64)
    print(respuesta)
    print("-" * 64)
    print(f"[resultado] Latencia: {latencia} s | hash de salida: {hash_salida[:16]}")

    evento.update(modelo=modelo_dir.name, runtime="openvino_genai", dispositivo="CPU",
                  max_new_tokens=max_tokens, latencia_s=latencia,
                  hash_salida_sha256=hash_salida,
                  conexiones_bloqueadas=CONEXIONES_BLOQUEADAS)

    # Aprobacion humana antes de guardar
    decision = input("[aprobacion] Guardar estos casos de prueba? (s/n): ").strip().lower()
    if decision != "s":
        print("[aprobacion] Rechazado por el revisor. No se guardo nada.")
        evento["resultado"] = "rechazado_por_revisor"
        registrar(evento)
        return 0

    salida_dir = RAIZ / bloqueados["carpeta_salida"]
    salida_dir.mkdir(exist_ok=True)
    archivo = salida_dir / f"casos_{ruta.stem}.md"
    archivo.write_text(respuesta + "\n", encoding="utf-8")
    print(f"[aprobacion] Aprobado. Guardado en {archivo.relative_to(RAIZ)}")

    evento.update(resultado="aprobado", salida=str(archivo.relative_to(RAIZ)))
    registrar(evento)
    return 0


if __name__ == "__main__":
    sys.exit(main())
