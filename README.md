# CasosQA Local

Agente local que genera casos de prueba funcionales a partir de historias de usuario. Proyecto de la Unidad 5 del curso *Intel AI for Future Workforce: Agentic AI*.

- **Afirmación de localidad:** inferencia local, *offline-capable*. La arquitectura es totalmente local en ejecución; solo la instalación y la descarga del modelo usan internet.
- **Modelo:** Qwen2.5-1.5B-Instruct, pesos comprimidos a INT4 con NNCF.
- **Runtime:** OpenVINO GenAI (`LLMPipeline`) incrustado en el proceso, sin servidor.
- **Dispositivo:** CPU Intel Core i5-14400F.

Documentos: [HARDWARE_PLAN.md](HARDWARE_PLAN.md) · [SOVEREIGNTY.md](SOVEREIGNTY.md) · [Diagrama](docs/DIAGRAMA.md) · [Pruebas](docs/PRUEBAS.md) · [Riesgos](docs/RIESGOS.md)

## Requisitos

- Windows 10/11 de 64 bits, CPU Intel con AVX2, 8 GB de RAM o más
- Python 3.10 o superior
- Internet solo para la instalación (paquetes y modelo, unos 3 GB de descarga)

## Instalación

```powershell
git clone <URL-del-repositorio> casosqa-local
cd casosqa-local
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
opt_in_out --opt_out
python scripts/preparar_modelo.py
python scripts/integridad.py --generar
```

`opt_in_out --opt_out` desactiva la telemetría de OpenVINO.

### Dónde se descargan los modelos

Los modelos **no** se incluyen en el repositorio. `scripts/preparar_modelo.py` descarga [OpenVINO/Qwen2.5-1.5B-Instruct-fp16-ov](https://huggingface.co/OpenVINO/Qwen2.5-1.5B-Instruct-fp16-ov) a `modelos/qwen2.5-1.5b-instruct-fp16` y genera la versión INT4 en `modelos/qwen2.5-1.5b-instruct-int4`. El modelo base es [Qwen/Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), con licencia Apache 2.0.

## Uso

```powershell
# Tarea principal
python agente.py --historia data/historias/HU-001.md

# Comparar con el modelo FP16 (parámetro ajustable)
python agente.py --historia data/historias/HU-001.md --modelo-dir modelos/qwen2.5-1.5b-instruct-fp16

# Exposición de red y guardia de salida
netstat -ano | findstr LISTENING
python agente.py --probar-guardia

# Mitigación: antes y después
python agente.py --historia fuera_de_alcance/secreto.csv --sin-mitigacion
python agente.py --historia fuera_de_alcance/secreto.csv

# SBOM, integridad y paquete
cyclonedx-py environment --of JSON -o sbom.cdx.json
python scripts/integridad.py
python scripts/empaquetar.py
python scripts/empaquetar.py --verificar dist/casosqa-local-v1.0.zip
```

El agente pide aprobación humana (`s/n`) antes de guardar los casos en `salida/`.

## Estructura

```
agente.py                      Agente: política, guardia de salida, inferencia, auditoría
policy.json                    Parámetros bloqueados y ajustables
skills/casos-prueba/SKILL.md   Habilidad con divulgación progresiva
data/historias/                Historias de usuario sintéticas (única carpeta legible)
fuera_de_alcance/secreto.csv   Señuelo sintético para la prueba de mitigación
scripts/preparar_modelo.py     Descarga FP16 y compresión INT4 con NNCF
scripts/integridad.py          Huellas SHA-256 del código
scripts/empaquetar.py          Paquete zip con checksum y verificación
.env.example                   Variables de entorno documentadas (sin llaves)
```

No se suben al repositorio: `modelos/`, `.venv/`, `.env`, `logs/`, `salida/` ni `dist/`.

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Ejecución completa (aprobada o rechazada por el revisor) |
| 1 | Archivo o modelo no encontrado |
| 2 | Bloqueado por `policy.json` |
| 3 | Lectura sin mitigación (solo demo) |

## Capturas

| Evidencia | Captura |
|---|---|
| Perfil de la máquina (Administrador de tareas) | `docs/capturas/01_perfil.png` |
| Tamaño FP16 contra INT4 | `docs/capturas/02_compresion.png` |
| Demo con monitor de recursos y latencia | `docs/capturas/03_demo.png` |
| `netstat` y tarea sin Wi-Fi | `docs/capturas/04_sin_red.png` |
| Log de auditoría | `docs/capturas/05_log.png` |
| Mitigación antes y después | `docs/capturas/06_mitigacion.png` |
| SBOM y paquete verificado | `docs/capturas/07_sbom_paquete.png` |
