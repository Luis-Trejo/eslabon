# 13 — Precios de nube 2026 (AWS us-east-1 y alternativas) y estimación por perfil

**Fecha de la investigación:** 2026-10-21
**Proyecto:** radar-mercados (datos de mercado + trading personal, 1 usuario, presupuesto chico con topes de gasto)
**Región base:** us-east-1 (N. Virginia), por cercanía a los mercados de NY.
**Relación con otros docs:** complementa `06-infra-costos.md` (respaldo, VPS y volúmenes). Este doc se enfoca en los precios unitarios verificados y en tres perfiles de arquitectura.

> **Convención de estado**
> - **EVIDENCIA-API**: dato leído de la **AWS Price List API** oficial (`https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<Servicio>/current/us-east-1/index.json`), consultada el 2026-10-21. Junto a cada servicio va la `publicationDate` del archivo. Es la misma fuente que alimenta las páginas de precios y la calculadora.
> - **EVIDENCIA**: dato leído en la página oficial de precios o en la documentación del proveedor el 2026-10-21 (la URL va en la tabla de fuentes, §9).
> - **NO VERIFICADO**: la página no cargó o no mostraba el dato, así que viene de conocimiento previo o de terceros. Confírmalo antes de decidir.
> - **[Est]**: estimación propia con supuestos explícitos.
>
> Precios en USD, sin impuestos. 1 mes = 730 h.

---

## 0. Resumen ejecutivo

- **Con estas cargas, la cuenta de nube razonable cae entre ~7 y ~45 USD/mes** según el perfil y la escala (§8). El almacenamiento es casi gratis: 150 GB en S3 cuestan 3.45 USD/mes. **Lo que dispara el costo no son los datos sino los servicios con mínimo mensual siempre prendido.**
- **Trampas que pueden costar 30-350 USD/mes sin que te des cuenta:** OpenSearch Serverless (mínimo de 175-350 USD/mes), Bedrock Knowledge Bases en modo administrado (5 USD por GB de datos crudos al mes), NAT Gateway (~33 USD/mes + 0.045 USD/GB), Timestream for InfluxDB (~90 USD/mes la instancia más chica), QuickSight con un usuario Pro o Q (cuota de 250 USD/mes por cuenta), Microsoft Fabric F2 siempre prendido (263 USD/mes PAYG).
- **Para la búsqueda semántica con filtro por fecha, la opción barata en AWS es Amazon S3 Vectors** (GA desde 2025-12-02, metadatos filtrables por número/fecha). Con ~1 M de vectores sale en centavos o pocos dólares al mes. Usado como vector store de Bedrock KB (o directo con su API), **evita el mínimo de OpenSearch Serverless**.
- **Timestream for LiveAnalytics no acepta clientes nuevos** desde 2025-06-20. Para series de tiempo conviene Parquet + DuckDB/Athena, o DynamoDB para el estado caliente.

---

## 1. Almacenamiento y lakehouse (AWS)

### 1.1 Amazon S3 (Price List API `AmazonS3`, publicationDate 2026-10-15)

| Concepto | Precio | Unidad | Free tier | Estado |
|---|---|---|---|---|
| S3 Standard | 0.023 (primeros 50 TB); 0.022 (siguientes 450 TB) | USD/GB-mes | No hay always-free específico de S3. Hay créditos de cuenta nueva (§7) | EVIDENCIA-API |
| Intelligent-Tiering, Frequent Access | 0.023 | USD/GB-mes | — | EVIDENCIA-API |
| Intelligent-Tiering, Infrequent Access | 0.0125 | USD/GB-mes | — | EVIDENCIA-API |
| Intelligent-Tiering, Archive Instant Access | 0.004 | USD/GB-mes | — | EVIDENCIA-API |
| Intelligent-Tiering, monitoreo | 0.0025 | USD por 1,000 objetos/mes | Los objetos < 128 KB no se monitorean ni se mueven de capa (NO VERIFICADO en esta sesión) | EVIDENCIA-API |
| PUT / COPY / POST / LIST | 0.005 | USD por 1,000 requests | — | EVIDENCIA-API |
| GET y demás | 0.0004 | USD por 1,000 requests | — | EVIDENCIA-API |
| Egress a internet (primeros 10 TB/mes) | 0.09 | USD/GB | **100 GB/mes gratis, sumando todos los servicios y regiones** | EVIDENCIA-API (`AWSDataTransfer`, 2026-09-16) + EVIDENCIA (página S3) |
| Egress, siguientes 40 TB | 0.085 | USD/GB | — | EVIDENCIA-API |
| Transferencia S3 → servicios AWS en la misma región | 0.00 | USD/GB | — | EVIDENCIA-API |

**Nota sobre Intelligent-Tiering:** con un lake de 20-150 GB, el ahorro máximo posible ronda 1-2 USD/mes, y el monitoreo de muchos Parquet chicos se lo puede comer. **Recomendación: S3 Standard y compactar los archivos.**

### 1.2 Amazon S3 Tables (Iceberg administrado), us-east-1 (Price List API `AmazonS3`)

| Concepto | Precio | Unidad | Estado |
|---|---|---|---|
| Almacenamiento (primeros 50 TB) | 0.0265 | USD/GB-mes (≈15 % más que S3 Standard) | EVIDENCIA-API |
| Almacenamiento con Intelligent-Tiering (FA / IA / AIA) | 0.0265 / 0.0144 / 0.0046 | USD/GB-mes | EVIDENCIA-API |
| Monitoreo de objetos | 0.025 | USD por 1,000 objetos/mes (**10x lo de S3 INT**) | EVIDENCIA-API |
| PUT/COPY/POST/LIST | 0.005 | USD por 1,000 | EVIDENCIA-API |
| GET y demás | 0.0004 | USD por 1,000 | EVIDENCIA-API |
| Compactación: objetos procesados | 0.002 | USD por 1,000 objetos | EVIDENCIA-API |
| Compactación binpack: datos procesados | 0.005 | USD/GB | EVIDENCIA-API |
| Compactación sort / z-order | 0.01 USD/GB + 0.002 USD/1,000 objetos | — | EVIDENCIA-API |
| Replicación | 0.01 | USD por 1,000 actualizaciones de tabla | EVIDENCIA-API |

[Est] Con 60 GB y ~10,000 objetos: 1.59 (almacenamiento) + 0.25 (monitoreo) + ~0.05 (compactación) ≈ **1.9 USD/mes**, contra 1.38 USD/mes en S3 Standard con Iceberg/Parquet "a mano". El sobreprecio es chico; el riesgo está en **escribir muchos archivos chicos** (ingesta por minuto), porque se disparan el monitoreo por objeto y la compactación.

### 1.3 Consulta y catálogo

| Servicio | Precio | Unidad | Free tier / mínimo | Estado |
|---|---|---|---|---|
| Athena SQL (sobre S3) | 5.00 | USD/TB escaneado | La página no publica un mínimo por consulta para datos en S3. Para consultas federadas: mínimo de 10 MB, redondeado al MB. Históricamente también era de 10 MB en S3 (NO VERIFICADO) | EVIDENCIA-API (`AmazonAthena`, 2026-09-11) + EVIDENCIA |
| Athena Spark | 0.35 | USD/DPU-hora | — | EVIDENCIA-API |
| Glue Data Catalog: objetos | 1.00 USD por 100,000 objetos/mes, arriba del primer millón | — | **1 M de objetos y 1 M de requests gratis al mes** | EVIDENCIA |
| Glue Data Catalog: requests | 1.00 | USD por millón (arriba del primer millón) | — | EVIDENCIA-API (`AWSGlue`, 2026-10-12) |
| Glue ETL (Spark) | 0.44 (Glue ≤5); 0.308 (Glue 6.0+); Flex 0.29 / 0.203 | USD/DPU-hora, cobro por segundo | Mínimo histórico de 1 min (NO VERIFICADO) | EVIDENCIA-API |
| Glue crawler | 0.44 | USD/DPU-hora | La página dice "por segundo" y no menciona mínimo; antes había un mínimo de 10 min por corrida (NO VERIFICADO) | EVIDENCIA-API |
| Glue optimización Iceberg (compactación en catálogo) | 0.44 | USD/DPU-hora | — | EVIDENCIA-API |

**Glue ETL no aplica** a este volumen: un job de Python/DuckDB en Lambda o Fargate hace lo mismo por centavos. **Tampoco uses crawlers:** usa *partition projection* de Athena o registra las tablas por API/Iceberg.

---

## 2. Cómputo y orquestación (AWS)

| Servicio | Precio | Unidad | Free tier | Estado |
|---|---|---|---|---|
| Lambda x86 | 0.0000166667 | USD/GB-s | **1 M requests + 400,000 GB-s al mes (always free)** | EVIDENCIA + EVIDENCIA-API (`AWSLambda`) |
| Lambda Arm (Graviton) | 0.0000133334 | USD/GB-s | Igual | EVIDENCIA (sale de un ejemplo de la página) |
| Lambda requests | 0.20 | USD/millón | Igual | EVIDENCIA |
| EventBridge Scheduler | 1.00 | USD por millón de invocaciones | **14 M de invocaciones/mes gratis** | EVIDENCIA |
| Step Functions Standard | 0.000025 | USD por transición de estado (= 25 USD/millón) | **4,000 transiciones/mes gratis** | EVIDENCIA-API (`AmazonStates`, 2026-09-11) |
| Step Functions Express | 1.00 USD/millón de requests + 0.00001667 USD/GB-s (primeros 3.6 M de GB-s) | — | — | EVIDENCIA-API |
| ECS Fargate Linux x86 | 0.04048 vCPU-h; 0.004445 GB-h | USD | — | EVIDENCIA-API (`AmazonECS`, 2026-10-19) |
| ECS Fargate Linux ARM | 0.03238 vCPU-h; 0.00356 GB-h | USD | — | EVIDENCIA-API |
| Fargate almacenamiento efímero > 20 GB | 0.000111 | USD/GB-h | 20 GB incluidos | EVIDENCIA-API |
| Fargate Spot | "Hasta 70 % menos". La tabla regional no cargó | — | — | **NO VERIFICADO** (precio exacto) |
| EC2 t4g.small (2 vCPU, 2 GiB) | 0.0168/h ≈ **12.26 USD/mes** | On-demand Linux | Hubo un free trial de t4g.small (750 h/mes) con vigencia anual; no confirmé si sigue en 2026 | EVIDENCIA (mapa de precios oficial `b0.p.awsstatic.com`, Last-Modified 2026-10-15) |
| EC2 t4g.medium (2 vCPU, 4 GiB) | 0.0336/h ≈ **24.53 USD/mes** | On-demand Linux | — | EVIDENCIA (ídem) |
| EC2 t4g.micro / t4g.large | 0.0084 / 0.0672 | USD/h | — | EVIDENCIA |
| EC2 Spot t4g.small / t4g.medium | 0.0077 / 0.0144 | USD/h (foto del 2026-10-21; varía por AZ y por hora) | — | EVIDENCIA (feed oficial de precios Spot `website.spot.ec2.aws.a2z.com/spot.js`) |
| App Runner | 0.064 vCPU-h + 0.007 GB-h (activo); 0.007 GB-h provisionado inactivo | USD | — | EVIDENCIA + EVIDENCIA-API. La página no muestra aviso de cierre; aun así, el servicio lleva tiempo sin novedades (NO VERIFICADO sobre su futuro) |
| API Gateway HTTP API | 1.00 USD/millón (primeros 300 M) | — | Free tier de 12 meses en cuentas viejas; en el plan nuevo hay que revisarlo (NO VERIFICADO) | EVIDENCIA-API (`AmazonApiGateway`, 2026-10-13) |
| EBS gp3 | 0.08 USD/GB-mes; incluye 3,000 IOPS y 125 MB/s | — | — | **NO VERIFICADO para us-east-1**: la página solo lo muestra en un ejemplo sin región. Snapshots: 0.05 USD/GB-mes (ejemplo, sin región) |

### 2.1 GPU por hora (AWS)

| Instancia | GPU | On-demand (USD/h) | Spot (foto 2026-10-21, USD/h) | Estado |
|---|---|---|---|---|
| g4dn.xlarge | T4 16 GB | 0.526 | 0.2204 | EVIDENCIA |
| g5.xlarge | A10G 24 GB | 1.006 | 0.5006 | EVIDENCIA |
| g6.xlarge | L4 24 GB | 0.8048 | 0.105 (anormalmente bajo; varía por AZ) | EVIDENCIA |
| g6e.xlarge | L40S 48 GB | 1.861 | — | EVIDENCIA |
| SageMaker ml.g5.xlarge / ml.g6.xlarge | — | Con sobreprecio respecto a EC2 (no lo extraje; el archivo de la API es enorme) | — | **NO VERIFICADO** |

[Est] 10 h/mes de g6.xlarge on-demand = 8.05 USD; en spot, 1-4 USD. Para GPU ocasional, **EC2 Spot o RunPod** (§6.4) salen más baratos que SageMaker. La RTX 5080 de la PC (doc 06) cubre casi todo sin costo de nube.

---

## 3. Bases de datos y series de tiempo (AWS)

| Servicio | Precio | Unidad | Free tier / mínimo | Estado |
|---|---|---|---|---|
| DynamoDB on-demand, escrituras | 0.625 | USD por millón de WRU | — | EVIDENCIA-API (`AmazonDynamoDB`, 2026-09-11) |
| DynamoDB on-demand, lecturas | 0.125 | USD por millón de RRU | — | EVIDENCIA-API |
| DynamoDB almacenamiento | 0.25 | USD/GB-mes | **Primeros 25 GB-mes gratis** | EVIDENCIA-API |
| Timestream for LiveAnalytics | Ingesta 0.50 USD/GB; memoria 0.036 USD/GB-h; magnético 0.03 USD/GB-mes; consultas 0.518 USD/TCU-h | — | **Cerrado a clientes nuevos desde 2025-06-20.** Los clientes existentes siguen operando | EVIDENCIA (docs de AWS) + EVIDENCIA-API (precios) |
| Timestream for InfluxDB, db.influx.medium (Single-AZ) | 0.120/h ≈ **87.60 USD/mes** | Instancia más chica de la lista | Almacenamiento 3K IOPS: 0.10 USD/GB-mes con **mínimo de 20 GiB** → ≈ 89.6 USD/mes en total | EVIDENCIA-API (`AmazonTimestream`, 2026-09-11) + EVIDENCIA (mínimo de 20 GiB) |
| Timestream for InfluxDB, db.influx.large | 0.239 | USD/h | — | EVIDENCIA-API |

**Conclusión:** para pocas decenas de símbolos, la serie caliente cabe en memoria del proceso de tiempo real, más DynamoDB para el estado y las señales (centavos al mes) y Parquet en S3/R2 para el histórico. **InfluxDB administrado (~90 USD/mes) no se justifica.**

---

## 4. Observabilidad, seguridad y control de gasto (AWS)

| Servicio | Precio | Unidad | Free tier | Estado |
|---|---|---|---|---|
| CloudWatch Logs, ingesta Standard | 0.50 | USD/GB | 5 GB/mes always free (NO VERIFICADO en esta sesión) | EVIDENCIA-API (`AmazonCloudWatch`, 2026-10-07) |
| CloudWatch Logs, ingesta Infrequent Access | 0.25 | USD/GB | — | EVIDENCIA-API |
| CloudWatch Logs, almacenamiento | 0.03 | USD/GB-mes | — | EVIDENCIA-API |
| Logs Insights | 0.005 | USD/GB escaneado | — | EVIDENCIA-API |
| Métricas custom | 0.30 | USD/métrica-mes (primeras 10,000) | 10 métricas always free (NO VERIFICADO) | EVIDENCIA-API |
| Alarmas (resolución estándar) | 0.10 | USD/alarma-mes | 10 alarmas always free (NO VERIFICADO) | EVIDENCIA-API |
| API de CloudWatch | 0.01 | USD por 1,000 requests | — | EVIDENCIA-API |
| Secrets Manager | 0.40 USD/secreto-mes + 0.05 USD por 10,000 llamadas | — | Trial de 30 días (NO VERIFICADO) | EVIDENCIA-API (`AWSSecretsManager`) |
| SSM Parameter Store, Standard | Sin cargo | — | Solo cobran los parámetros Advanced: 0.05 USD/parámetro-mes y 0.05 USD por 10,000 llamadas (Advanced o de alto throughput) | EVIDENCIA-API (Advanced); Standard gratis = NO VERIFICADO directo (la API no lista SKU de cobro) |
| KMS, llave administrada por el cliente | 1.00 | USD/llave-mes (por versión) | Las llaves administradas por AWS no cobran renta (NO VERIFICADO) | EVIDENCIA-API (`awskms`, 2026-09-11) |
| KMS, requests simétricos | 0.03 | USD por 10,000 | **20,000 requests/mes gratis** | EVIDENCIA-API |
| AWS Budgets (monitoreo y alertas) | Gratis | — | La página no da un número de budgets gratis | EVIDENCIA |
| AWS Budgets, acciones automáticas | **Los primeros 2 budgets con acciones son gratis**; cada adicional cuesta 0.10 USD/día | — | — | EVIDENCIA |
| Budgets Reports | 0.01 | USD por reporte entregado | — | EVIDENCIA |
| Cost Anomaly Detection | Gratis (solo cobra el SNS que uses) | — | — | **NO VERIFICADO**: la página no muestra precio |
| Cost Explorer API | 0.01 | USD por request | — | EVIDENCIA-API |
| IPv4 pública (en uso o inactiva) | **0.005/h ≈ 3.65 USD/mes por IP** | — | — | EVIDENCIA-API (`AmazonVPC`, 2026-10-16) + EVIDENCIA |
| NAT Gateway | 0.045/h (≈ 32.85 USD/mes por AZ) + 0.045 USD/GB procesado | — | — | EVIDENCIA para la tarifa (página VPC con ejemplo en Ohio; la página de Network Firewall cita 0.045 para N. Virginia). El valor exacto de us-east-1 no salió en la API de VPC → mayormente verificado |
| VPC Gateway Endpoint (S3/DynamoDB) | Gratis | — | — | EVIDENCIA |
| VPC Interface Endpoint | 0.01 | USD/h por endpoint por AZ | — | EVIDENCIA-API |

### 4.1 Tableros y BI

| Servicio | Precio | Estado |
|---|---|---|
| Amazon Managed Grafana | Editor 9 USD/mes; Viewer 5 USD/mes; plugins Enterprise 45 USD/usuario | EVIDENCIA-API (`AmazonGrafana`) |
| QuickSight / Amazon Quick | Reader 3, Reader Pro 20, **Author 24**, Author Pro 40 USD/usuario-mes. **Cuota de 250 USD/mes por cuenta** si hay al menos 1 usuario Pro o se activa Q&A. SPICE: 0.38 USD/GB-mes (Enterprise) | EVIDENCIA + EVIDENCIA-API (`AmazonQuickSight`, 2026-10-21) |
| CloudFront, planes de tarifa fija | **Free: 0 USD/mes (1 M requests, 100 GB de transferencia, 5 GB de S3 incluidos, sin logs)**; Pro: 15 USD/mes (10 M requests, 50 TB) | EVIDENCIA |
| CloudFront always free (pago por uso) | 1 TB de salida + 10 M requests/mes | **NO VERIFICADO** (la página remite a /free y ahí no se lista) |

---

## 5. Búsqueda semántica y LLMs (AWS Bedrock)

### 5.1 Bedrock Knowledge Bases: cómo se cobra (EVIDENCIA, página de Bedrock)

| Modo | Concepto | Precio |
|---|---|---|
| **KB administrada** (nuevo) | Almacenamiento del índice | **5.00 USD por GB de datos crudos al mes** ⚠️ |
| KB administrada | Parsing y embeddings con modelos administrados | 0 |
| KB administrada | Retrieve estándar | 1.00 USD por 1,000 llamadas |
| KB administrada | Re-ranking administrado | 0 |
| KB administrada | Agentic Retrieval | 4.00 USD por 1,000 + 1.00 USD por 1,000 retrieves subyacentes |
| KB autogestionada (tu vector store) | KB en sí | Pagas el modelo de embeddings + el vector store; el texto de la página no menciona cargo propio de la KB (NO VERIFICADO si Retrieve cobra en este modo) |
| KB autogestionada | Structured data retrieval (text-to-SQL) | Por request; la página no da el precio |
| KB autogestionada | Rerank Cohere 3.5 | 2.00 USD por 1,000 queries |
| Parsing con Bedrock Data Automation | 0.010 USD/página (1,000 páginas = 10 USD) | — |

[Est] **Con 25 GB de documentos crudos, la KB administrada costaría ~125 USD/mes, y con 75 GB a los 3 años, ~375 USD/mes. No conviene.** Lo barato es la KB autogestionada sobre S3 Vectors, o mejor aún llamar directo a la API de S3 Vectors desde Lambda.

**Vector stores soportados por Bedrock KB** (EVIDENCIA, docs `knowledge-base-setup`): OpenSearch Serverless, OpenSearch Managed Clusters, **Amazon S3 Vectors**, Aurora PostgreSQL (pgvector), Neptune Analytics (GraphRAG), Pinecone, Redis Enterprise Cloud y MongoDB Atlas.
- **S3 Vectors:** los metadatos son filtrables por defecto (string, number, boolean), así que **sirve para filtrar por fecha de publicación** guardándola como número (epoch o yyyymmdd). Bedrock KB admite hasta 1 KB de metadata custom y 35 llaves por vector. Solo acepta embeddings float32, no binarios. **Hay que cuidar el límite de metadata** con chunking jerárquico.

### 5.2 Vector stores: precios

| Opción | Precio | Mínimo mensual | Estado |
|---|---|---|---|
| **Amazon S3 Vectors** (GA 2025-12-02, 14 regiones incluida us-east-1) | Almacenamiento 0.06 USD/GB-mes; PUT 0.20 USD/GB subido; 2.50 USD por millón de queries; datos procesados por query: 0.004 USD/TB (primeros 100K vectores), 0.002 (100K-10M), 0.0004 (>10M); datos devueltos 0.01 USD/GB (primeros ~500 KB por query gratis) | **0** | EVIDENCIA-API (`AmazonS3`) + EVIDENCIA (página S3) + EVIDENCIA (anuncio GA) |
| OpenSearch Serverless (clásico) | 0.24 USD/OCU-h; almacenamiento 0.02 USD/GB-mes | **Redundante: 2 OCU = 350.40 USD/mes. Dev/test: 1 OCU = 175.20 USD/mes** ⚠️ | EVIDENCIA-API (`AmazonES`, 2026-10-20) + EVIDENCIA |
| OpenSearch Serverless "NextGen" | 0.24 USD/OCU-h | "Sin mínimo de OCU" según la página | EVIDENCIA (es nuevo: valida cómo escala a 0 y cuánto tarda en arrancar) |
| Aurora PostgreSQL pgvector | Aurora Serverless v2 con escala a 0 ACU, o instancia db.t4g | Depende de la configuración; no lo extraje | **NO VERIFICADO** |
| Pinecone | Plan Starter gratis / Standard con mínimo mensual | — | **NO VERIFICADO** (no consulté su página) |

[Est] **S3 Vectors para este caso:** ~1.2 M de chunks (año 1), 1024 dims float32 (~4 KB) + ~3 KB de metadata/texto ≈ 7 KB por vector ≈ 8.4 GB → 0.50 USD/mes de almacenamiento, 1.68 USD una sola vez por subirlos, y queries de centavos. **Usar Titan v2 con 512 o 256 dims baja el almacenamiento a la mitad o a la cuarta parte.**

### 5.3 Embeddings en Bedrock (us-east-1)

| Modelo | On-demand | Batch | Estado |
|---|---|---|---|
| Titan Text Embeddings V2 | 0.02 USD/M tokens | 0.01 USD/M tokens | EVIDENCIA-API (`AmazonBedrock`, 2026-10-16) |
| Cohere Embed v3 (English / Multilingual) | 0.10 USD/M tokens | — | EVIDENCIA-API (`AmazonBedrockFoundationModels`, 2026-10-12) + EVIDENCIA (ejemplo en la página) |
| Cohere Embed v4 | 0.12 USD/M tokens | — | EVIDENCIA-API |

[Est] 600 M tokens (≈25 GB de documentos con ~10 % de texto útil) con Titan v2 batch ≈ **6 USD una sola vez**; con Cohere v4, ≈ 72 USD.

### 5.4 Claude en Bedrock (us-east-1, USD por millón de tokens)

"Regional" = endpoint de la región o CRIS geográfico (lleva +10 %). "Global" = inferencia cross-region global.

| Modelo | Input regional / global | Output regional / global | Batch input / output (global) | Estado |
|---|---|---|---|---|
| Claude Haiku 4.5 | 1.10 / 1.00 | 5.50 / 5.00 | 0.50 / 2.50 | EVIDENCIA-API |
| Claude Haiku 5.5 | 0.11 / 0.10 | 0.55 / 0.50 | No listado | EVIDENCIA-API ⚠️ (es 10 veces más barato que Haiku 4.5; confírmalo en la consola antes de usarlo como supuesto) |
| Claude Sonnet 4.5 / 4.6 | 3.30 / 3.00 | 16.50 / 15.00 | 1.50 / 7.50 | EVIDENCIA-API |
| Claude Sonnet 5 / 5.5 | 2.20 / 2.00 | 11.00 / 10.00 | No listado | EVIDENCIA-API |
| Claude Opus 5 | 5.50 / 5.00 | 27.50 / 25.00 | 2.50 / 12.50 | EVIDENCIA-API |

La página de Bedrock no mostró las tablas de Anthropic (cargan con JS). Los precios salen de la Price List API.

[Est] Resumir 2,000 documentos al mes (3K tokens de entrada y 300 de salida cada uno) con Haiku 4.5 batch global: 6 M × 0.50 + 0.6 M × 2.50 ≈ **4.50 USD/mes**.

---

## 6. Alternativas fuera de AWS

### 6.1 Almacenamiento de objetos

| Proveedor | Almacenamiento | Operaciones | Egress | Free tier | Estado |
|---|---|---|---|---|---|
| **Cloudflare R2 Standard** | 0.015 USD/GB-mes | Clase A 4.50 USD/M; clase B 0.36 USD/M | **Gratis** | 10 GB-mes, 1 M de clase A y 10 M de clase B al mes | EVIDENCIA |
| R2 Infrequent Access | 0.01 USD/GB-mes | A 9.00 / B 0.90 USD/M; recuperación 0.01 USD/GB | Gratis | Sin free tier; mínimo de 30 días | EVIDENCIA |
| Backblaze B2 | 6.95 USD/TB-mes (≈0.00695/GB) | Clases A, B y C gratis; clase D 0.004 USD por 10,000 (2,500 diarias gratis) | Gratis hasta 3x el almacenamiento promedio; después 0.01 USD/GB | Primeros 10 GB | EVIDENCIA |

### 6.2 Cómputo serverless de Cloudflare

| Concepto | Free | Paid | Estado |
|---|---|---|---|
| Mínimo mensual | 0 | 5 USD/mes por cuenta | EVIDENCIA |
| Requests | 100,000/día | 10 M/mes incluidos; después 0.30 USD/M | EVIDENCIA |
| CPU | 10 ms por invocación | 30 M de CPU-ms/mes incluidos; después 0.02 USD por M de CPU-ms | EVIDENCIA |
| Cron Triggers | Se cobran como requests + CPU. Una invocación cron puede usar hasta 15 min de CPU (Standard) | — | EVIDENCIA |

Ojo: con el límite de **10 ms de CPU del plan Free**, Workers sirve para disparar jobs, no para procesar Parquet.

### 6.3 Motores analíticos / capacidad siempre prendida

| Servicio | Precio | Estado |
|---|---|---|
| MotherDuck Lite (gratis) | 0 USD; 10 GB de almacenamiento; 10 h de compute "Pulse" al mes; después 0.60 USD/CU-h (mínimo de 1 CU-s por query); almacenamiento extra 0.04 USD/GB-mes; hasta 3 usuarios | EVIDENCIA |
| MotherDuck Business | **Mínimo de 250 USD/mes** + uso; instancias Standard 2.40 USD/h y Jumbo 4.80 USD/h (por segundo) | EVIDENCIA (la tabla Lite/Business de instancias grandes es ambigua) |
| **Microsoft Fabric F2** pay-as-you-go | 0.18 USD/CU-h × 2 CU = 0.36 USD/h ≈ **262.80 USD/mes** prendida 24x7 (se puede pausar) | EVIDENCIA (Azure Retail Prices API, eastus, meter "Power BI/Data Warehouse Capacity Usage CU" a 0.18) |
| Fabric F2 reservada | 938 USD por CU al año (1 o 3 años) → F2 ≈ **156.33 USD/mes** (~41 % menos) | EVIDENCIA (Azure Retail Prices API, meter "Fabric Capacity", Reservation) |
| Fabric OneLake | Hot 0.026; Cool 0.019; Cold 0.004 USD/GB-mes | EVIDENCIA (Azure Retail Prices API) |
| Google BigQuery on-demand | 6.25 USD/TiB escaneado; **1 TiB de consultas + 10 GiB de almacenamiento gratis al mes**; mínimo de 10 MB por tabla referenciada y por query; cobra bytes lógicos (sin comprimir) | EVIDENCIA vía resultados de búsqueda en cloud.google.com (la página no renderizó) |
| BigQuery almacenamiento lógico activo / long-term | 0.02 / 0.01 USD/GiB-mes | **NO VERIFICADO** (la página no cargó) |

**Contra capacidad siempre prendida:** Fabric F2 PAYG cuesta lo mismo que 21 t4g.small o ~6 años de S3 de este proyecto. Debajo de F64, los lectores de Power BI además necesitan licencia Pro (NO VERIFICADO en esta sesión). **No aplica a 1 usuario con presupuesto chico.**

### 6.4 GPU por hora

| Proveedor | RTX 4090 | A100 80 GB | H100 80 GB | Estado |
|---|---|---|---|---|
| RunPod Community / Secure | 0.34 / 0.89 USD/h | PCIe 1.19 / 1.79; SXM 1.39 / 1.79 | PCIe 1.99 / 2.89; SXM 2.69 / 3.99 | EVIDENCIA (los precios Community salen de los datos estructurados de la página) |
| RunPod Serverless | 1.10 USD/h | 2.72 | 4.79 | EVIDENCIA |
| RunPod network volume | 0.07 USD/GB-mes (<1 TB) | — | — | EVIDENCIA |
| Lambda (lambda.ai) 1x | No ofrece; A10 1.29, A6000 1.09 | A100 40 GB 1.99 (80 GB solo en 8x: 2.79/GPU) | PCIe 3.29; SXM 4.29; GH200 2.29 | EVIDENCIA |
| Vast.ai (marketplace, on-demand, 1 GPU) | Mínimo 0.15, mediana ~0.60 USD/h (57 ofertas) | A100 SXM4: mínimo 0.44, mediana ~0.82 (20 ofertas) | H100 SXM: mínimo 2.21, mediana ~3.91 (5 ofertas) | EVIDENCIA (API pública `console.vast.ai/api/v0/bundles`, foto del 2026-10-21; los precios fluctúan) |

### 6.5 Tableros gratis

| Servicio | Free tier | Estado |
|---|---|---|
| Grafana Cloud Free | 10K series activas de métricas, 50 GB de logs, 50 GB de traces, 50 GB de profiles, retención de 14 días, 3 usuarios. Pro: 19 USD/mes + uso | EVIDENCIA |
| Streamlit Community Cloud | **Solo 1 app privada a la vez** (desde repo privado; visores invitados con Google OAuth o link por email). La página no menciona límites de RAM ni de suspensión por inactividad | EVIDENCIA (límites de RAM y sleep: NO VERIFICADO) |

---

## 7. Free tier de AWS para cuentas nuevas (EVIDENCIA, aws.amazon.com/free)

- 100 USD de crédito al abrir la cuenta y hasta 100 USD más por explorar servicios (máximo 200 USD).
- **Plan Free:** la cuenta se cierra sola a los 6 meses o al acabarse los créditos, lo que pase primero, y solo da acceso a algunos servicios. **Plan Paid:** todos los servicios, con cobro por uso.
- "30+ servicios always free" con límites mensuales en ambos planes. Confirmados aquí: Lambda (1 M requests + 400K GB-s), DynamoDB (25 GB), EventBridge Scheduler (14 M), Step Functions (4,000 transiciones), KMS (20K requests), Glue Catalog (1 M objetos y 1 M requests) y egress (100 GB/mes).
- **Para este proyecto hay que usar el plan Paid** (S3 Vectors, Fargate y Bedrock podrían no estar en el Free), con Budgets y acciones desde el día 1.

---

## 8. Trampas de costo (lista de control)

| Trampa | Cuánto cuesta | Cómo evitarla |
|---|---|---|
| **NAT Gateway** | ~32.85 USD/mes por AZ + 0.045 USD/GB | No uses subredes privadas con NAT. Lambda fuera de VPC; Fargate/EC2 en subred pública con IP pública, o gateway endpoint de S3/DynamoDB (gratis) |
| **IPv4 pública** | 3.65 USD/mes por IP (también si está inactiva: EIP sin asociar) | Una sola VM con IP; libera las EIP; Fargate solo en horario de mercado; IPv6 donde se pueda |
| **OpenSearch Serverless** | 175-350 USD/mes de mínimo (clásico) | S3 Vectors. Si necesitas OpenSearch, prueba NextGen y mídelo |
| **Bedrock KB administrada** | 5 USD por GB crudo al mes | KB autogestionada con S3 Vectors, o tu propio pipeline |
| **CloudWatch Logs** | 0.50 USD/GB de ingesta (Lambda en DEBUG puede generar GBs) | Retención de 7-14 días, nivel INFO, clase Infrequent Access (0.25) para logs de jobs, no loguear payloads |
| **KMS** | 1 USD por llave-mes + requests; SSE-KMS sin Bucket Key genera 1 request por objeto | SSE-S3 (gratis) o Bucket Keys activadas; no crees llaves de más |
| **Glue crawlers** | 0.44 USD/DPU-h por corrida (posible mínimo de 10 min) | Partition projection o registrar las particiones por API/Iceberg |
| **Secrets Manager** | 0.40 USD por secreto-mes | SSM Parameter Store Standard (SecureString) |
| **Timestream InfluxDB** | ~90 USD/mes la instancia mínima | Estado en memoria + DynamoDB + Parquet |
| **QuickSight Pro / Q** | 250 USD/mes por cuenta | Si usas QuickSight, solo Author/Reader sin Q; mejor Grafana Cloud Free o Streamlit/Evidence propio |
| **Fabric / MotherDuck Business** | 156-263 / 250 USD/mes | No aplica a 1 usuario |
| **S3 Tables / Intelligent-Tiering con muchos objetos chicos** | Monitoreo por objeto (0.025 / 0.0025 USD por 1,000) | Compactar a archivos de 64-256 MB; particionar por mes, no por minuto |
| **Athena escaneando CSV o JSON** | 5 USD/TB, y sin particiones escanea todo | Parquet+zstd, particiones, `LIMIT` no reduce el escaneo; workgroup con límite de bytes por query |
| **Egress** | 0.09 USD/GB arriba de 100 GB/mes | Ver §8.1 |
| **EBS / snapshots huérfanos y AMIs viejas** | 0.08 + 0.05 USD/GB-mes (NO VERIFICADO para us-east-1) | Data Lifecycle Manager con retención; revisar cada mes |
| **Spot "baratísimo"** | g6.xlarge a 0.105 USD/h hoy, pero puede interrumpirse | Solo para jobs reanudables con checkpoints |

### 8.1 Transferencia S3 ↔ Cloudflare/PC y cómo minimizarla

- **Salir de S3 hacia internet (PC, R2, cualquier otra nube)** cuesta 0.09 USD/GB después de los primeros **100 GB/mes gratis** (agregados de toda la cuenta). **Entrar** a S3 es gratis. **Entrar a R2 es gratis y salir de R2 también.**
- AWS **no** forma parte de la Bandwidth Alliance de Cloudflare (NO VERIFICADO en esta sesión), así que copiar de S3 a R2 cuenta como egress normal.
- [Est] Migrar 150 GB de S3 a R2 una vez cuesta ≈ (150 − 100) × 0.09 = **4.50 USD**. Partirlo en dos meses lo deja en 0.
- **Cómo minimizarla:**
  1. **Calcular donde están los datos:** DuckDB en la VM/Lambda de us-east-1 y bajar a la PC solo resultados (MB, no GB).
  2. **Fuente de verdad del histórico en la PC + respaldo en R2/B2** (egress gratis para restaurar). Usar S3 solo para lo que consume la nube.
  3. **Escritura dual en la ingesta:** el job diario escribe a S3 (para Athena) y a R2 (para la PC) desde la misma memoria. Eso cuenta como egress de AWS, pero son pocos MB al día.
  4. **CloudFront plan Free** (100 GB/mes, 0 USD) para servir el dashboard estático; S3 → CloudFront no cobra transferencia de origen (NO VERIFICADO en esta sesión).
  5. Parquet+zstd y sincronizaciones incrementales (`rclone sync --checksum`, solo particiones nuevas).
  6. Gateway endpoint de S3 para que el tráfico VPC → S3 nunca pase por NAT.
  7. Alarma de Budgets sobre el usage type `DataTransfer-Out-Bytes`.

---

## 9. Estimación mensual por perfil [Est]

### 9.1 Supuestos comunes

| Supuesto | Arranque | 1 año | 3 años |
|---|---|---|---|
| Datos totales en el lake (diario 2 GB + minuto 5-15 GB + docs + crudos) | 20 GB | 60 GB | 150 GB |
| Documentos crudos (subconjunto) | 5 GB | 25 GB | 75 GB |
| Vectores (chunks de 500 tokens) | 0.1 M | 1.2 M | 3.5 M |
| Jobs batch diarios | ~10 jobs × 5 min × 2 GB | ~20 jobs | ~30 jobs |
| Tiempo real | 6.5 h × 21 días = 136.5 h/mes; 0.5 vCPU / 1 GB (3 años: 1 vCPU / 2 GB) | ← | ← |
| Consultas Athena | 50 GB escaneados/mes | 200 GB | 500 GB |
| Egress a PC | < 100 GB/mes (dentro de lo gratis) | ← | ← |
| **No incluye** | LLM (+4-15 USD/mes con Haiku batch), GPU (+1-10 USD/mes), datos de mercado pagados, impuestos | ← | ← |

### 9.2 Perfil 1 — AWS serverless puro

S3 + Athena + Glue Catalog + Lambda (batch) + EventBridge Scheduler + Step Functions + Fargate ARM solo en horario de mercado (tiempo real) + DynamoDB (estado) + dashboard estático en S3/CloudFront Free + Lambda Function URL + S3 Vectors.

| Concepto | Arranque | 1 año | 3 años |
|---|---|---|---|
| S3 Standard (0.023/GB) | 0.46 | 1.38 | 3.45 |
| S3 requests | 0.90 | 2.00 | 3.00 |
| Athena (5 USD/TB) | 0.25 | 1.00 | 2.50 |
| Glue Catalog | 0 | 0 | 0 |
| Lambda (300K / 540K / 800K GB-s; 400K gratis) | 0 | 2.33 | 6.67 |
| Fargate ARM en horario de mercado + IPv4 pública | 3.38 | 3.38 | 6.08 |
| Step Functions Standard + EventBridge Scheduler | 0.13 | 0.30 | 0.50 |
| DynamoDB on-demand | 0.25 | 0.75 | 1.50 |
| Dashboard (CloudFront Free + Lambda) | 0 | 0.50 | 1.00 |
| CloudWatch (logs con retención corta, pocas métricas) | 1.50 | 3.00 | 5.00 |
| SSM Parameter Store / SSE-S3 | 0 | 0 | 0 |
| S3 Vectors + embeddings Titan v2 batch (amortizado) | 0.10 | 0.75 | 2.00 |
| **Total aprox. USD/mes** | **≈ 7** | **≈ 15** | **≈ 32** |

Ventajas: costo casi proporcional al uso y casi nada prendido. Desventajas: el dashboard "en vivo" se complica (Streamlit no corre bien en Lambda), y hay arranques en frío. Si el dashboard es Streamlit en Fargate 24x7: +7.21 (0.25 vCPU / 0.5 GB ARM) + 3.65 (IPv4) ≈ +11 USD/mes, o +16-20 USD si va detrás de un ALB (precio del ALB NO VERIFICADO).

### 9.3 Perfil 2 — AWS con 1 VM chica

Una t4g (Graviton) en subred pública que corre cron, tiempo real, dashboard (Streamlit) y DuckDB. S3 como lake y respaldo. S3 Vectors (o pgvector/LanceDB en el disco de la VM).

| Concepto | Arranque (t4g.small) | 1 año (t4g.medium) | 3 años (t4g.medium + Savings Plan) |
|---|---|---|---|
| EC2 | 12.26 | 24.53 | ~17.2 (≈ −30 %, NO VERIFICADO) |
| EBS gp3 (30 / 60 / 100 GB × 0.08) | 2.40 | 4.80 | 8.00 |
| IPv4 pública | 3.65 | 3.65 | 3.65 |
| Snapshots (incrementales) | 0.50 | 1.50 | 3.00 |
| S3 (lake/respaldo + requests) | 0.80 | 2.40 | 4.50 |
| CloudWatch (agente mínimo, 2-3 alarmas) | 1.00 | 1.50 | 2.00 |
| S3 Vectors + embeddings | 0.10 | 0.75 | 2.00 |
| **Total aprox. USD/mes** | **≈ 21** | **≈ 39** | **≈ 40** (≈ 48 sin SP) |

Ventajas: costo predecible y con techo natural; Streamlit y websockets de tiempo real sin pelear con serverless; todo depurable por SSH/SSM. Desventajas: tú administras parches y respaldos; es un único punto de falla (mitigable con AMI + snapshot + arranque automático).

### 9.4 Perfil 3 — Híbrido R2 + VM

La misma VM t4g en us-east-1 (cerca de NY para el tiempo real), con el **lake y los respaldos en Cloudflare R2** (egress 0 hacia la PC). Vectores en LanceDB/pgvector dentro de la VM, o S3 Vectors. Cloudflare Workers Free solo como cron/alertas de respaldo.

| Concepto | Arranque | 1 año | 3 años |
|---|---|---|---|
| EC2 (igual que el perfil 2) | 12.26 | 24.53 | ~17.2 |
| EBS gp3 | 2.40 | 4.80 | 8.00 |
| IPv4 pública | 3.65 | 3.65 | 3.65 |
| Snapshots | 0.50 | 1.50 | 3.00 |
| R2 Standard (10 GB gratis; 0.015/GB) | 0.15 | 0.75 | 2.10 |
| R2 operaciones (arriba de 1 M A / 10 M B gratis) | 0 | 0.20 | 0.50 |
| Egress EC2 → R2 (escrituras diarias < 100 GB/mes) | 0 | 0 | 0 |
| CloudWatch mínimo | 0.50 | 1.00 | 1.50 |
| Vectores en la VM (disco ya incluido) | 0 | 0 | 0 |
| **Total aprox. USD/mes** | **≈ 20** | **≈ 36** | **≈ 36** (≈ 44 sin SP) |

Ventajas: **bajar a la PC y restaurar sale gratis**, y el respaldo queda fuera de AWS (otro proveedor, otra falla). Desventajas: pierdes Athena/Glue sobre el lake (DuckDB lee R2 vía API S3; R2 Data Catalog/R2 SQL existen, pero no los verifiqué), y tienes dos consolas y dos facturas. Si la VM viviera fuera de AWS (Hetzner, etc., ver doc 06), el total bajaría a ~8-15 USD/mes, a cambio de latencia hacia NY y sin IAM de AWS.

### 9.5 Lectura rápida

| Perfil | Arranque | 1 año | 3 años | Para quién |
|---|---|---|---|---|
| 1. Serverless puro | ~7 | ~15 | ~32 | Mínimo costo con dashboard estático; más ingeniería |
| 2. AWS + 1 VM | ~21 | ~39 | ~40-48 | Simplicidad operativa y dashboard en vivo |
| 3. R2 + VM | ~20 | ~36 | ~36-44 | Mucho movimiento de datos hacia la PC y respaldo multi-proveedor |

**Topes de gasto recomendados:** un budget mensual de 50 USD con alertas al 50/80/100 % (gratis); **un budget con acción** (de los 2 gratis) que al 120 % aplique una SCP/IAM deny sobre `ec2:RunInstances`, `bedrock:InvokeModel*` y `sagemaker:*`, y detenga las instancias etiquetadas; Cost Anomaly Detection con monitor por servicio; workgroup de Athena con límite de bytes por query; límites de concurrencia reservada en Lambda.

---

## 10. Fuentes (consultadas el 2026-10-21)

| # | Fuente | Qué se tomó | Estado |
|---|---|---|---|
| F1 | AWS Price List API, índice de regiones: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/index.json | Lista de offer codes | EVIDENCIA |
| F2 | `.../AmazonS3/current/us-east-1/index.json` (pub. 2026-10-15) | S3, Intelligent-Tiering, S3 Tables, S3 Vectors | EVIDENCIA-API |
| F3 | `.../AWSDataTransfer/current/us-east-1/index.json` (pub. 2026-09-16) | Egress 0.09/0.085/0.07/0.05 | EVIDENCIA-API |
| F4 | `.../AmazonAthena/...` (2026-09-11), `AWSGlue` (2026-10-12), `AWSLambda`, `AmazonStates` (2026-09-11), `AmazonECS` (2026-10-19), `AmazonDynamoDB` (2026-09-11), `AmazonTimestream` (2026-09-11), `AmazonGrafana` (2026-09-11), `AmazonQuickSight` (2026-10-21), `AmazonCloudWatch` (2026-10-07), `AWSSecretsManager` (2026-09-11), `AWSSystemsManager` (2026-10-08), `awskms` (2026-09-11), `AmazonVPC` (2026-10-16), `AmazonApiGateway` (2026-10-13), `AWSAppRunner` (2026-09-11), `AmazonES` (2026-10-20), `AmazonBedrock` (2026-10-16), `AmazonBedrockFoundationModels` (2026-10-12), `AmazonBedrockService` (2026-10-14), `AWSCostExplorer` (2026-09-11) | Ver tablas | EVIDENCIA-API |
| F5 | Mapa de precios EC2 on-demand: https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/US%20East%20(N.%20Virginia)/Linux/index.json (Last-Modified 2026-10-15) | t4g, g4dn, g5, g6, g6e | EVIDENCIA |
| F6 | Feed Spot: https://website.spot.ec2.aws.a2z.com/spot.js | Spot t4g y GPU (foto) | EVIDENCIA |
| F7 | https://aws.amazon.com/s3/pricing/ | 100 GB gratis de egress, S3 Tables, S3 Vectors (las tablas de Standard no cargaron) | EVIDENCIA parcial |
| F8 | https://aws.amazon.com/athena/pricing/ | 5 USD/TB, mínimo de 10 MB en federadas | EVIDENCIA |
| F9 | https://aws.amazon.com/glue/pricing/ | Free tier del Catalog; DPU-h | EVIDENCIA |
| F10 | https://aws.amazon.com/lambda/pricing/ | GB-s, free tier | EVIDENCIA |
| F11 | https://aws.amazon.com/fargate/pricing/ | vCPU/GB; Spot "hasta 70 %" (la tabla de Spot no cargó) | EVIDENCIA parcial |
| F12 | https://aws.amazon.com/eventbridge/pricing/ | Scheduler 1 USD/M, 14 M gratis | EVIDENCIA |
| F13 | https://aws.amazon.com/timestream/pricing/ | Mínimo de 20 GiB en InfluxDB (no trae precio de la medium) | EVIDENCIA parcial |
| F14 | https://docs.aws.amazon.com/timestream/latest/developerguide/AmazonTimestreamForLiveAnalytics-availability-change.html | Cierre a clientes nuevos (2025-06-20) | EVIDENCIA (vía búsqueda) |
| F15 | https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/ | 2 budgets con acciones gratis; 0.10 USD/día | EVIDENCIA |
| F16 | https://aws.amazon.com/bedrock/pricing/ | KB administrada 5 USD/GB, Retrieve, BDA 0.01 USD/página (tablas de Anthropic no cargaron) | EVIDENCIA parcial |
| F17 | https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-setup.html | Vector stores soportados; metadata filtrable en S3 Vectors | EVIDENCIA |
| F18 | https://aws.amazon.com/about-aws/whats-new/2025/12/amazon-s3-vectors-generally-available/ | GA de S3 Vectors (2025-12-02), 14 regiones | EVIDENCIA (vía búsqueda) |
| F19 | https://aws.amazon.com/opensearch-service/pricing/ | Mínimos de OCU, NextGen | EVIDENCIA |
| F20 | https://aws.amazon.com/vpc/pricing/ y https://aws.amazon.com/network-firewall/pricing/ | NAT 0.045/h + 0.045/GB; IPv4 0.005/h; gateway endpoint gratis | EVIDENCIA |
| F21 | https://aws.amazon.com/free/ | Créditos de 100+100 USD, plan Free de 6 meses | EVIDENCIA |
| F22 | https://aws.amazon.com/apprunner/pricing/ | 0.064 vCPU-h, 0.007 GB-h, sin aviso de cierre | EVIDENCIA |
| F23 | https://aws.amazon.com/cloudfront/pricing/ | Planes de tarifa fija (Free 0 USD, Pro 15 USD) | EVIDENCIA |
| F24 | https://aws.amazon.com/quicksight/pricing/ | Author 24, Reader 3, Pro 40/20, cuota de 250 USD | EVIDENCIA |
| F25 | https://aws.amazon.com/ebs/pricing/ | gp3 0.08 (ejemplo sin región) | NO VERIFICADO para us-east-1 |
| F26 | https://aws.amazon.com/aws-cost-management/aws-cost-anomaly-detection/ | Sin precio visible | NO VERIFICADO |
| F27 | https://developers.cloudflare.com/r2/pricing/ | R2 | EVIDENCIA |
| F28 | https://developers.cloudflare.com/workers/platform/pricing/ | Workers/Cron | EVIDENCIA |
| F29 | https://www.backblaze.com/cloud-storage/pricing | B2 | EVIDENCIA |
| F30 | https://motherduck.com/product/pricing/ | MotherDuck | EVIDENCIA |
| F31 | Azure Retail Prices API: https://prices.azure.com/api/retail/prices (serviceName 'Microsoft Fabric', eastus). La página https://azure.microsoft.com/en-us/pricing/details/microsoft-fabric/ mostraba "$-" | Fabric CU 0.18 USD/h, reserva 938 USD/CU-año, OneLake | EVIDENCIA (API oficial) |
| F32 | https://cloud.google.com/bigquery/pricing (no renderizó; datos tomados de los resultados de búsqueda en cloud.google.com) | 6.25 USD/TiB, 1 TiB y 10 GiB gratis | EVIDENCIA indirecta |
| F33 | https://www.runpod.io/pricing | RunPod | EVIDENCIA |
| F34 | https://lambda.ai/pricing | Lambda | EVIDENCIA |
| F35 | https://console.vast.ai/api/v0/bundles/ (API pública; la página https://vast.ai/pricing no mostró precios) | Vast.ai, foto | EVIDENCIA (marketplace, volátil) |
| F36 | https://grafana.com/pricing/ | Grafana Cloud Free/Pro | EVIDENCIA |
| F37 | https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app | 1 app privada | EVIDENCIA |

### Pendientes de verificar

1. Precio exacto de **Fargate Spot** en us-east-1.
2. **EBS gp3 y snapshots** en us-east-1 (se asumió 0.08 y 0.05).
3. **CloudFront always-free** (1 TB / 10 M) y los límites always-free de CloudWatch (10 métricas, 10 alarmas, 5 GB de logs).
4. Si **Bedrock KB autogestionada** cobra el Retrieve (1 USD/1,000) o solo la administrada.
5. **Claude Haiku 5.5** a 0.10/0.50 USD por M de tokens: el precio parece anómalo; confirmarlo en la consola de Bedrock.
6. Free trial de **t4g.small** en 2026 y descuento real de un Compute Savings Plan de 1 año para t4g.
7. Precios de **Aurora Serverless v2 (pgvector)** y **Pinecone** si se descarta S3 Vectors.
8. Si **Cost Anomaly Detection** sigue gratis y viene activado por defecto.
