# 08 — Arquitecturas de referencia, estudios y lecciones de quienes ya lo intentaron

- **Fecha de corte:** 2026-10-21
- **Pregunta de Kike:** "¿No hay alguna arquitectura de referencia, estudio o paper? Muchas empresas lo han intentado cuando programar era más difícil. Hay que ver qué aprendieron."
- **Convención de etiquetas** (la misma de los docs 01-07):
  - **[EVIDENCIA]**: paper revisado por pares o working paper serio, dato primario (regulador, reporte anual del fondo, docs o repos oficiales).
  - **[MARKETING]**: afirmación de un vendedor o del propio producto, o un backtest sin protocolo out-of-sample.
  - **[NO VERIFICADO]**: viene de fuente secundaria, de memoria, o no pude abrir la primaria.
- Los números `[n]` remiten a las fuentes del final. Todo lo que dice "opinión" es síntesis mía, no cita.

---

## TL;DR

1. **El backtest casi no predice el resultado real.** Con 888 algoritmos de Quantopian, el Sharpe in-sample explica alrededor del 2% del Sharpe out-of-sample (R² < 0.025), y entre más backtests corre el autor, más grande es la brecha [1][2]. Quantopian cerró su fondo en 2020 porque llevaba "al menos dos años" sin dar resultados [3][4].
2. **Los "fondos de IA" no le ganan al índice de forma sostenida.** AIEQ (el primer ETF "AI-powered", 2017) lleva +100.2% contra +199.7% del S&P 500 desde su lanzamiento [5]. Sentient cerró su fondo de IA en menos de dos años [6]. LIVR (comité de inversión hecho con GPT/Claude/Gemini) va 7.52% contra 11.26% del S&P en su primer periodo reportado [7]. Lo único con un track record decente es Numerai, que es un meta-modelo market-neutral con miles de modelos y capital institucional, o sea lo contrario de un bot individual [8][9].
3. **López de Prado (2018)** resume en 10 errores por qué fracasan los fondos de ML. Seis de esos diez son problemas de **datos y evaluación**, no de modelo [10].
4. **Las referencias serias se parecen mucho entre sí:** (a) almacén columnar, inmutable o versionado, en archivos u object storage, en vez de una BD transaccional (Qlib, ArcticDB, HDB de kdb+, Iceberg/Parquet en AWS) [11][12][13][14][15]; (b) el mismo código de estrategia en backtest y en vivo, alimentado por eventos (LEAN, NautilusTrader) [16][17]; (c) una capa caliente en memoria **solo** cuando hay decisiones intradía (RDB de kdb+) [13].
5. **Para un solo usuario con horizonte de días:** Parquet/DuckDB (o ArcticDB sobre LMDB/S3) más un motor de backtest con paridad hacia vivo alcanzan de sobra. kdb+, FinSpace (AWS lo apagó el 2026-10-07 [18]) y un medallion completo al estilo Databricks son sobreingeniería para este caso (opinión basada en [11]–[18]).

---

## A) Lecciones de quienes lo intentaron

### A.1 Quantopian: "All That Glitters Is Not Gold" (2016) y el cierre (2020)

**El paper** [1][2] — Wiecki, Campbell, Lent y Stauth, marzo de 2016 (SSRN; versión en IEEE DSAA 2016).

| Dato | Valor | Tipo |
|---|---|---|
| Muestra | 888 algoritmos de usuarios, cada uno con al menos 6 meses out-of-sample (OOS), ya sin duplicados ni outliers | [EVIDENCIA] |
| Periodos | In-sample (IS) de 2010 a la fecha de despliegue (ene-jun 2015). OOS de jun 2015 a feb 2016 | [EVIDENCIA] (vía resumen de CXO [2]) |
| Sharpe IS → Sharpe OOS | R² < 0.025 según el abstract; Wiecki da R² = 0.02 en su blog | [EVIDENCIA] |
| Otras métricas | Casi todas tienen R² de 0.01 a 0.02. Retorno anual IS: correlación ligeramente **negativa** con el OOS. Information ratio, alfa y Calmar: sin poder predictivo | [EVIDENCIA] [2] |
| Lo que sí persiste | Volatilidad (R² 0.67) y max drawdown (R² 0.34). **El riesgo se puede predecir; el retorno, no** | [EVIDENCIA] [2] |
| Número de backtests | "Significant evidence": entre más backtests corrió el autor, más grande la brecha IS/OOS. Es la señal directa de sobreajuste | [EVIDENCIA] |
| Mejor predictor simple | El Sharpe del **último año** IS (mejor que el Sharpe de todo el periodo IS) | [EVIDENCIA] |
| ML sobre features de comportamiento del backtest | R² = 0.17 en hold-out. Portafolio top-10 elegido por ML: Sharpe OOS de 1.8, contra 0.7 si se eligen por Sharpe IS | [EVIDENCIA], con advertencias: OOS de solo 8 meses en un mercado alcista de baja volatilidad y más snooping al probar varios modelos ML [2] |

**El cierre:**
- 2016: Steven Cohen (Point72) comprometió hasta US$250M para asignar a algoritmos de la comunidad [4]. [EVIDENCIA periodística]
- Febrero de 2020: Quantopian cerró su estrategia market-neutral y devolvió el dinero. Fawcett dijo que el modelo "hadn't been yielding results" durante al menos dos años [3][4]. [EVIDENCIA periodística]
- Octubre-noviembre de 2020: cerró la plataforma comunitaria (los usuarios tenían hasta el 14-nov-2020 para bajar su trabajo) y los fundadores se fueron a Robinhood. Fawcett llamó al crowdsourcing de alfa un "moonshot" [3][4]. No hubo una causa oficial única. **[NO VERIFICADO]:** la tesis de que "el alfa crowdsourced no funcionó" es la lectura de la prensa y de la comunidad (el propio paper de 2016 la respalda), no una declaración formal de la empresa.
- Herencia útil: zipline, pyfolio y alphalens quedaron como OSS, mantenidos por la comunidad ("-reloaded") [24].

**Lección:** con miles de usuarios corriendo backtests sobre los mismos datos, algunos van a salir espectaculares por puro azar. Un solo usuario que corre cientos de variantes cae en el mismo problema, solo que a menor escala.

### A.2 López de Prado: "The 10 Reasons Most Machine Learning Funds Fail" (JPM 2018) [10]

Verifiqué la tabla (Exhibit 1) en el PDF del paper (versión del 27-ene-2018, *Journal of Portfolio Management*, número especial en honor a Stephen Ross). [EVIDENCIA]

| # | Categoría | Error (pitfall) | Solución propuesta | Qué significa para nosotros |
|---|---|---|---|---|
| 1 | Epistemológico | **Paradigma de Sísifo**: cada quant construye solo la estrategia completa | **Meta-strategy paradigm**: una "fábrica" con etapas especializadas (datos, features, backtest, despliegue) | Aunque seas uno solo, separa el pipeline en etapas con contratos claros entre ellas |
| 2 | Epistemológico | **Investigar a punta de backtests** (repetir datos → ML → backtest hasta que se vea bonito) | **Feature importance**: investigar qué variables importan *antes* de backtestear. "Backtesting is not a research tool" | El backtest se corre al final, no en el ciclo de exploración |
| 3 | Procesamiento de datos | **Muestreo cronológico** (barras de tiempo) | **Volume clock**: barras de volumen o de dólares | Relevante si algún día bajamos a intradía. Para datos diarios, menor |
| 4 | Procesamiento de datos | **Diferenciación entera** (retornos estacionarios que pierden la memoria) | **Diferenciación fraccional** | Opcional, para probar como feature |
| 5 | Clasificación | **Etiquetas de horizonte fijo** | **Triple barrera** | Etiquetar con stop, target y tiempo, ajustados a la volatilidad |
| 6 | Clasificación | **Aprender lado y tamaño al mismo tiempo** | **Meta-labeling** | Un modelo primario (o una regla) decide el lado y el ML solo decide si entra y con cuánto |
| 7 | Clasificación | **Ponderar muestras no-IID** (etiquetas traslapadas) | Ponderación por unicidad; sequential bootstrapping | Importa con horizontes de varios días |
| 8 | Evaluación | **Fuga en cross-validation** | **Purging y embargo** | Obligatorio en nuestro validador |
| 9 | Evaluación | **Walk-forward como única prueba** (un solo camino histórico) | **Combinatorial Purged CV (CPCV)**: una distribución de Sharpes en vez de un solo número | Reportar una distribución, no un número |
| 10 | Evaluación | **Sobreajuste del backtest** | Backtest sobre datos sintéticos; **Deflated Sharpe Ratio** | Registrar **cuántos** experimentos se corrieron (sin eso no se puede deflactar) |

- **La versión "7 Reasons"** (SSRN, anterior a la de JPM) [25] lista: Sísifo, diferenciación entera, muestreo ineficiente, etiquetado incorrecto, ponderación no-IID, fuga en CV y sobreajuste del backtest. La versión de 10 agrega "research through backtesting", "learning side and size" y "walk-forward backtesting". [EVIDENCIA vía Quantpedia]
- **Papers complementarios:** Bailey, Borwein, López de Prado y Zhu, "Pseudo-Mathematics and Financial Charlatanism" (Notices AMS, 2014) y "The Probability of Backtest Overfitting" (J. Computational Finance 20(4), 2017). Demuestran que basta probar pocas configuraciones para obtener un Sharpe alto por azar, y proponen el PBO con CSCV y la **longitud mínima de backtest** según el número de pruebas [26]. **[NO VERIFICADO]:** el ejemplo "con 5 años de datos diarios no deberías probar más de ~45 configuraciones independientes" lo cito de memoria del paper de Notices AMS.

### A.3 Fondos y productos "IA": desempeño real

| Producto | Qué es | Resultado verificable | Tipo |
|---|---|---|---|
| **AIEQ** (Amplify, antes ETF Managers; modelo de EquBot sobre IBM Watson) | Primer ETF "AI-powered", lanzado el 17-oct-2017. De 30 a 70 acciones, comisión de 0.75% | Desde su lanzamiento: **+100.2% contra ~+199.7% del S&P 500** (artículo del 26-ago-2026 [5]). Le ganó al índice en su primer año (+11.81%, oct-2018) y en un tramo de 2020 [27]. 2026 YTD: 11.90% contra 12.68% del S&P [5]. Promedio anual desde el inicio de ~9.5% contra ~10.9% de SPY [28] | [EVIDENCIA] (datos de mercado). Comparar a la misma fecha en Morningstar antes de citarlo formalmente |
| **Sentient Technologies** | Fondo market-neutral con algoritmos evolutivos y ML; menos de US$100M | +4% en 2017, plano en 2018. **Liquidado en sep-2018**, con menos de dos años de vida. La empresa se disolvió en 2019 [6] | [EVIDENCIA periodística] (Bloomberg). Disolución: [NO VERIFICADO] (solo Wikipedia) |
| **LIVR** (Intelligent Livermore, Intelligent Alpha) | ETF cuyo "comité de inversión" está formado por GPT, Claude y Gemini. Lanzado el 17-sep-2024 | Del 17-sep-2024 al 30-jun-2025: **NAV +7.52% contra +11.26% del S&P 500** (reporte anual del fondo [7]). No encontré datos de 2026 | [EVIDENCIA] (reporte regulatorio TSR) |
| **Otros ETFs "AI"** (AMOM de Qraft, AIVL de WisdomTree, AINT/AIUP de Finq) | Factores o momentum "mejorados con IA" | 2026 YTD a ago-2026: AMOM 19.84% (le gana al S&P por más de 7 pp), AINT 19.68%, AIUP 11.59%, AIVL 8.20%, S&P 12.68%. **QRFT (Qraft) fue liquidado** [5] | [EVIDENCIA] (un solo año, muestra corta y con sesgo de supervivencia entre productos) |
| **Numerai** (Numerai One) | Torneo de ciencia de datos. Los participantes mandan predicciones sobre features ofuscadas y apuestan NMR. Solo las predicciones con stake entran al **Meta Model**, ponderado por stake, y el fondo opera con él [29] | **2024: +25.45% neto, Sharpe 2.75, un solo mes negativo** (fee 1/20) [8]. 2023: alrededor de −17% [9]. 2022: alrededor de +20% [9]. 2025: ~+6% neto a agosto, contra 7% del índice Aurum de quant market-neutral [9]. AUM de ~US$60M a US$450M en tres años; JPMorgan AM comprometió capacidad de hasta US$500M (ago-2025) [8] | 2024: [EVIDENCIA] (dato del propio fondo, auditable para inversionistas pero publicado por ellos). 2022-2023 y 2025: [EVIDENCIA periodística]. **2025 completo: no encontrado** |
| **WorldQuant BRAIN** | Plataforma web donde "consultores" externos simulan y mandan alfas y cobran según su calidad. Más de 650 consultores en 12 países al relanzarse en 2022 [30] | No hay desempeño público atribuible a BRAIN | [MARKETING]/descriptivo |
| **Kavout** (K Score) | Puntaje ML del 1 al 9 sobre fundamentales, técnicos y datos alternativos | Solo backtests propios: "Top Picks" con CAGR de 18.83% contra 12.79% del S&P (2012-abr 2019) [31]. Sin fondo público ni auditoría | **[MARKETING]** |

**Qué funciona en Numerai y qué no se puede copiar:** (1) un ensamble de miles de modelos independientes (diversificación de errores); (2) "skin in the game" (stake) para filtrar modelos; (3) neutralización market-neutral y de factores, que hace el fondo, no el participante; (4) evaluación **solo en vivo**, con rondas que se resuelven en 4 a 12 semanas [29]. Aun así tuvo un año de −17%. Para nosotros, lo transferible es la evaluación forward en vivo y la diversificación de señales, no la escala.

**Evidencia académica sobre estrategias con LLM:**
- **FINSABER** (Li, Kim, Cucuringu, Ma, arXiv 2505.07078, KDD 2026): con 20 años (2000-2024), más de 100 símbolos y control de sesgos de supervivencia, look-ahead y snooping, "previously reported LLM advantages deteriorate significantly". Los LLMs resultan demasiado conservadores en mercados alcistas y demasiado agresivos en bajistas [32]. [EVIDENCIA]
- **Memorización / look-ahead:** GPT-4o recuerda niveles exactos del S&P 500 en fechas específicas [33]. Gao, Jiang y Yan (2025) muestran que la memorización "substantially amplifies" la capacidad predictiva aparente de los pronósticos con LLM [34]. [EVIDENCIA, preprints]

### A.4 Minoristas: bots, day trading, copy trading y reguladores

| Estudio | Hallazgo | Tipo |
|---|---|---|
| **ESMA** (intervención de producto, 23-mar-2018) | Los análisis de reguladores nacionales en varias jurisdicciones de la UE muestran que **74-89% de las cuentas minoristas de CFDs pierden dinero**, con pérdidas promedio de €1,600 a €29,000 por cliente. Se prohibieron las opciones binarias y se restringieron los CFDs (apalancamiento, protección contra saldo negativo, aviso de riesgo) [19] | [EVIDENCIA] (regulador) |
| **Chague, De-Losso y Giovannetti**, "Day Trading for a Living?" (Brasil, futuros de índice, 2013-2015) | De los que persistieron más de 300 días, **97% perdió dinero**; solo 0.4%-0.5% ganó más que el sueldo de un cajero de banco; no hay evidencia de que aprendan con la experiencia [20] | [EVIDENCIA] |
| **Barber, Lee, Liu, Odean (y Zhang)**, Taiwán 1992-2006 (*Review of Asset Pricing Studies*, 2020) | El desempeño agregado de los day traders es negativo; el 97% probablemente pierda en el futuro; más del 75% abandona en dos años [21] | [EVIDENCIA]. La cifra de "<1% predeciblemente rentable" del doc 04 viene de una versión anterior: [NO VERIFICADO] en esta ronda |
| **Barber, Huang, Odean y Schwarz**, "Attention-Induced Trading... Robinhood" (2020; *J. of Finance* 2022) | Los episodios de compra masiva en Robinhood van seguidos de retornos anormales negativos: −4.7% a 20 días (−19.6% en el herding extremo). El herding responde a lo que la app muestra de forma prominente [22] | [EVIDENCIA] |
| **Copy trading (eToro / Wikifolio)** | No encontré estudios revisados por pares. Una tesis de la Universidad de Viena concluye que no se puede afirmar que le ganen al S&P 500 de forma consistente. Los "Popular Investors" que destaca eToro son material promocional [23] | [NO VERIFICADO]/[MARKETING] |
| **SEC / FINRA** | No encontré un estudio de la SEC o FINRA que mida específicamente el desempeño de bots minoristas. **Hueco abierto.** | — |

### A.5 Lo que dicen públicamente Man/AHL, AQR, Two Sigma y Renaissance

- **Man Group / Man AHL — ArcticDB:** lo construyeron "in response to the ever-increasing amount of data and complexity of front-office research". Su tesis es que el DataFrame es la unidad natural de análisis y que las BDs existentes no se ajustaban a ese flujo [12]. Historia: la primera versión (Arctic) usaba MongoDB como backend, desde ~2011-2015. Después reescribieron el núcleo en C++ sobre object storage y **eliminaron la capa de base de datos** [12][35]. Internamente sirve para trading automático casi en tiempo real, análisis point-in-time de datasets de investigación y backtest de señales [12]. Charla de James Munro (ex-CTO de Man AHL), QCon London 2024: "Why a Hedge Fund Built Its Own Database", con escala de "petabytes... thousands of simultaneous users" [35]. [EVIDENCIA] (fuente primaria, con tono promocional)
- **AQR:** (1) "Fact, Fiction and Momentum Investing" (Asness, Frazzini, Israel, Moskowitz, JPM 2014) usa 212 años de datos de EE.UU. (1801-2012), más de 40 países y más de una docena de clases de activo para defender el momentum. La lección metodológica es que un factor se cree cuando sobrevive en muchos mercados y periodos, no en un solo backtest [36]. (2) "Trading Costs of Asset Pricing Anomalies" (Frazzini, Israel, Moskowitz) usa ~US$1.7 billones de ejecuciones reales de AQR (1998-2016): los costos reales de un institucional son mucho menores que los estimados por la academia, value y momentum escalan, y el **reversal de corto plazo es el más castigado por costos** [37]. [EVIDENCIA]. **Ojo:** los costos de un minorista con capital chico son otra historia (spread más comisión mínima).
- **Two Sigma:** no encontré publicaciones oficiales de ingeniería sobre su plataforma de investigación ni de backtest. Lo que circula ("features versionadas", "snapshots point-in-time") viene de páginas de terceros. **[NO VERIFICADO].** Lo único oficial que encontré es Venn, una plataforma de análisis factorial para clientes [38].
- **Renaissance:** casi nada público. La frase de Robert Mercer, "We're right 50.75 percent of the time... but we're 100 percent right 50.75 percent of the time", viene del libro de Zuckerman (2019) [39]. Lección: el edge es pequeño, repetido en miles de apuestas y con costos muy controlados. [EVIDENCIA anecdótica, de libro]
- **Evidencia académica sobre el "factor zoo"** (ya cubierta en el doc 04 y aquí solo como soporte): Harvey, Liu y Zhu (RFS 2016) piden t > 3.0 para un factor nuevo [40]. McLean y Pontiff (JF 2016): con 97 predictores, los retornos caen 26% fuera de muestra y 58% después de publicarse [41]. Hou, Xue y Zhang (RFS 2020): el 65% de 452 anomalías no pasa |t| ≥ 1.96 y el 82% no pasa 2.78 [42]. [EVIDENCIA]

---

## B) Arquitecturas de referencia

### B.1 Microsoft Qlib (Yang, Liu, Zhou, Bian, Liu; arXiv 2009.11189, 22-sep-2020) [11]

- **Capas:** (1) **Infraestructura**: data server, trainer y model manager; (2) **Workflow**: carga de datos y features (expresiones tipo `Mean($close, 5)`), modelo, estrategia de portafolio, ejecución y análisis; (3) **Interfaz**: reportes y análisis. Los módulos están "loose-coupled" y se pueden usar por separado [11][43]. [EVIDENCIA]
- **Almacén propio en vez de BD:** archivos planos binarios `.bin` organizados **por frecuencia, instrumento y atributo** (`features/<instrumento>/close.day.bin`), más `calendars/` e `instruments/`. Las actualizaciones son **append**, "quite efficient", y la razón explícita es "without the overheads of databases, Qlib achieves high performance" [11][44]. El patrón de acceso en investigación (leer series completas, columnares, casi sin escrituras concurrentes) no necesita transacciones ni índices B-tree. [EVIDENCIA] (cita del paper vía buscador; no pude extraer el texto completo del PDF)
- **Caché en 3 niveles:** MemCache (calendario, instrumentos y features en RAM), **ExpressionCache** (resultado de cada expresión en disco, indexado por hash) y **DatasetCache** (el dataset completo ya armado). En modo servidor usa un lock en Redis [44].
- **Benchmark publicado** (14 features, 800 acciones diarias, 2007-2020, 1 CPU, en segundos) [43]:

| Almacén | Tiempo |
|---|---|
| HDF5 | 184.4 ± 3.7 |
| MySQL | 365.3 ± 7.5 |
| MongoDB | 253.6 ± 6.7 |
| InfluxDB | 368.2 ± 3.6 |
| Qlib sin cachés | 147.0 ± 8.8 |
| Qlib + ExpressionCache | 47.6 ± 1.0 |
| Qlib + ambas cachés | **7.4 ± 0.3** |

  Lectura: el formato plano por sí solo apenas le gana a HDF5. **La ganancia grande viene de cachear features derivadas**, lo que en lakehouse llamaríamos materializar la capa "gold" de features. Benchmark del mismo autor, no independiente. [EVIDENCIA, con sesgo de autor]
- **Novedades 2024-2025:** RD-Agent (fábrica de factores y modelos guiada por LLM, ago-2024) y R&D-Agent-Quant (arXiv 2505.15155) [43].

### B.2 QuantConnect LEAN [16]

- Motor en C# (algoritmos en Python 3.11 o C#), modular con **handlers intercambiables**: `IDataFeed` (archivos de disco en backtest, stream en vivo), `ITransactionHandler` (modelo de fills simulado o broker real), `IRealtimeHandler` (tiempo simulado o reloj real), `ISetupHandler` y `IResultHandler`. El modo se elige por "environment" en `config.json` [16]. [EVIDENCIA]
- **Paridad:** al ser streaming, el algoritmo "works in backtests and live trading with no code changes". El backtest reproduce el histórico en el mismo orden que llegaría en vivo e impone una **"Time Frontier"** que impide ver precios futuros [45]. Diferencias que reconocen: en vivo los fills llegan asíncronos desde el hilo del broker y los eventos programados corren en otro hilo [45]. [EVIDENCIA]
- **Research** (notebooks con QuantBook) es un entorno aparte que lee los mismos datos. La docs que revisé no detalla la separación. **[NO VERIFICADO]:** el formato de datos de LEAN (CSV comprimido en zip, por símbolo, día y resolución) lo cito de memoria.

### B.3 NautilusTrader [17][46]

- Núcleo en **Rust** con bindings PyO3. Python funciona como "control plane" (estrategia, configuración, orquestación). Licencia LGPL-3.0 [46]. [EVIDENCIA]
- **NautilusKernel** común para tres contextos: **Backtest** (datos históricos y ejecución simulada), **Sandbox** (datos reales y ejecución simulada) y **Live** [17].
- **MessageBus** con pub/sub, request/response y comandos/eventos; Redis opcional como respaldo [17].
- **Núcleo de un solo hilo** (inspirado en LMAX y el modelo de actores): despacho, estrategia, riesgo, ejecución y caché corren en serie para que el comportamiento sea determinista. La red, el logging y la persistencia van en hilos o tareas async aparte [17].
- **Paridad:** "The same strategy and execution-algorithm code can run across backtest and live systems", pero ellos mismos advierten que la ejecución en vivo agrega venue, transporte, timing y reconciliación que la simulación no reproduce [46]. Hay adapter estable para Interactive Brokers. La línea estable es 1.x; la 2.0 está en release candidate [46]. [EVIDENCIA]

### B.4 kdb+/q tick: el estándar de la industria [13]

- **Feedhandler** → **Tickerplant (TP)**: escribe cada mensaje en un **log** y publica a suscriptores, sin guardar estado. → **RDB**: el día actual en memoria; si se reinicia, reproduce el log. → **Fin de día (EOD)**: el RDB guarda en el **HDB**, en disco, particionado por fecha y una columna por archivo. → **Gateway**: un solo punto de consulta que combina RDB y HDB [13]. [EVIDENCIA]
- Es literalmente el patrón **caliente (RDB en RAM) / tibio-frío (HDB columnar particionado)** más un **log append-only** para reconstruir estado. Todos los demás copian esta idea.
- **Benchmarks:** STAC-M3 (tick analytics) solo publica resultados de kdb+ (p. ej., kdb+ 4.1 en 6 servidores Supermicro, oct-2025: el mejor en 19 de 24 benchmarks Kanaga, según el vendedor; Dell PowerScale, mar-2026) [47]. **No hay STAC-M3 público de QuestDB, ClickHouse, ArcticDB ni DuckDB.** Los reportes completos son solo para suscriptores. [EVIDENCIA, sesgo de vendedor]
- **TSBS:** todos los benchmarks públicos son de vendedores. KX (2025) dice que KDB-X le gana a QuestDB por 3.36x en promedio y por mucho más a ClickHouse [48]. QuestDB (mar-2026) dice ser 3.4-4.9x más rápido que ClickHouse en lookups cortos, mientras que ClickHouse es 2.1-2.3x más rápido en rangos de 12 h [49]. **[MARKETING]**, porque cada vendedor gana su propio benchmark.
- **ClickBench (analítica general):** DuckDB 1.4 LTS llegó al #1 el 9-oct-2025 en modo in-memory [50]. [EVIDENCIA] (benchmark público mantenido por ClickHouse, aunque la prueba es de DuckDB)
- **Alternativas baratas, por caso de uso** (opinión):
  - **DuckDB + Parquet:** analítica y backtests diarios en una sola máquina. Cero servidores.
  - **ArcticDB (LMDB local o S3/R2):** DataFrames versionados con time travel, sin servidor.
  - **QuestDB:** si algún día hay ingesta de ticks en vivo con SQL y ASOF JOIN; un solo binario.
  - **ClickHouse:** multiusuario y volúmenes grandes. Sobra para nosotros.
  - **kdb+:** licencia comercial cara. Solo tiene sentido en HFT o market making.

### B.5 ArcticDB (Man Group) [12][14][35]

- Motor **serverless** de DataFrames: solo necesita Python y acceso a object storage (cualquier S3-compatible, Azure Blob, **LMDB local**). Afirma hasta 100M filas/s por consumidor [14]. [MARKETING en lo de rendimiento; EVIDENCIA en lo funcional]
- **Versionado bitemporal:** cada write/append/update crea una versión. Se puede leer con `as_of` (número de versión o fecha). **Snapshots** protegen versiones de borrarse. `prune_previous_versions` para ahorrar espacio [14]. Esto resuelve el "¿qué sabía yo en la fecha X?" (point-in-time), que es la base contra el look-ahead.
- **Sin transacciones:** operaciones atómicas sin locks, porque está pensado para analítica de alto throughput [14].
- Lanzado comercialmente con Bloomberg (integrado en BQuant) en ~2023 (fecha exacta [NO VERIFICADO]), con versión enterprise; la versión OSS va en GitHub [12]. **[NO VERIFICADO]:** licencia BSL (Business Source License) con conversión a Apache tras un periodo. La docs que leí no lo dice; revisar el FAQ de licencias antes de adoptarlo.

### B.6 Nube: AWS, Databricks y otros

- **Amazon FinSpace:** **fin de soporte el 7-oct-2026** (sin clientes nuevos desde el 7-oct-2025). Ya no se puede usar el Dataset Browser ni Managed kdb Insights; AWS recomienda migrar kdb a autogestionado en EC2 [18]. [EVIDENCIA] **Lección: no casarse con servicios gestionados de nicho.**
- **AWS, investigación quant:**
  - "Build a high-performance quant research platform with Apache Iceberg" (Big Data Blog, 9-ene-2025), con order book completo de cripto (CryptoStruct): Iceberg contra Parquet "vanilla" en S3 sale **hasta 52% más rápido en lectura, ~32% menos DPU-horas de lectura y 10-16% menos almacenamiento**. Además, **time travel con snapshots "to limit lookahead bias"**. Conclusión de los autores: no hay un solo esquema de partición que sirva para todo [15]. [EVIDENCIA] (blog del vendedor con números)
  - Backtesting con AWS Batch + MWAA (Airflow) + ClickHouse en EC2 [51].
  - **No encontré** una "capital markets reference architecture" vigente y formal de AWS, aparte de estos blogs.
- **Databricks:** existe la línea "Lakehouse for Financial Services" y la librería **tempo** (Databricks Labs) para series de tiempo en Spark: AS OF joins, ventanas rodantes y lags [52]. **No encontré documentación oficial de un medallion específico para tick data** (manejo de ticks tardíos o fuera de orden, etc.). Solo hay posts de terceros que mapean genéricamente raw → limpio → features [53]. [NO VERIFICADO como "referencia oficial"]
- **Snowflake** documenta ASOF JOIN nativo para unir trades con quotes [54]. **Google Cloud:** no revisé a fondo en esta ronda.
- **Críticas al medallion** (todas son posts de practicantes, nada formal [55]): bronze se vuelve un pantano, silver un cajón de sastre, gold se llena de tablas casi duplicadas, se nombran capas sin contratos ni SLAs, el costo de cómputo se repite en cada capa y en el fondo es un rebranding de staging/ODS. **[NO VERIFICADO]/opinión.**
- **Mapeo honesto** (opinión): para datos de mercado, el patrón real de la industria (kdb+, Qlib, ArcticDB) es **log/raw inmutable → histórico columnar particionado por fecha → features/caché materializado**. Eso es medallion con otros nombres. Usar bronze/silver/gold como *convención de carpetas* sirve. Montar Spark o Databricks para un solo usuario con datos diarios no se justifica.

### B.7 Patrón caliente / tibio / frío para un solo usuario

| Capa | Industria | Para radar-mercados (opinión) |
|---|---|---|
| **Caliente** (intradía, ms-s) | RDB de kdb+ en RAM, alimentado por el tickerplant [13] | **No se necesita** mientras el horizonte sea de días. Si algún día se opera intradía: estado en memoria dentro del proceso del motor (NautilusTrader/LEAN) y, a lo mucho, QuestDB |
| **Tibio** (días a meses, consultas frecuentes) | HDB particionado por fecha [13]; ExpressionCache/DatasetCache de Qlib [44] | Parquet local en el SSD + DuckDB; features materializadas |
| **Frío** (histórico completo, respaldo, versionado) | ArcticDB/Iceberg en S3 [14][15] | Copia en R2 o S3 de Parquet/ArcticDB, versionada (snapshots point-in-time) |
| **Log de eventos** | Log del tickerplant [13]; event store de Nautilus [17] | Bitácora append-only de señales, órdenes y fills (auditoría y reconciliación con el broker) |

### B.8 Libros de referencia: stacks

- **Jansen, *Machine Learning for Algorithmic Trading*, 2a ed. (Packt, jul-2020):** pandas, TA-Lib, scikit-learn, LightGBM, spaCy, Gensim, TensorFlow 2, **Zipline, backtrader, Alphalens, pyfolio**, con almacenamiento en HDF5 y datos de Quandl/Algoseek [24]. [EVIDENCIA] (HDF5/Quandl: [NO VERIFICADO] en esta ronda)
- **Novedad: 3a ed., *Machine Learning for Trading* (Packt, jul-2026, ~826 pp.):** reconstruida desde cero alrededor de un **"7-stage ML4T Workflow"**. **Polars**, LightGBM, PyTorch, Optuna, zipline-reloaded, **MLflow, Feast** y SHAP. El capítulo 2 compara **Parquet, DuckDB, kdb+ y TimescaleDB**; el 16 compara motores vectorizados contra event-driven; el 25 cubre vivo con IBKR, Alpaca y QuantConnect. Usa una "evidence boundary" que separa tuning de evaluación, Deflated Sharpe y un ciclo de retiro de estrategias cuando su edge decae. Librerías acompañantes: `ml4t-data`, `ml4t-backtest`, `ml4t-live`, etc. [56][57]. [EVIDENCIA] (repo oficial). **Es la referencia más actual y alineada con nuestro stack.**
- **López de Prado, *Advances in Financial ML* (Wiley, 2018):** el pipeline es barras de información → diferenciación fraccional → etiquetas de triple barrera → meta-labeling → pesos por unicidad → CV purgada con embargo → feature importance (MDI/MDA/SFI) → CPCV → Deflated Sharpe/PBO [10]. Y organizacionalmente, la "fábrica" (Sísifo).

### B.9 Cifrado en la nube (un párrafo)

S3 cifra en reposo por defecto (SSE-S3). Con SSE-KMS agregas control de llaves y auditoría en CloudTrail, por un costo pequeño por solicitud a KMS. **Cloudflare R2** cifra todos los objetos y metadatos con AES-256-GCM y llaves gestionadas por Cloudflare, sin configurar nada [58], y desde el 3-dic-2024 soporta **SSE-C** (llave del cliente en cada request; si la pierdes, Cloudflare no puede recuperar los datos) [59]. **No ofrece KMS con llaves del cliente como AWS** (según la docs revisada). Para datos propios sensibles (posiciones, estados de cuenta), lo más simple y portable es **cifrar del lado del cliente antes de subir** (p. ej., `age`, o rclone con backend `crypt`), con la llave fuera de la nube. Así el proveedor nunca ve el texto plano y puedes cambiar de nube sin re-cifrar. Los datos de mercado públicos no necesitan más que el cifrado por defecto. [EVIDENCIA para R2; la recomendación es opinión]

---

## C) Síntesis

### C.1 Lecciones accionables (con cita)

1. **No confíes en el Sharpe del backtest como predictor.** Con R² ≈ 0.02 [1][2], el backtest sirve para descartar estrategias, no para elegirlas. *Acción:* paper trading forward mínimo (p. ej., 3-6 meses) antes de poner dinero real; es la "evaluación solo en vivo" de Numerai [29].
2. **Cuenta tus intentos.** La brecha IS/OOS crece con el número de backtests [1], y sin ese número no se puede calcular el Deflated Sharpe ni el PBO [10][26]. *Acción:* registrar *cada* corrida en MLflow (o una tabla) con su hash de configuración; reportar N_trials junto a todo Sharpe.
3. **El riesgo sí se predice; el retorno casi no.** Volatilidad R² 0.67 y drawdown 0.34 [2]. *Acción:* invertir más esfuerzo en sizing y control de riesgo (volatility targeting, stops) que en "predecir retornos".
4. **No investigues a punta de backtests.** Primero feature importance y luego backtest [10] (pitfall 2). *Acción:* separar el notebook de exploración de features del validador final, con una "evidence boundary" como la de Jansen [57].
5. **CV purgada con embargo y CPCV como norma.** [10] (pitfalls 8-9). *Acción:* el validador del proyecto implementa purge+embargo por defecto y reporta una distribución de Sharpes.
6. **Ponle sospecha a cualquier Sharpe alto.** Exige t > 3 [40] y espera un decaimiento de ~26-58% después de publicado [41]; la mayoría de las anomalías ni se replica [42].
7. **Los LLM no son oráculo, y su backtest está contaminado.** Ventajas que se deterioran a 20 años [32], memorización de precios [33][34]. *Acción:* usar LLMs solo para extraer o resumir información con fecha **posterior al cutoff del modelo**, y evaluar solo en forward.
8. **El "AI-powered" no es ventaja por sí solo.** AIEQ hizo la mitad que el S&P en 9 años [5]; Sentient cerró [6]; LIVR va abajo del índice [7]. *Acción:* el benchmark obligatorio de cada estrategia es **comprar y mantener VOO/SPY**, neto de costos e impuestos MX.
9. **Los minoristas que operan seguido pierden.** 74-89% en CFDs [19], 97% de los day traders persistentes [20][21], herding con −4.7% a 20 días [22]. *Acción:* baja rotación, nada de CFDs ni apalancamiento, y evitar comprar lo que "está de moda" en apps.
10. **Los costos deciden qué estrategias sobreviven.** El reversal de corto plazo es lo más castigado [37]. *Acción:* modelar spread, comisión mínima y FX MXN/USD desde el primer backtest; las estrategias de alta rotación se descartan para capital chico.
11. **Almacén columnar, inmutable y versionado en vez de BD transaccional.** Qlib [11], ArcticDB [12][14], HDB de kdb+ [13] e Iceberg en AWS [15] llegan a lo mismo. *Acción:* Parquet particionado por fecha (o ArcticDB) con snapshots point-in-time; Postgres o SQLite solo para metadatos y bitácora de órdenes.
12. **Materializa features: ahí está la velocidad.** Qlib pasa de 147 s a 7.4 s con cachés [43]. *Acción:* una capa "features" materializada e indexada por hash de la expresión y la versión de datos.
13. **El mismo código de estrategia en backtest, paper y vivo.** LEAN [45] y NautilusTrader [17][46] están diseñados así, y aun así advierten diferencias en vivo. *Acción:* elegir un motor con paridad (o un diseño propio con interfaces DataFeed/Broker intercambiables) y reconciliar diario los fills reales contra los simulados.
14. **Capa caliente solo si hay intradía.** kdb+ separa RDB (RAM) de HDB (disco) porque necesita decisiones en milisegundos [13]. *Acción:* con horizonte de días, nada de bases en memoria ni streaming; un job diario basta.
15. **Evita servicios gestionados de nicho y mantén todo portable.** FinSpace se apagó el 7-oct-2026 [18]. *Acción:* formatos abiertos (Parquet/Iceberg), object storage S3-compatible y cifrado del lado del cliente [58][59] para poder moverse entre R2, S3 o local.

### C.2 Patrones que se repiten en las referencias serias

| Patrón | Dónde aparece | ¿Lo adoptamos? |
|---|---|---|
| **Separar research de producción** (exploración ≠ validación ≠ ejecución) | López de Prado "meta-strategy" [10]; "evidence boundary" de Jansen [57]; LEAN research/backtest/live [16]; contextos de Nautilus [17] | **Sí**, desde el día 1 |
| **Paridad backtest-live** (mismo código, eventos en orden temporal, time frontier) | LEAN [45], NautilusTrader [46] | **Sí**, al menos en la interfaz de estrategia |
| **Almacén columnar en archivos u object storage, inmutable o versionado** | Qlib [11], ArcticDB [14], HDB de kdb+ [13], Iceberg en AWS [15] | **Sí** (Parquet + DuckDB; ArcticDB como opción) |
| **Point-in-time / time travel contra el look-ahead** | ArcticDB `as_of` [14]; snapshots de Iceberg [15]; Time Frontier de LEAN [45] | **Sí** (ya está en el diseño point-in-time del doc de conocimiento) |
| **Caché/materialización de features** | Qlib Expression/Dataset cache [44]; Feast en Jansen 3a ed. [56] | **Sí**, simple (archivos por hash) |
| **Log append-only de eventos para reconstruir estado** | Log del TP de kdb+ [13]; event store de Nautilus [17] | **Sí**, bitácora de señales, órdenes y fills |
| **Capa caliente en memoria** | RDB de kdb+ [13] | **No por ahora** (solo con intradía) |
| **Validación anti-sobreajuste explícita** (DSR, PBO, CPCV, conteo de intentos) | [10][26]; Jansen 3a ed. [57] | **Sí** |
| **Ensamble y diversificación de señales con evaluación en vivo** | Numerai Meta Model [29] | Parcial: varias señales simples con evaluación forward |

---

## Incertidumbres y huecos

- Numerai: no encontré el **retorno completo de 2025** ni nada de 2026.
- LIVR y los ETFs "AI": solo hay periodos cortos; AIEQ debe compararse contra SPY a la misma fecha en una fuente como Morningstar.
- No pude extraer el texto completo de los PDFs de Quantopian y Qlib (fuentes CID). Las cifras vienen del abstract, de resúmenes (CXO) y del README oficial. La tabla de López de Prado sí la verifiqué en el PDF.
- No hay estudio SEC/FINRA específico sobre bots minoristas; tampoco papers revisados sobre copy trading.
- No hay benchmarks independientes de bases de series de tiempo para market data (STAC-M3 solo tiene kdb+; TSBS es de vendedores).
- No encontré una arquitectura oficial de Databricks/AWS con "medallion para ticks", ni material oficial de ingeniería de Two Sigma.
- Licencia de ArcticDB (BSL) y formato de datos de LEAN: de memoria, sin verificar.

---

## Fuentes

1. Wiecki, Campbell, Lent, Stauth, "All That Glitters Is Not Gold: Comparing Backtest and Out-of-Sample Performance on a Large Cohort of Trading Algorithms", SSRN 2745220, mar-2016 (copia PDF: https://c.mql5.com/forextsd/forum/208/ ; resumen en Quantpedia: https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/). Consultado el 2026-10-21.
2. CXO Advisory, "In-Sample vs. Out-of-Sample Performance of 888 Trading Strategies", 2-jun-2016. https://www.cxoadvisory.com/big-ideas/in-sample-vs-out-of-sample-performance-of-888-trading-strategies
3. Quantopian (Wikipedia, con referencias a Bloomberg y eFinancialCareers). https://en.wikipedia.org/wiki/Quantopian ; Bloomberg Businessweek, "Quant trading platform Quantopian closes down", nov-2020. https://www.bloombergquint.com/amp/businessweek/quant-trading-platform-quantopian-closes-down
4. Business of Business, "How Quantopian died", nov-2020. https://www.businessofbusiness.com/articles/how-quantopian-died-shut-down-quant-investment-robinhood/
5. R. Duprey (24/7 Wall St.) en Yahoo Finance, "Can AI Help You Beat the Stock Market?", 26-ago-2026. https://finance.yahoo.com/markets/stocks/articles/ai-help-beat-stock-market-152310707.html
6. Bloomberg, "AI Hedge Fund Is Said to Liquidate After Less Than Two Years", 7-sep-2018. https://www.bloomberg.com/news/articles/2018-09-07/ai-hedge-fund-sentient-is-said-to-shut-after-less-than-two-years ; https://en.wikipedia.org/wiki/Sentient_Technologies
7. LIVR Tailored Shareholder Report (anual, 17-sep-2024 a 30-jun-2025). https://etfarchitect.com/wp-content/uploads/compliance/etf/TSR/LIVR_TSR-AR.pdf
8. Numerai blog, "JPMorgan Secures $500m Capacity in Numerai Following Breakthrough Year", 26-ago-2025. https://blog.numer.ai/jpmorgan-secures-500m-capacity/
9. The Wealth Advisor / Bloomberg, "Paul Tudor Jones-backed quant manager returns 20%..." https://www.thewealthadvisor.com/article/paul-tudor-jones-backed-quant-manager-returns-20-using-crowdsourced-ideas ; Hedgeweek, ago-2025. https://hedgeweek.com/news/quant-hedge-fund-numerai-secures-500m-jpmorgan-allocation ; Benzinga, ago-2025.
10. López de Prado, M., "The 10 Reasons Most Machine Learning Funds Fail", *Journal of Portfolio Management*, 2018 (versión del 27-ene-2018). https://www.garp.org/hubfs/Whitepapers/a1Z1W0000054x6lUAA.pdf
11. Yang, Liu, Zhou, Bian, Liu, "Qlib: An AI-oriented Quantitative Investment Platform", arXiv 2009.11189, 22-sep-2020. https://arxiv.org/abs/2009.11189
12. Man Group, "Man Group brings powerful DataFrame database product ArcticDB to market with Bloomberg", 2023. https://www.man.com/news-centre/man-group-brings-powerful-dataframe-database-product-arcticdb-to-market-with-bloomberg
13. KX, "Architecture" (kdb+ tick). https://code.kx.com/q/architecture/
14. ArcticDB documentation. https://docs.arcticdb.io/latest/
15. AWS Big Data Blog, "Build a high-performance quant research platform with Apache Iceberg", 9-ene-2025. https://aws.amazon.com/blogs/big-data/build-a-high-performance-quant-research-platform-with-apache-iceberg/
16. QuantConnect, LEAN Engine – Getting Started. https://www.quantconnect.com/docs/v2/lean-engine/getting-started
17. NautilusTrader, Concepts – Architecture. https://nautilustrader.io/docs/latest/concepts/architecture/
18. AWS, "Amazon FinSpace end of support". https://docs.aws.amazon.com/finspace/latest/userguide/amazon-finspace-end-of-support.html
19. ESMA, "ESMA agrees to prohibit binary options and restrict CFDs to protect retail investors", 27-mar-2018. https://www.esma.europa.eu/node/84933
20. Chague, De-Losso, Giovannetti, "Day Trading for a Living?", FGV/SSRN 3423101, 2019. https://econpapers.repec.org/RePEc:fgv:eesptd:525
21. Barber, Lee, Liu, Odean, Zhang, "Learning Fast or Slow" (antes "Do Day Traders Rationally Learn About Their Ability?"), *Review of Asset Pricing Studies* 10(1), 2020. https://ideas.repec.org/a/oup/rasset/v10y2020i1p61-93..html ; versión anterior: https://faculty.haas.berkeley.edu/odean/papers/day%20traders/day%20trading%20and%20learning%20110217.pdf
22. Barber, Huang, Odean, Schwarz, "Attention-Induced Trading and Returns: Evidence from Robinhood Users", SSRN 3715077, 2020 (*Journal of Finance* 2022). https://www.smallake.kr/wp-content/uploads/2020/12/SSRN-id3715077.pdf
23. Tesis de la Universidad de Viena sobre social trading (eToro/Wikifolio contra el S&P 500). https://utheses-gateway.univie.ac.at/api/document/get/file/73534
24. Packt, *Machine Learning for Algorithmic Trading*, 2a ed., jul-2020. https://www.packtpub.com/product/machine-learning-for-algorithmic-trading/9781839217715
25. Quantpedia, "Why Machine Learning Funds Fail" (resumen de la versión "7 Reasons"). https://quantpedia.com/why-machine-learning-funds-fail/
26. Bailey, Borwein, López de Prado, Zhu, "The Probability of Backtest Overfitting", *J. Computational Finance* 20(4), 2017. https://papers.ssrn.com/abstract=2326253 ; "Pseudo-Mathematics and Financial Charlatanism", *Notices of the AMS*, 2014. https://carmamaths.org/jon/backtest2.pdf
27. Bloomberg, "Robot ETF Leaves Pros in Dust...", 19-oct-2018. https://www.bloomberg.com/news/articles/2018-10-19/inside-the-robot-mind-an-etf-nails-big-calls-to-match-market ; Tech Brew, 26-ene-2022. https://www.techbrew.com/stories/2022/01/26/how-the-world-s-first-ai-managed-etf-stacks-up-almost-five-years-later
28. StockAnalysis, AIEQ. https://stockanalysis.com/etf/aieq/ ; Portfolioslab AIEQ vs SPY. https://portfolioslab.com/tools/stock-comparison/AIEQ/SPY
29. Numerai Docs (tournament, staking, Meta Model). https://docs.numer.ai/
30. WorldQuant, "WorldQuant Launches BRAIN Platform and Inaugural Global Alphathon", ago-2022. https://www.worldquant.com/ideas/worldquant-launches-brain-platform-and-inaugural-global-alphathon-competition
31. Kavout, K Score y blog "How Kavout is using AI...". https://www.kavout.com/blogs/how-kavout-is-using-ai-to-help-analysts-augment-factor-based-asset-selection/
32. Li, Kim, Cucuringu, Ma, "Can LLM-based Financial Investing Strategies Outperform the Market in Long Run?", arXiv 2505.07078 (KDD 2026). https://arxiv.org/abs/2505.07078
33. "The Memorization Problem: Can We Trust LLMs' Economic Forecasts?", arXiv 2504.14765. https://arxiv.org/html/2504.14765v2
34. Gao, Jiang, Yan, "A Test of Lookahead Bias in LLM Forecasts", arXiv 2512.23847. https://arxiv.org/html/2512.23847v1
35. QCon London 2024, James Munro, "Why a Hedge Fund Built Its Own Database". https://www.qconlondon.com/speakers/jamesmunro ; resumen: https://www.recall.it/summary/databases/why-a-hedge-fund-built-its-own-database
36. Asness, Frazzini, Israel, Moskowitz, "Fact, Fiction and Momentum Investing", *JPM* 2014. https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JPM-Fact-Fiction-and-Momentum-Investing.pdf
37. Frazzini, Israel, Moskowitz, "Trading Costs of Asset Pricing Anomalies" (borrador NBER 2012; versión 2018). https://conference.nber.org/conf_papers/f68262/f68262.pdf ; Alpha Architect: https://alphaarchitect.com/the-best-research-paper-ever-written-on-trading-costs/
38. Two Sigma Venn (help center). https://help.venn.twosigma.com/en/articles/4277796-five-ways-venn-can-replace-common-excel-workflows
39. Zuckerman, G., *The Man Who Solved the Market*, Portfolio/Penguin, 2019. https://www.penguinrandomhouse.com/books/557104/the-man-who-solved-the-market-by-gregory-zuckerman/9780593148198
40. Harvey, Liu, Zhu, "...and the Cross-Section of Expected Returns", *RFS* 29(1), 2016. https://www.nber.org/papers/w20592
41. McLean, Pontiff, "Does Academic Research Destroy Stock Return Predictability?", *J. of Finance*, 2016. https://www.gwern.net/doc/economics/2016-mclean.pdf
42. Hou, Xue, Zhang, "Replicating Anomalies", *RFS* 33(5), 2020. https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2019-2133..html
43. microsoft/qlib (README, benchmark de datos, novedades). https://github.com/microsoft/qlib
44. Qlib Docs, "Data Layer". https://qlib.readthedocs.io/en/latest/component/data.html
45. QuantConnect, "Algorithm Engine" (key concepts). https://www.quantconnect.com/docs/v2/writing-algorithms/key-concepts/algorithm-engine
46. nautechsystems/nautilus_trader (README). https://github.com/nautechsystems/nautilus_trader
47. STAC, "STAC-M3 Benchmark Results: KX KDB+ 4.1 on Intel, Micron and Supermicro", 27-oct-2025. https://stacresearch.com/news/stac-m3-benchmark-results-kx-kdb-4-1-on-supermicro-micron-intel/ ; Dell PowerScale, 13-mar-2026. https://stacresearch.com/news/stac-m3-benchmark-report-kdb-4-1-with-dell-technologies-all-flash-array/
48. KX, "Benchmarking KDB-X vs QuestDB, ClickHouse, TimescaleDB and InfluxDB with TSBS", 2025. https://kx.com/blog/benchmarking-kdb-x-vs-questdb-clickhouse-timescaledb-and-influxdb-with-tsbs/
49. QuestDB, "Benchmark and comparison: QuestDB vs. ClickHouse", act. 18-mar-2026. https://questdb.com/blog/clickhouse-vs-questdb-comparison/
50. DuckDB, "Benchmark Results for DuckDB v1.4 LTS", 9-oct-2025. https://duckdb.org/2025/10/09/benchmark-results-14-lts.html
51. AWS for Industries, "How to build and backtest systematic trading strategies on AWS with AWS Batch and Airflow". https://aws.amazon.com/blogs/industries/how-to-build-and-backtest-systematic-trading-strategies-on-aws-with-aws-batch-and-airflow/
52. Databricks Labs, dbl-tempo (PyPI). https://pypi.org/project/dbl-tempo/
53. Databricks Community, "Medallion Mesh" (artículo comunitario). https://community.databricks.com/t5/community-articles/how-databricks-empowers-scalable-data-products-through-medallion/td-p/108977 ; DataExpert, 5-feb-2026. https://dataexpert.io/blog/databricks-financial-market-analysis
54. Snowflake Docs, "Joining Time-Series Data" (ASOF JOIN). https://docs.snowflake.com/user-guide/querying-time-series-data
55. DevGenius, "Data architecture: stop worrying about names, start worrying about functions". https://blog.devgenius.io/data-architecture-stop-worrying-about-names-start-worrying-about-functions-1d4a7e1e8a29 (más posts de practicantes en LinkedIn)
56. O'Reilly/Packt, Jansen, *Machine Learning for Trading*, 3a ed., jul-2026. https://www.oreilly.com/library/view/machine-learning-for/9781803246970/
57. stefan-jansen/machine-learning-for-trading (repo oficial, 3a ed.). https://github.com/stefan-jansen/machine-learning-for-trading
58. Cloudflare R2 Docs, "Data security". https://developers.cloudflare.com/r2/reference/data-security/
59. Cloudflare R2 Docs, "Server-side encryption with customer-provided keys (SSE-C)"; release notes del 3-dic-2024. https://developers.cloudflare.com/r2/examples/ssec/
