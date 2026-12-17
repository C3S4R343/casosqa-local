# Diagrama

## Sistema actual

```mermaid
flowchart LR
    A[Historia de usuario] --> B{QA}
    B -->|Manual| C[Escribe casos a mano<br/>lento]
    B -->|Copia y pega| D[Asistente IA en la nube<br/>datos salen de la empresa]
    C --> E[Casos de prueba]
    D --> E
```

## Sistema propuesto: CasosQA Local

```mermaid
flowchart TD
    U[QA ejecuta agente.py] --> P[1. Carga policy.json]
    P --> R[2. Sonda de red<br/>estado en_linea u offline]
    R --> G[3. Instala guardia de salida<br/>solo 127.0.0.1]
    G --> S[4. Lee encabezado de SKILL.md]
    S --> V{5. Ruta dentro de<br/>data/historias?}
    V -->|No| X[BLOQUEO DE POLITICA<br/>se registra en el log]
    V -->|Sí| H[6. Lee historia de usuario]
    H --> I[7. Carga instrucciones completas de SKILL.md]
    I --> M[8. OpenVINO GenAI LLMPipeline<br/>Qwen2.5-1.5B INT4 en CPU]
    M --> O[9. Tabla de casos de prueba<br/>latencia y hash]
    O --> A{10. Aprobación humana}
    A -->|s| F[salida/casos_HU.md]
    A -->|n| N[No se guarda]
    F --> L[(logs/auditoria.jsonl)]
    N --> L
    X --> L
```

Todo ocurre dentro de la máquina local: no hay servidores ni puertos abiertos.
