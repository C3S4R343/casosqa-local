# SOVEREIGNTY

## Problema

- **Situación:** los equipos de QA escriben casos de prueba a mano a partir de historias de usuario, o pegan esas historias en asistentes de IA en la nube.
- **Brecha:** escribirlos a mano es lento; usar la nube expone reglas de negocio confidenciales a terceros.
- **Impacto:** retraso en el ciclo de pruebas o fuga de información del cliente.
- **Necesidad:** generar casos de prueba con IA sin que las historias salgan de la máquina.

## Afirmación de localidad

**Inferencia local, offline-capable.** Arquitectura totalmente local en ejecución. No se afirma que sea "100 % privado".

## Componentes

| Componente | ¿Local? | Nota |
|---|---|---|
| Historias de usuario | Sí | `data/historias/`, sintéticas |
| Habilidad (SKILL.md) | Sí | |
| Política (policy.json) | Sí | |
| Modelo INT4 | Sí | En disco, después de la descarga |
| Runtime OpenVINO GenAI | Sí | Incrustado, sin puertos |
| Casos generados | Sí | `salida/` |
| Log de auditoría | Sí | `logs/auditoria.jsonl` |
| Descarga del modelo | No | Hugging Face, una sola vez |
| Instalación de paquetes | No | PyPI, una sola vez |
| Telemetría de OpenVINO | No | Desactivada con `opt_in_out --opt_out` y bloqueada por la guardia |
| Sonda de red | No | Abre y cierra un socket TCP a 8.8.8.8:53 sin enviar datos |

**Componentes locales en ejecución: 7 de 11.** Los 4 restantes ocurren en la instalación o no transportan datos del usuario.

## ¿Por qué un modelo local no basta?

Un modelo local puede seguir filtrando información si el código que lo rodea lee archivos que no debe, abre puertos o usa librerías que envían telemetría. Lo comprobé en este proyecto: al instalar y usar por primera vez las dependencias en un entorno de prueba, se registró un intento de conexión a Google Analytics, lo que coincide con la telemetría de OpenVINO/NNCF. Por eso la soberanía depende de controles deterministas: rutas autorizadas, guardia de salida y ningún puerto expuesto.

## ¿Qué datos sí salen de la máquina?

- Durante la instalación: solicitudes a PyPI y Hugging Face, que solo revelan qué paquetes y modelo se descargan.
- Telemetría de OpenVINO, si no se desactiva.
- Durante la ejecución: ningún contenido de las historias. La única conexión saliente es la sonda de red, sin datos.

## Controles

| Control | Tipo | Evidencia |
|---|---|---|
| Rutas autorizadas antes de tocar el disco | Bloqueado | Prueba con `secreto.csv` |
| Modelo solo dentro de `modelos/` | Bloqueado / ajustable | `--modelo-dir ../otro` bloqueado |
| Guardia de salida (solo 127.0.0.1) | Bloqueado | `--probar-guardia` |
| Runtime sin servidor | Diseño | `netstat -ano` |
| Aprobación humana antes de guardar | Proceso | Prompt `s/n` |
| Log de auditoría estructurado | Trazabilidad | `logs/auditoria.jsonl` |
| Huellas SHA-256 del código | Integridad | `scripts/integridad.py` |
| SBOM CycloneDX | Cadena de suministro | `sbom.cdx.json` |
| Paquete con checksum | Entrega | `scripts/empaquetar.py --verificar` |

## Decisión de liberación

**Liberado para uso interno con datos sintéticos o no sensibles. No liberado para producción con datos reales de clientes.**

La decisión se basa en evidencia: la prueba sin red, el bloqueo de rutas antes y después, la guardia de salida, el SBOM y el paquete verificado (ver [docs/PRUEBAS.md](docs/PRUEBAS.md)).

Para liberarlo en un entorno real haría falta:
1. Revisar las licencias y vulnerabilidades del SBOM.
2. Hacer una prueba de exposición a nivel de sistema operativo (firewall), no solo del proceso de Python.
3. Validar la calidad de los casos con un conjunto más grande de historias reales anonimizadas.
4. Asignar un revisor humano responsable de aprobar cada salida.

## Aprendizajes

1. Un equipo sin GPU compatible puede correr un agente útil si se eligen bien el modelo, la cuantización y el runtime.
2. La soberanía de datos no depende solo de que el modelo sea local, sino de barreras deterministas de red y de rutas, y de revisar qué hacen las dependencias.

## Limitación

La latencia en CPU y el límite de tokens hacen que el agente sirva para trabajo por lotes, no para chat en tiempo real. Además, un modelo de 1.5B puede omitir criterios, por eso cada salida requiere aprobación humana.
