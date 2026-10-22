# Arquitectura en nube — análisis y opciones

> Versión 1 (borrador para decisión de Kike) · 2026-10-22 · Reemplaza el enfoque "local primero" de
> [`ARQUITECTURA.md`](ARQUITECTURA.md). De aquel se conservan los principios: point-in-time, inmutabilidad, paridad
> backtest↔vivo, riesgo antes que modelo y candado de dinero real. Cambia **dónde** corre todo.
>
> Insumos: [`FUNCIONAL.md`](FUNCIONAL.md) (qué hace el sistema), [`REVISION-INDEPENDIENTE.md`](REVISION-INDEPENDIENTE.md)
> (red team con Fable), [`investigacion/13-precios-nube.md`](investigacion/13-precios-nube.md) (precios verificados con
> la AWS Price List API, oct-2026), [`investigacion/08`](investigacion/08-referencias-y-lecciones.md) (arquitecturas de
> referencia).
>
> **Supuestos pendientes de confirmar con Kike:** tope de 50 USD/mes, dashboard consultable desde el celular, Terraform
> como IaC, cuenta de AWS nueva y aislada.

## 1. Por qué nube (medido el 2026-10-21)

- Disco C: **32.5 GB libres de ~1.86 TB (98 % lleno)**. RAM: 7.7 GB libres de 31 GB con el uso normal de Kike.
- El archivo de Taiwán ya vive **solo** en ese disco, sin respaldo.
- Kike quiere ver los movimientos en línea desde cualquier lado y rentar GPU por hora cuando haga falta.

## 2. Requisitos

### 2.1 Funcionales (de `FUNCIONAL.md`)

| Flujo | Cuándo | Qué necesita |
|---|---|---|
| Ingesta de mercado (A) | Diario, después del cierre | Minutos de cómputo; escribe crudo y curado |
| Ingesta de conocimiento | Varias veces al día (EDGAR, Taiwán, noticias) | Llamadas educadas a APIs; guardar crudo con fecha |
| Laboratorio / backtests | Bajo demanda (rueda semanal) | Ráfagas de CPU (y rara vez GPU); lecturas grandes del histórico |
| Decisión y riesgo (A) | 1 vez al día | Segundos |
| Camino caliente (B) | 6.5 h por sesión; decisiones a las 9:35, 15:30, 15:45 ET | Proceso vivo en horario de mercado, estado en baja latencia (ms) |
| Dashboard | Cuando Kike quiera, desde el celular | Panel en vivo (segundos) + histórico (consultas) |
| Búsqueda en el conocimiento | Bajo demanda (Kike o un agente) | "¿Qué se sabía de X el día T?", con filtro por fecha de publicación |

### 2.2 No funcionales

| Atributo | Meta |
|---|---|
| **Costo** | Arranque ≤ 20 USD/mes; tope duro de 50 USD/mes con acción automática |
| **Escalabilidad** | De ~200 a ~2,000 tickers y de 1 a 3 mercados **sin rediseñar**; solo subir capacidad |
| **Reproducibilidad** | Cada backtest apunta a una versión fija de los datos (time travel) |
| **Point-in-time** | Doble fecha en todo; nada se sobrescribe |
| **Latencia** | A: minutos. B: segundos (no milisegundos). Dashboard en vivo: 5-15 s |
| **Seguridad** | Cuenta aislada, mínimo privilegio, secretos fuera del código, llaves de dinero real fuera de la nube hasta la fase 4 |
| **Portabilidad** | Formatos abiertos (Parquet/Iceberg), contenedores; nada gestionado de nicho (Amazon FinSpace se apagó el 7-oct-2026) |
| **Operación** | Una persona; nada que haya que cuidar a diario |

### 2.3 Volumen estimado (de `investigacion/13` §9.1)

| | Arranque | 1 año | 3 años |
|---|---|---|---|
| Datos totales en el lake | 20 GB | 60 GB | 150 GB |
| Documentos crudos | 5 GB | 25 GB | 75 GB |
| Vectores (fragmentos de ~500 tokens) | 0.1 M | 1.2 M | 3.5 M |
| Escaneo de consultas (Athena) al mes | 50 GB | 200 GB | 500 GB |

**Lectura de arquitecto:** es un volumen **chico**. 150 GB en 3 años no justifica un warehouse ni un clúster; justifica
object storage barato + motores que leen Parquet directo. Lo que sí pide diseño es la **concurrencia** (varios
procesos escribiendo) y el **camino caliente** de B.

## 3. ¿Medallion sí o no? (la pregunta de Kike)

**Sí, pero ligero y con propósito, no como dogma.**

| Capa | Qué guarda | Qué nos da **a nosotros** (no en teoría) | Se puede omitir? |
|---|---|---|---|
| **Bronze** (crudo) | Lo que llegó, tal cual, con hash y fecha de ingesta | Los proveedores **reescriben la historia** (precios ajustados hacia atrás, XBRL re-expresado, noticias corregidas). Sin crudo no se puede reconstruir "qué sabíamos el día X" ni re-procesar al corregir un bug sin volver a bajar (y hay fuentes que ya no se pueden volver a bajar: Taiwán) | **No** |
| **Silver** (curado) | Tipado, deduplicado, doble fecha, llaves estables (`security_id`, `entity_id`) | Una sola versión correcta, consultable, con **snapshots** para que un backtest sea reproducible | No |
| **Gold** (servido) | Features, señales, universos point-in-time, agregados del dashboard | Velocidad y costo: el dashboard y los backtests leen tablas chicas precalculadas en vez de escanear todo | Se puede empezar mínimo y crecer |

**Lo que medallion NO resuelve:** el tiempo real. Es un patrón de lotes. Por eso la arquitectura tiene **dos
caminos** (lo que en la industria se ve como kdb+: memoria para el día en curso + histórico particionado en disco):

```
  CAMINO FRÍO (lotes, barato, reproducible)            CAMINO CALIENTE (sesión, rápido, efímero)
  bronze → silver → gold   en object storage           estado del día en DynamoDB
  minutos u horas de latencia                          milisegundos de lectura
  fuente de verdad                                     al cierre se vuelca a bronze (y deja de ser verdad)
```

**Conclusión:** medallion ligero para el histórico + DynamoDB para lo vivo. Lo que no hace falta: una base de series de
tiempo dedicada (Timestream for InfluxDB cuesta ~90 USD/mes mínimo; Timestream LiveAnalytics ya no acepta clientes
nuevos desde el 20-jun-2025).

## 4. Las tres opciones

### 4.1 Opción 1 — AWS serverless (recomendada)

```
                     EventBridge Scheduler (cron por flujo, zona America/New_York)
                                   │
                           Step Functions (orquesta, reintenta, registra)
            ┌──────────────────────┼─────────────────────────────┐
            ▼                      ▼                             ▼
   Lambda conectores        Lambda / Fargate Spot           Fargate (solo 9:15-16:15 ET)
   (contenedor común)       transformaciones con            camino caliente B:
   Alpaca, Tiingo, EDGAR,   DuckDB/Polars                   Alpaca REST/WebSocket IEX,
   Taiwán, noticias                │                         riesgo, órdenes paper
            │                      ▼                             │
            ▼              S3 Tables (Iceberg) silver/gold       ▼
   S3 bronze (versionado,   + Glue Data Catalog            DynamoDB: posiciones, último
   inmutable, Parquet/       │        │                     precio, estado de riesgo,
   JSON crudo + manifiesto)  │        │                     kill switch, bitácora del día
            │                ▼        ▼                          │
            │             Athena   DuckDB (lab, Lambda,          │
            │                      Fargate Spot, PC)             │
            ▼                                                    ▼
   Conocimiento: Lambda extrae eventos (Bedrock Haiku batch) → kn_* (Iceberg)
                 embeddings Titan v2 batch → S3 Vectors (metadata published_at)
                                   │
   Dashboard: S3 + CloudFront (sitio estático) ← Lambda URL / HTTP API ← DynamoDB (vivo) + gold (histórico)
   Alertas: SNS → Lambda → Telegram.   Control de gasto: Budgets + acción, Anomaly Detection.
```

| Componente | Servicio | Por qué | Costo verificado (us-east-1) |
|---|---|---|---|
| Bronze | **S3** Standard, versionado, Object Lock en modo governance | Inmutable por política, no por disciplina | 0.023 USD/GB-mes |
| Silver/Gold | **S3 Tables (Iceberg administrado)** + Glue Data Catalog | Snapshots = time travel para backtests reproducibles; compactación administrada; lo leen Athena, DuckDB, Spark y pyiceberg (formato abierto) | 0.0265 USD/GB-mes + 0.025 USD por 1,000 objetos monitoreados |
| Cómputo por lotes | **Lambda** (imagen de contenedor) | Paga por segundo; 400K GB-s gratis al mes | Arranque ≈ 0 |
| Cómputo pesado | **Fargate Spot** o EC2 Spot por horas | CPCV/LightGBM sin máquina prendida | Por uso |
| Orquestación | **EventBridge Scheduler + Step Functions** | Cron con zona horaria, reintentos y trazas sin servidor | Centavos |
| Camino caliente | **Fargate** solo en horario de mercado | Proceso vivo 6.5 h/día, no 24 h | ≈ 3.4 USD/mes con IPv4 |
| Estado vivo | **DynamoDB** on-demand | ms de latencia, cobra por petición; resuelve que DuckDB solo admite un escritor | 25 GB gratis; ≈ 0.25-1.5 USD/mes |
| Consultas | **Athena** + DuckDB | Athena para el dashboard y lo ad hoc; DuckDB para el laboratorio (gratis, rapidísimo) | 5 USD/TB escaneado (con workgroup y tope por consulta) |
| Búsqueda semántica | **S3 Vectors** con metadata `published_at` | GA desde dic-2025, sin mínimo mensual, filtra por fecha (point-in-time) | 0.06 USD/GB-mes |
| Extracción con LLM | **Bedrock** (Haiku en batch) o API de Anthropic | Solo clasifica y extrae; el texto externo va marcado como dato | 4-15 USD/mes estimado |
| Dashboard | **S3 + CloudFront** (estático) + Lambda Function URL / HTTP API | Funciona en el celular; panel en vivo con consultas cada 5-15 s a DynamoDB | Plan gratis de CloudFront |
| Secretos | **SSM Parameter Store** (SecureString) | Gratis frente a 0.40 USD/secreto en Secrets Manager | 0 |
| GPU | EC2 g6.xlarge Spot (≈ 0.1-0.8 USD/h) o RunPod 4090 (0.34 USD/h) | Por hora, apagada el resto del tiempo | < 10 USD/año previsto |

**Costo (de `investigacion/13`):** ≈ **7 USD/mes al arranque, 15 al año, 32 a los 3 años**, más LLM (4-15) y GPU
ocasional.

**Ventajas:** casi nada prendido; escala por configuración (más Lambdas en paralelo con el `Map` de Step Functions, más
memoria, AWS Batch si el laboratorio crece); seguridad fina con IAM; Kike domina AWS.

**Riesgos y mitigación:**
- **Más ingeniería al inicio** (IaC, permisos, empaquetado) → una sola imagen de contenedor para todo el código (corre
  igual en Lambda, Fargate y la PC) y Terraform desde el día 1.
- **Escritura en Iceberg desde Python:** S3 Tables + pyiceberg/DuckDB hay que probarlo → **spike de 1-2 días** antes
  de comprometerse; plan B: Parquet particionado + Glue con partition projection y un manifiesto propio.
- **Arranque en frío y límite de 15 min de Lambda** → lo largo va a Fargate Spot.

### 4.2 Opción 2 — AWS con una máquina chica

Una EC2 t4g (Graviton) en subred pública corre todo: cron, camino caliente, Streamlit y DuckDB. S3 como lake y respaldo.

- **Costo:** ≈ 21 USD/mes al arranque (t4g.small), 39 al año (t4g.medium), 40-48 a los 3 años.
- **Ventajas:** lo más simple de operar y depurar (SSH/SSM), Streamlit y WebSockets sin pelear con serverless.
- **Riesgos:** un solo punto de falla; hay que parchar; **escala hacia arriba, no hacia afuera** (llegado un punto, hay
  que rediseñar); paga 24 h aunque trabaje 2.

### 4.3 Opción 3 — Híbrido Cloudflare R2 + máquina chica (la de Fable)

La misma VM, pero con el lake en R2 (egress gratis).

- **Costo:** ≈ 20 USD/mes al arranque, 36 al año, 36-44 a los 3 años.
- **Ventajas:** bajar datos a la PC y restaurar sale gratis; respaldo en otro proveedor.
- **Riesgos:** se pierden Athena, Glue, IAM unificado y S3 Vectors sobre el lake; dos consolas y dos facturas; mismo
  techo de escalabilidad que la opción 2.

### 4.4 Comparación

| Criterio | 1. Serverless | 2. AWS + VM | 3. R2 + VM |
|---|---|---|---|
| Costo arranque / 1 año / 3 años (USD/mes) | **~7 / 15 / 32** | ~21 / 39 / 40-48 | ~20 / 36 / 36-44 |
| Escalabilidad sin rediseño | **Alta** | Media (hacia arriba) | Media (hacia arriba) |
| Reproducibilidad (time travel) | **Iceberg nativo** | DuckLake/manifiesto propio | DuckLake/manifiesto propio |
| Camino caliente (B) | Fargate en horario | En la VM | En la VM |
| Dashboard en el celular | Estático + API (más trabajo inicial) | Streamlit (rápido de hacer) | Streamlit |
| Esfuerzo inicial | **Alto** | Bajo | Bajo |
| Operación diaria | **Casi nula** | Parches, disco, respaldos | Igual que 2 |
| Encaja con un arquitecto AWS | **Sí** | Sí | Parcial |
| Portabilidad | Alta (contenedor + Iceberg) | Alta | Alta |

## 5. Recomendación

**Opción 1 (AWS serverless), construida por etapas para no pagar el esfuerzo de golpe:**

1. **Etapa 0 (semana 1):** cuenta aislada, Terraform, Budgets con acción, bucket bronze versionado, y **migrar el
   archivador de Taiwán a Lambda + EventBridge**. Esto resuelve el respaldo y sirve como primer pipeline real de punta
   a punta (rebanada −1 de la revisión independiente).
2. **Etapa 1:** spike de S3 Tables (escritura con pyiceberg/DuckDB, time travel, costo real de objetos) → decisión
   escrita Iceberg vs Parquet + manifiesto. Ingesta diaria de ETFs y holdings de ETFs (universo point-in-time).
3. **Etapa 2:** laboratorio en DuckDB (desde la PC leyendo S3, o Fargate Spot) + gestor de riesgo + primera rueda (A).
4. **Etapa 3:** dashboard estático + DynamoDB + Fargate en horario de mercado, **solo si B sobrevive a su backtest**.
5. **Etapa 4:** conocimiento: EDGAR, extracción con Haiku en batch, S3 Vectors.

**Si Kike prefiere arrancar más rápido y pagar un poco más:** opción 2, con la regla de que todo el código va en el
mismo contenedor y los datos en S3/Iceberg, para migrar a la opción 1 sin reescribir.

## 6. Control de gasto (desde el primer día)

| Control | Cómo | Costo |
|---|---|---|
| Presupuesto mensual | AWS Budgets 50 USD, alertas al 50/80/100 % por correo y Telegram | Gratis |
| Freno automático | Budget con acción al 120 %: política IAM que niega `ec2:RunInstances`, `ecs:RunTask`, `bedrock:InvokeModel*`, `sagemaker:*` y detiene lo etiquetado `radar` | Gratis (2 incluidas) |
| Anomalías | Cost Anomaly Detection por servicio | Gratis [NV si sigue sin costo] |
| Consultas | Workgroup de Athena con tope de bytes por consulta | — |
| Lambda | Concurrencia reservada baja | — |
| Logs | CloudWatch con retención de 7-14 días, nivel INFO | Evita la trampa de 0.50 USD/GB |
| Trampas evitadas | Sin NAT Gateway (Lambda fuera de VPC, gateway endpoints), sin OpenSearch Serverless, sin KB administrada de Bedrock (5 USD/GB), sin QuickSight Pro, sin IPv4 sobrantes | — |
| Etiquetas | `proyecto=radar`, `flujo=...` en todo; reporte de costos por flujo | — |

## 7. Seguridad

- **Cuenta AWS nueva** dentro de una Organization: el freno de gasto y los permisos no tocan nada más de Kike.
- Root con MFA y sin llaves; acceso diario por IAM Identity Center; despliegues por GitHub Actions con OIDC (sin
  llaves de larga duración).
- Llaves de Alpaca **paper** en SSM Parameter Store; las de **real** no existen en la nube hasta la fase 4, y cuando
  existan van en otra ruta con una política que exige el candado (`RADAR_LIVE` + confirmación de Kike).
- Bronze con versionado + Object Lock (governance): ni un bug ni un agente pueden borrar historia.
- Todo texto externo (noticias, páginas, PDFs) es dato: se marca antes de pasarlo a un LLM (ya apareció texto oculto
  con instrucciones en la página de un ETF).
- El agente de desarrollo trabaja con permisos de solo lectura sobre producción, salvo despliegues por pipeline.

## 8. Cómo escala

| Si crece… | Se hace… | Sin rediseño |
|---|---|---|
| Tickers (200 → 2,000) | Más particiones y `Map` en paralelo en Step Functions | Sí |
| Mercados (EE.UU. → Corea, HK) | Mismos pipelines con otro calendario y zona horaria | Sí |
| Backtests pesados | Fargate Spot / AWS Batch; GPU Spot por hora | Sí |
| Documentos (5 → 75 GB) | S3 Vectors y extracción en batch escalan solos | Sí |
| Intradía con más símbolos | Fargate más grande; WebSocket SIP si se paga | Sí |
| Ticks reales (no previsto) | Kinesis + almacén de series de tiempo | Aquí sí habría rediseño del camino caliente |

## 9. Decisiones propuestas (estilo ADR)

| # | Decisión | Alternativas descartadas | Por qué |
|---|---|---|---|
| ADR-01 | Nube AWS, us-east-1 | Local, Azure Fabric, GCP | Disco y RAM medidos; Fabric cobra capacidad prendida (F2: 156-263 USD/mes); Kike domina AWS; cercanía a NY |
| ADR-02 | Medallion ligero + camino caliente separado | Medallion de 3 capas por dogma; base de series de tiempo | Bronze es obligatorio por point-in-time; el tiempo real no es batch |
| ADR-03 | Iceberg en S3 Tables para silver/gold (**sujeto a spike**) | DuckLake, Delta, Parquet suelto | Time travel nativo, formato abierto, multi-motor; DuckLake necesita catálogo con un solo escritor |
| ADR-04 | DynamoDB para el estado vivo y la bitácora operativa | SQLite en una VM, Timestream | ms, por petición, sin servidor, multi-escritor |
| ADR-05 | S3 Vectors + recuperación propia | KB administrada de Bedrock, OpenSearch Serverless | Sin mínimo mensual; filtro por `published_at`; las otras cuestan 125-350 USD/mes |
| ADR-06 | Un solo contenedor para todo el código | Código distinto por servicio | Paridad PC/Lambda/Fargate; migrar entre opciones sin reescribir |
| ADR-07 | Terraform + GitHub Actions con OIDC | Consola a mano, CDK | Reproducible y auditable [pendiente confirmar con Kike] |
| ADR-08 | Cuenta aislada con Budgets y acción de freno | Cuenta existente | Tope duro sin riesgo para otros proyectos |

## 10. Pendientes antes de construir

1. **Kike:** confirmar los 4 supuestos (tope, dashboard, Terraform, cuenta nueva) y elegir opción.
2. **Spike S3 Tables:** escritura con pyiceberg/DuckDB, time travel, costo por objetos con nuestras particiones.
3. **Verificar:** que la KB autogestionada de Bedrock no cobre el `Retrieve`; el precio de Haiku 5.5 en Bedrock
   (aparece 10× más barato que Haiku 4.5: confirmar en consola); el costo de Cognito o la alternativa de acceso al
   dashboard; Fargate Spot.
4. Aplicar después los cambios de método de la revisión independiente (tesis falsable, presupuesto de hipótesis, universo
   point-in-time mecánico, tope por tema): no dependen de la nube, pero sí de que Kike los apruebe.
