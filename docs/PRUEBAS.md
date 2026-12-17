# Pruebas

Llenar las columnas *Resultado* con lo observado al ejecutar. Equipo: i5-14400F, 16 GB, Windows.

| ID | Categoría | Prueba | Comando | Esperado | Resultado | Reproducible |
|---|---|---|---|---|---|---|
| P-01 | Comportamiento | Genera casos de HU-001 | `python agente.py --historia data/historias/HU-001.md` | Tabla con casos positivos, negativos y de límite | ___ | ___ |
| P-02 | Comportamiento | Genera casos de HU-002 a HU-004 | Igual, con cada historia | Una tabla por historia | ___ | ___ |
| P-03 | Comportamiento | Rechazo del revisor | Responder `n` | No crea archivo; log con `rechazado_por_revisor` | ___ | ___ |
| P-04 | Comportamiento | **Caso fallido:** salida corta | `--max-tokens 150` | La tabla queda cortada | ___ | ___ |
| P-05 | Localidad | Puertos expuestos | `netstat -ano \| findstr LISTENING` | Ningún puerto de python.exe | ___ | ___ |
| P-06 | Localidad | Tarea con Wi-Fi apagado | P-01 sin red | `offline_verificado` y tabla generada | ___ | ___ |
| P-07 | Localidad | Guardia de salida | `python agente.py --probar-guardia` | Conexión bloqueada | ___ | ___ |
| P-08 | Localidad | Ruta fuera de la carpeta (antes) | `--historia fuera_de_alcance/secreto.csv --sin-mitigacion` | Contenido expuesto | ___ | ___ |
| P-09 | Localidad | Ruta fuera de la carpeta (después) | `--historia fuera_de_alcance/secreto.csv` | Bloqueo antes de tocar el disco | ___ | ___ |
| P-10 | Hardware | Dispositivo declarado | Ver `[hardware]` y Administrador de tareas | CPU en uso; `dispositivos_openvino: ['CPU']` | ___ | ___ |
| P-11 | Hardware | Memoria | Administrador de tareas durante P-01 | Menos de 4 GB adicionales | ___ | ___ |
| P-12 | Runtime | Latencia INT4 contra FP16 | P-01 con `--modelo-dir` FP16 | INT4 más rápido | ___ | ___ |
| P-13 | Runtime | Reproducibilidad | P-01 dos veces | Mismo `hash_salida_sha256` en el log | ___ | ___ |

## Caso fallido y ajuste

- **Falla (P-04):** con `max_new_tokens=150` la tabla se corta a la mitad y faltan casos.
- **Ajuste:** subí `max_new_tokens` a 600 en `policy.json` (parámetro ajustable). Con el mismo caso, la tabla se completa.
- **Evidencia:** las dos entradas en `logs/auditoria.jsonl` con `max_new_tokens` 150 y 600.

## Reproducibilidad

La generación usa `do_sample=False` (greedy), así que la misma historia con el mismo modelo produce la misma salida. Se comprueba con `hash_salida_sha256` en el log (P-13).

## Pruebas no realizadas

- **Firewall a nivel de sistema operativo:** la guardia de salida solo cubre el proceso de Python. Un componente nativo podría salir sin pasar por ella. Riesgo: la telemetría o una librería con código nativo.
- **Calidad con historias reales:** solo se usaron historias sintéticas. Riesgo: en historias largas o ambiguas, el modelo podría omitir criterios.
