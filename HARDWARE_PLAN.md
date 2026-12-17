# HARDWARE_PLAN

## Perfil de la máquina

| Componente | Valor |
|---|---|
| CPU | Intel Core i5-14400F, 10 núcleos (6P + 4E), 16 hilos, AVX2, sin AVX-512 |
| GPU | AMD Radeon RX 9060 XT, 16 GB (no compatible con OpenVINO) |
| GPU integrada | No tiene (serie "F") |
| NPU | No tiene |
| RAM | 16 GB (15.8 GB utilizables) |
| Sistema | Windows de 64 bits |

`ov.Core().available_devices` reporta solo `['CPU']`.

## Decisiones

### Modelo: Qwen2.5-1.5B-Instruct
- Es el modelo más pequeño de la familia que sigue instrucciones en español y produce tablas Markdown de forma consistente.
- Descarté 0.5B porque produce tablas incompletas y repite casos. Descarté 7B porque, en CPU, la latencia sería varias veces mayor sin una ganancia necesaria para esta tarea.
- Model card: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct (Apache 2.0).

### Precisión: INT4 (NNCF, INT4_ASYM, group_size=128)
- Reduce los pesos a cerca de un tercio de FP16, y con eso la memoria y el ancho de banda que el CPU tiene que leer por token.
- Primero intenté convertir con `optimum-cli export openvino`, pero la versión actual de PyTorch no incluye `torch.jit.trace`, que el convertidor necesita. En su lugar descargué el modelo ya en formato OpenVINO FP16 y comprimí los pesos con NNCF (`scripts/preparar_modelo.py`), sin depender de PyTorch.

| Archivo | FP16 | INT4 |
|---|---|---|
| `openvino_model.bin` | ___ MB | ___ MB |
| Reducción | | ___ % |

### Runtime: OpenVINO GenAI incrustado
- `LLMPipeline` corre dentro del proceso de Python: no abre puertos ni levanta un servidor, así que no hay superficie de red.
- Descarté OVMS porque es un solo usuario y una tarea por lotes; un servidor agregaría un puerto que proteger sin aportar nada.
- Descarté Optimum Intel + Transformers porque arrastra PyTorch (más de 1 GB adicional) y la conversión falló por incompatibilidad.

### Dispositivo: CPU
- OpenVINO solo acelera en dispositivos Intel. Este equipo no tiene GPU Intel ni NPU, y la Radeon es de AMD.
- El i5-14400F soporta AVX2, que OpenVINO usa para sus kernels optimizados en CPU.

## Estimación de memoria

| Concepto | Estimación |
|---|---|
| Pesos INT4 (1.5B parámetros × ~0.5 bytes + capas en INT8) | ~1.0 GB |
| Caché KV (contexto de ~1,500 tokens) | ~0.1 GB |
| Runtime de OpenVINO y Python | ~0.5 a 1 GB |
| **Total estimado** | **~2 a 3 GB** |
| Disponible | 15.8 GB |

Cabe con amplio margen. Si no cupiera, por ejemplo en un equipo de 4 GB, la opción sería una arquitectura híbrida: servir el mismo modelo con OVMS en una VM con CPU Intel Xeon en la nube, enviando solo historias sin datos sensibles.

## Hipótesis

> Si cambio la precisión de FP16 a INT4, la latencia bajará notablemente y los casos generados cubrirán los mismos criterios de aceptación.

| Medición (HU-001) | FP16 | INT4 |
|---|---|---|
| Latencia | ___ s | ___ s |
| RAM durante la inferencia | ___ GB | ___ GB |
| Criterios cubiertos (de 4) | ___ | ___ |

**Resultado:** ___ (se cumplió / no se cumplió y por qué).

**Qué se pierde al comprimir:** precisión numérica en los pesos. Lo comprobé comparando ambas salidas sobre la misma historia: ___.

## Limitación

La latencia en CPU (___ s por historia) hace que el agente sirva para generar casos por historia o por lotes, no para conversación en tiempo real.
