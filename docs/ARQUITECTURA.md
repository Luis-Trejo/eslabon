# Arquitectura — radar-mercados

> Versión 1 · 2026-10-21 · Fase 0 (en papel; nada construido todavía). Las versiones de librerías se verificaron contra
> PyPI/GitHub el 2026-10-21 ([`investigacion/04`](investigacion/04-estado-del-arte-y-librerias.md) §6) y los costos de
> infraestructura en [`investigacion/06`](investigacion/06-infra-costos.md).

## 1. Principios

1. **Local primero, nube solo donde paga.** Kike tiene una máquina sobrada (RTX 5080, 32 GB). El histórico diario de
   todo EE.UU. por 20 años ocupa 1-2 GB y el de 1 minuto por 5 años ~20-40 GB en Parquet zstd [Est, investigacion/06].
   No hace falta un clúster ni un warehouse en la nube: **DuckDB + Parquet en disco local**, con respaldo barato en
   object storage.
2. **El riesgo va antes que el modelo.** El gestor de riesgo es un componente propio, con pruebas, que existe antes que
   cualquier estrategia. Ninguna orden llega al broker sin pasar por él (regla dura #3).
3. **Paridad backtest ↔ vivo.** Una estrategia es una función `datos_hasta(t) → pesos_objetivo(t)`. El mismo código
   corre en el backtest, en paper y (con OK de Kike) en real. Lo único que cambia es el adaptador de ejecución.
4. **Point-in-time en todo.** Precios crudos + acciones corporativas (el ajuste se calcula, versionado); fundamentales,
   documentos y señales con `published_at` e `ingested_at`; universo con deslistadas; as-of joins.
5. **Inmutable y reproducible.** Bronze no se toca nunca. Cada backtest guarda el snapshot de datos, el commit de código,
   los parámetros y los costos. Si no se puede reproducir, no cuenta (regla dura #5).
6. **Todo intento se registra.** Las corridas fallidas también van a MLflow: sin el número de pruebas no hay Deflated
   Sharpe ni PBO.
7. **Simple hasta que duela.** Task Scheduler antes que Dagster; un loop diario antes que un motor event-driven. Se sube
   de nivel con un criterio explícito, no por gusto.

## 2. Vista general

```
                         ┌──────────────────────── FUENTES ────────────────────────┐
                         │ Precios: Tiingo/Alpaca (gratis) → Massive/EODHD (pago)  │
                         │ Conocimiento: EDGAR, Form 4, 8-K, OpenFIGI, GDELT, ...  │
                         │ Macro: FRED/ALFRED · Tipo de cambio: Banxico (FIX)      │
                         └───────────────┬─────────────────────────────────────────┘
                                         │ conectores (cliente HTTP inyectado, límites, reintentos)
                                         ▼
 ┌───────────────────────────── LAKEHOUSE LOCAL (lake/) ─────────────────────────────┐
 │ BRONZE  crudo tal cual llegó, inmutable, particionado por fuente/fecha de ingesta  │
 │   │      + manifiesto (hash, filas, bytes, corrida)                 ──► respaldo R2/B2
 │   ▼                                                                                │
 │ SILVER  tipado y normalizado: security master, barras crudas, acciones corporativas│
 │   │      calendarios, kn_* (filings, insiders, eventos), fx_fix                    │
 │   ▼                                                                                │
 │ GOLD    precios ajustados (versionados), universos point-in-time, features,        │
 │          etiquetas, señales del conocimiento                                       │
 │ Catálogo: DuckDB (1.5.x) · formato: Parquet zstd · snapshots: DuckLake (a validar) │
 └───────────────┬───────────────────────────────────────────────┬────────────────────┘
                 ▼                                               ▼
 ┌──────── LABORATORIO ────────┐                   ┌────────── OPERACIÓN DIARIA ──────────┐
 │ Polars + DuckDB              │                   │ estrategia(t) → pesos objetivo       │
 │ motor vectorizado propio     │                   │        ▼                             │
 │  (+ vectorbt OSS / bt)       │                   │ GESTOR DE RIESGO (pre-trade, kill sw)│
 │ validación: walk-forward,    │                   │        ▼                             │
 │  purged CV, CPCV, DSR, PBO   │                   │ OMS: pesos → órdenes (lotes, mínimos)│
 │ LightGBM / sklearn / skfolio │                   │        ▼                             │
 │ MLflow local (cada corrida)  │                   │ adaptador: Sim | Alpaca paper |      │
 └──────────────┬───────────────┘                   │            IBKR paper | (real: 🔒)   │
                │ estrategia aprobada               └──────────┬───────────────────────────┘
                └──────────────────────────────────────────────►│
                                                                ▼
                                   ┌──────────── OBSERVABILIDAD ────────────┐
                                   │ ops.* en DuckDB (corridas, órdenes,    │
                                   │ fills, PnL, riesgo, calidad de datos)  │
                                   │ Streamlit · alertas Telegram/ntfy      │
                                   │ estado.json → HUD de JARVIS            │
                                   │ libro fiscal (MXN con FIX del DOF)     │
                                   └────────────────────────────────────────┘
```

## 3. Stack elegido

| Capa | Elección | Por qué | Alternativa / criterio para cambiar |
|---|---|---|---|
| Lenguaje | Python 3.12 (ya instalado) | Ecosistema; Kike lo domina | — |
| Entorno | `.venv` por proyecto (`python -m venv`); **`uv` cuando Kike lo instale** (instalación de usuario, pendiente) | Sin instalaciones globales | — |
| Formato | **Parquet + zstd** (pyarrow 26) | Columnar, estándar, lo lee todo | — |
| Motor SQL / catálogo | **DuckDB 1.5.x** (fijado; 2.0.0 salió el 2026-10-21) | Embebido, rapidísimo en una máquina, `ASOF JOIN` nativo | Pasar a 2.x después de 1-2 parches |
| Tablas con snapshots | **DuckLake** (extensión de DuckDB) para silver/gold — **a validar en fase 1** | Time travel: un backtest apunta a un snapshot id → reproducible | Si el spike falla: Parquet particionado Hive + manifiesto con hash por versión. Iceberg/Delta = sobreingeniería para un usuario |
| DataFrames | **Polars 2.x** (fijar mayor) + pandas 3 solo para interoperar | Rápido, lazy, buen `join_asof` | — |
| Calendarios | `exchange_calendars` (XNYS, XKRX, XHKG, XSHG; modela la pausa de mediodía de HK) | Feriados, medias jornadas, sesiones | `pandas_market_calendars` |
| Investigación / backtest | **Motor vectorizado propio sobre Polars** para pesos diarios + **vectorbt OSS 1.2** / **bt 1.4** como contraste | Nuestro caso es rebalanceo diario/semanal: un motor propio de ~500 líneas da control total de costos y paridad con vivo | NautilusTrader (LGPL, event-driven) solo si algún día hay intradía |
| Validación | Módulo propio `validacion/`: walk-forward, purged K-fold con embargo, CPCV (o el de skfolio), Deflated Sharpe, PBO; `arch` para SPA/StepM y bootstrap | mlfinlab ahora es propietaria; son ~300 líneas bien probadas | — |
| Modelos | LightGBM 4.7, scikit-learn 1.9, statsmodels, skfolio | Tabular; la CPU basta | PyTorch 2.14 (índice `cu130`, la RTX 5080 es `sm_120`) solo para NLP local |
| Experimentos | **MLflow 3.x local** (SQLite + artefactos en disco) | Registro de corridas, parámetros, métricas, artefactos | — |
| Orquestación | **Task Scheduler de Windows** + scripts idempotentes (fase 1) → **Dagster** (fase 2, assets particionados por fecha) | Empezar simple; Dagster da linaje y particiones, natural para un Data Architect | Prefect (elegir uno solo) |
| Ejecución | `alpaca-py` 0.44 (paper) · `ib_async` 2.1 + IB Gateway + IBC (paper IBKR) | Librerías mantenidas (ib_insync está archivado) | — |
| Tableros | **Streamlit** sobre DuckDB | Python directo, local | Grafana OSS (en Docker) si se necesita alertado más fino |
| Alertas | Bot de **Telegram** (gratis) o **ntfy** | Gratis, al celular | Pushover (4.99 USD pago único) |
| Respaldo | **Cloudflare R2** (0.015 USD/GB-mes, egress gratis) o **Backblaze B2** (6.95 USD/TB-mes) | 50-200 GB ≈ < 3 USD/mes | — |
| Calidad de código | ruff, pytest (+ hypothesis para el gestor de riesgo), detect-secrets en pre-commit | — | — |

## 4. Lakehouse

### 4.1 Estructura en disco (fuera de git)

```
lake/
  bronze/<fuente>/<dataset>/ingest_date=AAAA-MM-DD/<archivo original o .parquet>
  bronze/_manifest.parquet             # fuente, dataset, ruta, hash sha256, filas, bytes, run_id
  silver/  gold/                       # tablas DuckLake (o Parquet Hive si el spike falla)
  catalog.duckdb                       # catálogo / vistas
mlruns/                                # MLflow
```

### 4.2 Modelo de datos (núcleo)

| Capa | Tabla | Llave / notas |
|---|---|---|
| silver | `security_master` | `security_id` interno estable; ticker ↔ CIK ↔ FIGI ↔ ISIN ↔ código KRX/HKEX con `valid_from/valid_to`. **Un ticker no es una empresa** (se reciclan). Atributo **`listado_en_sic`** con fecha de verificación: define el régimen fiscal (10 % definitivo vs acumulable) |
| silver | `bars_1d_raw`, `bars_1m_raw` | (`security_id`, `ts_utc`, `session`) · OHLCV **crudo** · `source` · `exchange_tz` |
| silver | `corporate_actions` | splits, dividendos, spin-offs, cambios de símbolo, deslistados; `ex_date`, `published_at` |
| silver | `calendar_sessions` | por bolsa: apertura, cierre, pausa, sesión (regular/extendida/nocturna desde dic-2026) |
| silver | `fx_fix` | tipo de cambio FIX de Banxico por día (para el libro fiscal) |
| silver | `kn_*`, `entity_map` | capa de conocimiento ([`CONOCIMIENTO.md`](CONOCIMIENTO.md) §5) |
| gold | `bars_1d_adj` | ajuste calculado desde crudo + acciones corporativas, con `adj_version` |
| gold | `universe_pit` | quién era elegible cada día (liquidez, precio mínimo, membresía histórica), **incluye deslistadas** |
| gold | `features`, `labels`, `signals` | con `available_at`; las etiquetas con su horizonte (para purga/embargo) |
| ops | `ingest_runs`, `dq_results`, `orders`, `fills`, `positions`, `pnl_daily`, `risk_events`, `tax_lots` | observabilidad y auditoría |

### 4.3 Reglas de calidad (se corren en cada ingesta; fallan ruidoso)

- Sin duplicados por llave; sin barras en días sin sesión; OHLC coherente (L ≤ O,C ≤ H; volumen ≥ 0).
- Saltos de precio > 40 % sin acción corporativa que los explique → alerta.
- **Doble fuente:** el cierre ajustado de la fuente A contra la B; discrepancia > 0.5 % → se marca y se investiga.
- Todo `available_at >= published_at`; ninguna feature usa datos con `available_at > t`.
- Sesión explícita: por defecto se usa la **sesión regular 09:30-16:00 ET**; la sesión nocturna (desde el 6-dic-2026)
  se guarda aparte y no se mezcla en la barra diaria.

## 5. Laboratorio y backtesting honesto

- **Unidad de trabajo:** un *experimento* = hipótesis pre-registrada (`research/preregistro/*.md`) + configuración +
  snapshot de datos + commit. Cada corrida (incluidas las que fallan) va a MLflow con `trial_group` para contar pruebas.
- **Validación:** walk-forward con ventana expandible; purged K-fold con embargo ≥ horizonte de la etiqueta; CPCV para
  obtener la distribución del Sharpe; un **holdout final intocable** (últimos 12 meses) que se mira **una sola vez**
  por estrategia antes de pasar a paper.
- **Costos desde el primer backtest:** comisión real del broker (incluyendo mínimos por orden, que con capital chico
  pesan muchísimo), spread estimado por liquidez, deslizamiento proporcional a la volatilidad y al tamaño contra el
  volumen, impuestos de transacción donde existan (Corea 0.20 % a la venta, HK 0.1 % por lado), costo de cambio
  MXN→USD.
- **Sin look-ahead:** las decisiones en `t` usan datos con `available_at <= t` y se ejecutan en `t+1` (apertura o VWAP
  supuesto), nunca al cierre que generó la señal.
- **Sin supervivencia:** universo de `universe_pit` con deslistadas. Mientras se use la etapa 0 de datos (sin
  deslistadas), los resultados se etiquetan **"optimista – con sesgo de supervivencia"** y no cuentan para pasar de fase.
- **Métricas de reporte** (siempre netas): CAGR, volatilidad, Sharpe, Sortino, max drawdown y duración, rotación, costo
  total pagado, Deflated Sharpe, PBO, comparación contra benchmark (SPY y 60/40) y correlación con él.
- **Alarma de sobreajuste:** Sharpe de backtest > 1.5 en diario → se revisa por fuga de datos antes de creerle.

## 6. Capa de conocimiento (integración)

Detalle en [`CONOCIMIENTO.md`](CONOCIMIENTO.md). En la arquitectura:

- Los **conectores** de conocimiento son iguales a los de precios: bronze inmutable → silver `kn_*` → gold `signals`.
- La **resolución de entidades** (`entity_map`) comparte llave con `security_master`: una sola identidad por emisor.
- Las señales del conocimiento entran al laboratorio como **features con `available_at`**, igual que cualquier otra; no
  tienen camino privilegiado a ejecución.
- **Vectores** (LanceDB embebido) solo para búsqueda y consulta de agentes; reconstruibles desde bronze.
- **LLMs**: solo clasifican/extraen; el texto externo va marcado como dato (patrón de Praxia); cada puntaje guarda
  `model_version` y `model_cutoff`.

## 7. Gestor de riesgo (antes que cualquier modelo)

Componente propio `riesgo/`, sin dependencias de las estrategias. Recibe **pesos objetivo** y el estado de la cuenta, y
devuelve órdenes **aprobadas, recortadas o rechazadas**, con el motivo registrado en `ops.risk_events`.

| Control | Valor inicial propuesto (paper y primer real) | Comportamiento |
|---|---|---|
| **Kill switch** | Archivo `KILL` en la carpeta de estado **o** variable `RADAR_KILL=1` **o** comando desde Telegram | Cancela órdenes abiertas, no envía nada nuevo; solo Kike lo quita |
| Pérdida diaria máxima | 2 % del capital | Al tocarla: cancela todo, no opera el resto del día, alerta |
| Pérdida acumulada máxima (drawdown) | 10 % desde el máximo | Apaga la estrategia hasta revisión de Kike |
| Pérdida total del experimento real | 15 % del capital asignado | Apaga todo; fin del experimento real |
| Tamaño máximo por posición | 20 % del capital (ETFs) / 5 % (acciones individuales) | Recorta |
| Exposición bruta máxima | 100 % (sin apalancamiento, sin cortos, sin margen) | Recorta |
| Órdenes por día | máx. 20 | Rechaza el excedente |
| Collar de precio | órdenes límite a ± 1 % del último precio; nada a mercado fuera de horario | Rechaza |
| Datos viejos | si el último dato tiene > 1 sesión de antigüedad o la calidad falló | No opera ese día |
| Instrumentos | lista blanca (sin apalancados 2x/3x, sin opciones, sin 0DTE, sin OTC, sin valores restringidos) | Rechaza |
| Horario | solo en sesión regular de la bolsa del instrumento | Rechaza |

Se prueba con pruebas unitarias **y** de propiedades (hypothesis: "ninguna secuencia de órdenes viola los topes"), más
un **simulacro de kill switch** obligatorio antes de paper y antes de real.

## 8. Ejecución y el candado de dinero real

- **OMS:** convierte pesos objetivo en órdenes respetando lotes (HK tiene lote por acción), mínimos por orden, fracciones
  (Alpaca sí; IBKR por TWS API no) y redondeos; prefiere órdenes límite.
- **Adaptadores** con una interfaz común `Broker` (`cuenta()`, `posiciones()`, `enviar()`, `cancelar()`, `fills()`):

| Adaptador | Para qué | Notas |
|---|---|---|
| `SimBroker` | Backtest y ensayo | Usa el mismo modelo de costos del laboratorio |
| `AlpacaPaper` | **Paper principal de fase 3** | Gratis, sin fondear, para cualquier país; datos IEX (bastan: las señales salen de nuestro EOD) |
| `IbkrPaper` | Paper con KRX/HK y costos reales de IBKR | Requiere abrir y **fondear** una cuenta real (decisión de Kike); IB Gateway + IBC (reinicio diario, 2FA semanal) |
| `*Live` | Dinero real | 🔒 ver candado |

**El candado (regla dura #1), en código:**
1. Los adaptadores reales **no se construyen** en fases 1-3. Cuando existan, viven en un módulo aparte.
2. Para activarlos hacen falta **las tres**: `RADAR_LIVE=1` (variable que solo pone Kike en su sesión), un id de cuenta
   que esté en la lista blanca, y una **confirmación interactiva** en consola con el resumen de lo que se va a hacer.
3. Verificación positiva de paper: en IBKR, las cuentas paper empiezan con `DU` y el gateway paper escucha en otro
   puerto que el real; en Alpaca, el host `paper-api`. Si la cuenta o el host no son de paper y el candado no está
   abierto, el proceso **aborta antes de conectarse**.
4. Ningún agente (incluido este) pone `RADAR_LIVE`. Cada sesión de real empieza con OK explícito de Kike en el momento.

## 9. Credenciales y seguridad

- Solo variables de entorno, con nombres fijos: `RADAR_ALPACA_KEY_ID`, `RADAR_ALPACA_SECRET`, `RADAR_TIINGO_TOKEN`,
  `RADAR_MASSIVE_KEY`, `RADAR_EODHD_TOKEN`, `RADAR_BANXICO_TOKEN`, `RADAR_OPENFIGI_KEY`, `RADAR_TELEGRAM_TOKEN`,
  `RADAR_SEC_USER_AGENT`, etc. Kike las define como variables de usuario de Windows.
- Un `config.py` las lee y falla claro si faltan (`SinCredenciales`, como en Praxia). **Nunca** se imprimen: el logger
  tiene un filtro que redacta cualquier valor de variable `RADAR_*`.
- `.gitignore` ya excluye `.env*`, llaves, `data/`, `lake/`, `mlruns/`. Pre-commit con **detect-secrets**.
- Texto externo nunca se ejecuta ni se interpreta como instrucción.

## 10. Observabilidad y HUD de JARVIS

- Todo proceso escribe a `ops.*`: corridas de ingesta, resultados de calidad, señales, decisiones del gestor de riesgo,
  órdenes, fills, posiciones, PnL diario y drift contra el backtest.
- **Streamlit** local: estado de datos, curva de paper vs backtest, eventos de riesgo, costos acumulados.
- **Alertas** (Telegram/ntfy): falla de ingesta, falla de calidad, evento de riesgo, kill switch, orden rechazada,
  desconexión del broker.
- **`estado.json`** (o endpoint local de solo lectura) con lo esencial para pintarlo en el **HUD de JARVIS**: última
  ingesta, salud, PnL del día y acumulado, exposición, último evento de riesgo, estado del kill switch.

## 11. Libro fiscal (informativo)

Detalle e implicaciones en [`INVESTIGACION-MERCADOS.md`](INVESTIGACION-MERCADOS.md) §6 y
[`investigacion/05`](investigacion/05-impuestos-regulacion-mx.md). El sistema guarda, por cada operación real: fecha y
hora, instrumento (ISIN), cantidad, precio, comisiones e impuestos de transacción, moneda, **tipo de cambio FIX de
Banxico publicado en el DOF**, si el instrumento **estaba listado en el SIC** ese día, y por cada dividendo la
retención en origen y el país. Con eso calcula el **costo promedio por emisora** (actualizado por INPC) y la ganancia
en MXN, separada por régimen (SIC → 10 % definitivo, art. 129 LISR y criterio 37/ISR/N; no SIC → acumulable), para que
el contador la revise. No sustituye al contador.

**Consecuencia de diseño:** el universo de dinero real **prefiere instrumentos listados en el SIC** (régimen más
simple y barato). Corea y HK directos (casi nada está en el SIC) cargan además el posible pago provisional del 20 % del
art. 126 por venta: con rotación de días-semanas eso es una fricción de flujo enorme, a validar con el contador antes de
la fase 5.

## 12. Dónde corre

| Fase | Dónde | Costo |
|---|---|---|
| 1-2 (datos, laboratorio) | PC de Kike (Task Scheduler) | 0 |
| 3 (paper) | PC de Kike si está prendida a la hora del job diario (la estrategia es diaria, basta una corrida por día después del cierre y otra antes de la apertura); si no, **VPS chico en Virginia** (Lightsail o DigitalOcean 2 GB ≈ 12 USD/mes) | 0-12 USD/mes |
| Respaldo | R2 o B2 | < 3 USD/mes |
| Datos de pago | Solo con OK de Kike (ver `PLAN.md`) | 0 → ~49 USD/mes |

Oracle Always Free (Ashburn) es tentador pero reclama instancias ociosas (< 20 % de uso por 7 días), justo el perfil de
un bot diario: no se recomienda.

## 13. Estructura del repo (propuesta para fase 1)

```
radar-mercados/
  docs/                    # fuente de verdad (este documento y compañía)
  src/radar/
    config.py              # variables de entorno, SinCredenciales, filtro de redacción
    conectores/            # precios, conocimiento, fx (cliente HTTP inyectado)
    lake/                  # bronze→silver→gold, calidad, security master, calendarios
    conocimiento/          # kn_*, entity_map, NLP
    validacion/            # walk-forward, purged CV, CPCV, DSR, PBO
    backtest/              # motor vectorizado, modelo de costos
    estrategias/           # datos_hasta(t) → pesos(t)
    riesgo/                # gestor de riesgo + kill switch (se construye ANTES que estrategias)
    ejecucion/             # OMS + adaptadores (Sim, AlpacaPaper, IbkrPaper)
    ops/                   # métricas, alertas, estado.json, libro fiscal
  research/preregistro/    # hipótesis antes de los datos
  notebooks/               # exploración (nunca producción)
  tests/
  PROGRESS.md
```
