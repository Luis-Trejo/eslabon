# Diagramas de arquitectura — Eslabón

> Versión 1 · 2026-10-22 · Derivados de [`ARQUITECTURA-NUBE.md`](../ARQUITECTURA-NUBE.md) (opción 1 aprobada, D-012) y
> [`FUNCIONAL.md`](../FUNCIONAL.md). Mermaid: se ven en GitHub, CodeCommit (vista previa de Markdown) y VS Code.

## 1. Contexto

```mermaid
flowchart LR
    Kike(["Kike<br/>centro de mando local<br/>(PC)"])
    subgraph AWS["AWS cuenta 881953411486 · us-east-1 · proyecto=eslabon"]
        API["API Gateway HTTP/WebSocket<br/>+ Lambda"]
        Plat["Plataforma Eslabón<br/>(datos, laboratorio, riesgo, ejecución paper)"]
    end
    Fuentes[["Fuentes de datos<br/>Alpaca, Tiingo, SEC EDGAR, Taiwán OpenAPI,<br/>FRED, Banxico, noticias, holdings ETF"]]
    Broker[["Brokers en paper<br/>Alpaca paper · IBKR paper (si se abre)"]]
    LLM[["Bedrock / API Anthropic<br/>(extracción, tutor, revisión)"]]
    Kike <-->|HTTPS + Cognito| API
    API <--> Plat
    Fuentes -->|ingesta programada| Plat
    Plat <-->|órdenes paper, posiciones| Broker
    Plat <-->|batch| LLM
```

## 2. Camino frío (lotes) y camino caliente (sesión)

```mermaid
flowchart TB
    subgraph Programacion["Orquestación"]
        EB["EventBridge Scheduler<br/>(America/New_York, America/Mexico_City)"]
        SF["Step Functions"]
        EB --> SF
    end

    subgraph Frio["CAMINO FRÍO · reproducible · fuente de verdad"]
        CON["Lambda conectores<br/>(imagen común)"]
        BR[("S3 bronze<br/>versionado + Object Lock 30 d<br/>crudo + manifiesto")]
        TR["Lambda / Fargate Spot<br/>DuckDB · Polars"]
        SI[("S3 Tables · Iceberg<br/>silver: tipado, doble fecha")]
        GO[("S3 Tables · Iceberg<br/>gold: features, señales, universo PIT")]
        CON --> BR --> TR --> SI --> GO
    end

    subgraph Caliente["CAMINO CALIENTE · horario de mercado"]
        FG["Fargate 09:15-16:15 ET<br/>captura intradía + decisiones B"]
        DDB[("DynamoDB<br/>precios del día, posiciones,<br/>estado de riesgo, kill switch")]
        FG <--> DDB
    end

    SF --> CON
    SF --> TR
    SF --> FG
    FG -->|vuelco cada N min| BR
    GO -->|features| FG
    GO --> ATH["Athena"]
    GO --> LAB["Laboratorio DuckDB<br/>(PC o Fargate Spot)"]
    DDB --> APIW["API WebSocket / HTTP"]
    ATH --> APIW
    APIW --> FRONT(["Centro de mando local"])
```

## 3. Ejecución y riesgo (nada llega al broker sin pasar por el gestor)

```mermaid
flowchart LR
    EST["Estrategia aprobada<br/>datos_hasta(t) → pesos(t)"] --> RG{"Gestor de riesgo<br/>topes, tema IA ≤ X %,<br/>interruptor de burbuja,<br/>datos frescos, horario"}
    RG -->|aprueba / recorta| OMS["OMS<br/>pesos → órdenes<br/>(enteras, límites, CLS 15:45)"]
    RG -->|rechaza| LOG[("Bitácora<br/>ops / DynamoDB")]
    OMS --> AD{"Adaptador"}
    AD --> SIM["SimBroker"]
    AD --> ALP["AlpacaPaper"]
    AD --> IB["IbkrPaper<br/>(IB Gateway + IBC)"]
    AD -.->|"🔒 fase 4: RADAR_LIVE + lista blanca<br/>+ confirmación de Kike"| LIVE["*Live"]
    SIM --> LOG
    ALP --> LOG
    IB --> LOG
    KS(["Kill switch<br/>(front, Telegram, flag)"]) --> RG
```

## 4. La rueda de investigación

```mermaid
flowchart LR
    P["1 Pregunta"] --> PR["2 Pre-registro<br/>(antes de ver datos)"]
    PR --> D["3 Datos PIT"]
    D --> V["4 Variables"]
    V --> B["5 Backtest con costos"]
    B --> VA["6 Validación<br/>OOS · por régimen · N intentos"]
    VA --> VE{"7 Veredicto"}
    VE -->|archivar| L["9 Lección"]
    VE -->|iterar| P
    VE -->|pasa| PA["8 Paper en vivo"]
    PA --> L
    L --> P
    BK(["Bitácora de Kike (F14)"]) --> P
    CR(["Consejo de revisión (F15)"]) -.-> VA
```

## 5. Conocimiento y búsqueda point-in-time

```mermaid
flowchart LR
    SRC[["EDGAR · Taiwán · noticias · IR"]] --> BRZ[("bronze<br/>documentos crudos")]
    BRZ --> EX["Lambda extracción<br/>Haiku batch · texto marcado como dato"]
    EX --> KN[("kn_* Iceberg<br/>documentos, eventos, insiders,<br/>published_at / ingested_at")]
    BRZ --> EMB["Embeddings Titan v2 batch"]
    EMB --> VEC[("S3 Vectors<br/>metadata published_at")]
    KN --> GR["Grafo de la cadena<br/>aristas con evidencia y vigencia"]
    Q(["¿Qué se sabía de X el día T?"]) --> RET["Recuperación propia<br/>filtro published_at ≤ T"]
    RET --> VEC
    RET --> KN
```

## 6. Anillos del universo

```mermaid
flowchart TB
    subgraph CTX["Contexto (comparación): SPY · QQQ · tasas · dólar · VIX"]
        subgraph PER["Periferia lateral (se observa): espacio/satélites (SPCX) · robótica · defensa · privadas (OpenAI, Anthropic)"]
            subgraph NUC["Núcleo (se opera): chips · memoria · equipo · foundry · redes · servidores · energía · red eléctrica · enfriamiento · agua · REITs DC"]
            end
        end
    end
```
