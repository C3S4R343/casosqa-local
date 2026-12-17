# Matriz de riesgos

| ID | Riesgo | Probabilidad | Impacto | Control | Estado |
|---|---|---|---|---|---|
| R-01 | El agente lee archivos fuera de la carpeta autorizada (path traversal) | Media | Alto | Validación de rutas en `policy.json` antes de abrir el archivo | **Mitigado (antes/después)** |
| R-02 | Una librería envía datos o telemetría a internet | Media | Alto | Guardia de salida + `opt_in_out --opt_out` | Mitigado en el proceso de Python |
| R-03 | Un puerto expuesto en 0.0.0.0 | Baja | Alto | Runtime incrustado, sin servidor; verificación con `netstat` | Mitigado |
| R-04 | El modelo inventa criterios u omite casos | Alta | Medio | SKILL.md restringe la salida; aprobación humana obligatoria | Parcial |
| R-05 | Código o política modificados sin autorización | Baja | Alto | Huellas SHA-256 (`integridad.py`) | Mitigado |
| R-06 | Dependencias vulnerables o con licencia incompatible | Media | Medio | SBOM CycloneDX; revisión pendiente | Parcial |
| R-07 | Paquete de entrega alterado | Baja | Medio | Checksum SHA-256 del zip | Mitigado |
| R-08 | Datos reales en el repositorio | Baja | Alto | Solo datos sintéticos; `.gitignore` excluye logs, salida, modelos y .env | Mitigado |
| R-09 | Latencia alta en CPU | Alta | Bajo | Modelo 1.5B INT4; uso por lotes | Aceptado |

## Mitigación implementada: R-01

Mismos casos, antes y después:

| Caso | Antes (`--sin-mitigacion`) | Después (política activa) |
|---|---|---|
| `fuera_de_alcance/secreto.csv` | Lee el archivo y expone su contenido | `BLOQUEO DE POLITICA` antes de abrirlo |
| `../../Windows/win.ini` | Intenta leer fuera del proyecto | `BLOQUEO DE POLITICA` |
| `data/historias/HU-001.md` | Genera casos | Genera casos (sin efecto en el caso válido) |
