# 04 — Estado del arte (trading algorítmico minorista con ML/IA) y librerías

- **Fecha de corte:** 2026-10-21
- **Alcance:** horizonte de días a semanas, cuenta personal, Windows 11, RTX 5080 16 GB, 32 GB RAM.
- **Convención de etiquetas:**
  - **[EVIDENCIA]**: paper con revisión por pares o working paper serio, o un dato primario (PyPI, GitHub, docs oficiales, regulador).
  - **[MARKETING]**: afirmación de un vendedor o influencer, o un resultado sin protocolo out-of-sample.
  - **[NO VERIFICADO]**: lo saqué de una fuente secundaria o de memoria y no lo pude confirmar contra la fuente primaria.
- Los números entre corchetes `[n]` remiten a las fuentes del final.

---

## 1. Resumen ejecutivo (TL;DR)

1. La mayor parte de las "anomalías" publicadas no sobrevive a una replicación estricta. Las que sí sobreviven (value, momentum, investment, profitability, low-risk) rinden mucho menos de lo que se reportó y se deterioran después de publicarse [1][2][3].
2. Buena parte del ML aplicado a retornos de acciones saca su alfa de microcaps, empresas en distress y periodos de alta volatilidad, justo donde un minorista no puede operar barato. Si quitas eso y metes costos, la ganancia cae entre 60% y 80% [4][5].
3. Los day traders minoristas pierden de forma sistemática. En Taiwán, menos del 1% gana de manera predecible neto de costos. En Brasil, el 97% de los que persistieron más de 300 días perdió dinero [6][7][8].
4. Los LLMs para predecir retornos tienen un problema serio de look-ahead/memorización. La evidencia limpia (post-cutoff) es débil, y el propio paper de Lopez-Lira y Tang reporta que el rendimiento baja conforme crece la adopción [9][10][11][12].
5. Los modelos fundacionales de series de tiempo (Chronos, TimesFM, Moirai) no le ganan de forma confiable a la caminata aleatoria en retornos: "gains over the random-walk benchmark are small and sparse" [13][14].
6. Expectativa realista para nosotros: un Sharpe neto de 0.3 a 0.7 en una estrategia sistemática diversificada de baja rotación ya es bueno. Cualquier backtest con Sharpe mayor a 1.5–2 en acciones con datos diarios se presume sobreajustado o con fuga de datos hasta que se demuestre lo contrario (opinión basada en [1]–[5], [15], [16]).
7. Stack recomendado: **Parquet + DuckDB + Polars** para datos, **LightGBM / scikit-learn** para modelos, **vectorbt (OSS) o un motor propio vectorizado** para la investigación, **MLflow** para registrar experimentos, **Task Scheduler o Dagster** para orquestar, y **ib_async / alpaca-py** para ejecutar.

---

## 2. Hallazgos de evidencia

### 2.1 Factor zoo, replicación y decaimiento

| # | Hallazgo | Tipo | Fuente |
|---|---|---|---|
| E1 | De **452 anomalías**, el **65% falla** el umbral \|t\| ≥ 1.96 cuando se controla por microcaps (breakpoints NYSE y ponderación por valor). Con el umbral de pruebas múltiples t ≥ 2.78 falla el **82%**. En la categoría de "trading frictions" falla el 96%. Las que sobreviven tienen magnitudes económicas mucho menores que las originales. | EVIDENCIA | Hou, Xue, Zhang (2020), RFS 33(5) [1] |
| E2 | Contrapeso: con un enfoque bayesiano y construcción estandarizada, **más del 80% de los factores en EE.UU. replica**. Los factores se agrupan en 13 temas y se sostienen en 93 países. Ojo: "replica" significa alfa positivo en su construcción académica (long-short, sin costos minoristas), no que sea operable por nosotros. | EVIDENCIA | Jensen, Kelly, Pedersen (2023), JF 78(5) [2] |
| E3 | Sobre 97 predictores, el retorno de los portafolios es **26% menor fuera de muestra** y **58% menor después de la publicación**. El 26% es una cota superior del data mining. La diferencia se atribuye a que el mercado aprende de los papers. | EVIDENCIA | McLean & Pontiff (2016), JF 71(1) [3] |
| E4 | Gu, Kelly y Xiu: los árboles y las redes neuronales mejoran la predicción frente a regresiones lineales, sobre todo por interacciones no lineales. Los predictores dominantes son momentum, liquidez y volatilidad, todas variables de precio. | EVIDENCIA | Gu, Kelly, Xiu (2020), RFS 33(5) [17] |
| E5 | Matiz crítico a E4: la rentabilidad de las señales de deep learning viene de acciones difíciles de arbitrar. Al excluir microcaps la ganancia baja **62%**, al excluir empresas sin calificación baja **68%** y al excluir firmas en distress baja **80%**. Con costos razonables empeora todavía más por la alta rotación. | EVIDENCIA | Avramov, Cheng, Metzker (2023), Management Science 69 [4][5] |

### 2.2 Sobreajuste y metodología de validación

| # | Hallazgo | Tipo | Fuente |
|---|---|---|---|
| E6 | **Deflated Sharpe Ratio (DSR):** ajusta el Sharpe observado por el número de pruebas, la no normalidad (sesgo y curtosis) y la longitud de la muestra. Sin registrar cuántas configuraciones probaste no se puede calcular, así que registrar todos los intentos es obligatorio. | EVIDENCIA | Bailey & López de Prado (2014), J. Portfolio Management [15] |
| E7 | **Probability of Backtest Overfitting (PBO)** mediante CSCV: estima la probabilidad de que la mejor configuración in-sample quede por debajo de la mediana out-of-sample. | EVIDENCIA | Bailey, Borwein, López de Prado, Zhu (2017), J. Computational Finance [16] |
| E8 | **Purged K-Fold con embargo y CPCV** (Combinatorial Purged CV): eliminan la fuga de información entre folds cuando las etiquetas se traslapan en el tiempo (por ejemplo, retornos a 5–20 días). CPCV genera muchas trayectorias de backtest, lo que da una distribución del Sharpe en lugar de un solo número. | EVIDENCIA (metodológica, libro) | López de Prado (2018), *Advances in Financial Machine Learning* [18] |

### 2.3 Minoristas y day trading

| # | Hallazgo | Tipo | Fuente |
|---|---|---|---|
| E9 | Taiwán, 1992–2006: el agregado de day traders pierde. Se estima que el **97%** perderá en el futuro. Más del 75% abandona en dos años. | EVIDENCIA | Barber, Lee, Liu, Odean, Zhang (2020), RAPS 10(1) [6] |
| E10 | Taiwán: **menos del 1%** de la población de day traders logra ganancias predecibles netas de comisiones. | EVIDENCIA [NO VERIFICADO el texto exacto; la cifra viene de mi memoria del paper] | Barber, Lee, Liu, Odean (2014), "The cross-section of speculator skill", J. Financial Markets [7] |
| E11 | Brasil, mini-índice: de quienes persistieron **más de 300 días, el 97% perdió dinero**. Solo el 1.1% ganó más que el salario mínimo y alrededor de 0.5% más que un cajero bancario. | EVIDENCIA | Chague, De-Losso, Giovannetti (2019/2020), SSRN 3423101 [8] |

**Implicación para nosotros:** nada intradía. El horizonte de días a semanas es la decisión correcta.

### 2.4 Señales con soporte (y sus críticas)

| # | Hallazgo | Tipo | Fuente |
|---|---|---|---|
| E12 | **Time-series momentum:** en 58 futuros líquidos, el retorno pasado de 12 meses predice el retorno futuro. Es la base del trend following (CTA). | EVIDENCIA | Moskowitz, Ooi, Pedersen (2012), JFE 104(2) [19] |
| E13 | Crítica a E12: activo por activo, la evidencia de TSM es débil. El t-stat agrupado no supera los valores críticos de bootstrap. La estrategia TSM rinde parecido a una que solo usa el retorno medio histórico. En resumen, el trend funciona como estrategia de cartera diversificada, pero la "predictibilidad" individual es frágil. | EVIDENCIA | Huang, Li, Wang, Zhou (2020), JFE 135(3) [20] |
| E14 | **PEAD (post-earnings drift):** desaparece en acciones grandes desde ~2006 y recientemente también en microcaps, porque la información se incorpora el día del anuncio. Hay papers de 2025 que dicen que sigue vivo según el diseño del estudio. Está **en disputa**. | EVIDENCIA (contradictoria) | Martineau (2022), Critical Finance Review 11(3-4) [21]; resumen UCLA Anderson [22] |
| E15 | **Reversión de corto plazo (1 semana a 1 mes)** y momentum cross-sectional (12-1): están documentados desde hace décadas (Jegadeesh 1990; Jegadeesh-Titman 1993). La reversión es de alta rotación y se concentra en acciones ilíquidas, así que los costos se comen buena parte. | EVIDENCIA [NO VERIFICADO en esta sesión; conocimiento previo] | [23] |

### 2.5 LLMs y modelos fundacionales

| # | Hallazgo | Tipo | Fuente |
|---|---|---|---|
| E16 | Lopez-Lira & Tang: los scores de GPT sobre titulares predicen el retorno del día siguiente y el drift posterior, sobre todo en acciones pequeñas y noticias negativas. Versión actualizada (oct-2025): **"Strategy returns decline as LLM adoption rises"**. | EVIDENCIA (con caveats) | arXiv 2304.07619 v6 [9] |
| E17 | **Memorización:** los LLMs recuerdan valores económicos y financieros previos a su cutoff aunque se les instruya no usarlos. Con acceso de caja negra, la habilidad de pronóstico "contrafactual" no está identificada. | EVIDENCIA | Lopez-Lira, Tang, Zhu (2025), SSRN 5217505 [10] |
| E18 | Al replicar el ejercicio de titulares in-sample con Llama-3.3-70B, la "propensión de look-ahead" amplifica de forma significativa el poder predictivo aparente. Hay más trabajos de 2026 (Look-Ahead-Bench) con hallazgos similares. | EVIDENCIA | Gao, Jiang, Yan (2025), arXiv 2512.23847 [11]; Benhenda (2026), arXiv 2601.13770 [12] |
| E19 | **TSFMs en retornos de acciones:** TimeGPT, TimesFM-2.5, Moirai-2.0, Chronos y Chronos-2 frente a baselines neuronales y la caminata aleatoria, con horizonte de 20 días. Ganan a otros modelos neuronales, pero frente a la caminata aleatoria la mejora es significativa (Diebold-Mariano) solo en 2 casos. Conclusión de los autores: "not universal engines for statistically reliable alpha generation". | EVIDENCIA | Noguer i Alonso & Franklin (jun-2026), arXiv 2606.27100 [13] |
| E20 | Chronos zero-shot en S&P 500 y Nasdaq-100: precisión comparable a los mejores métodos tradicionales, pero su desempeño de trading queda detrás. El **fine-tuning lo empeoró**. | EVIDENCIA (conferencia) | Łaniewski & Ślepaczuk, ISD 2025 [14] |
| E21 | Afirmaciones tipo "bot con IA/GPT que gana X% al mes", "modelo fundacional que predice el S&P" o "sentimiento de Twitter con 80% de accuracy". | **MARKETING** | — |

### 2.6 Microestructura 2024–2026

| # | Hallazgo | Tipo | Fuente |
|---|---|---|---|
| M1 | **T+1** en EE.UU. desde el **28-may-2024**. Para nosotros: el efectivo de una venta se liquida al día siguiente, lo que reduce el riesgo de violaciones de free-riding en cuentas cash. No cambia nada del alfa. | EVIDENCIA | SEC, comunicado 2024-62 [24] |
| M2 | **23 horas al día:** la SEC aprobó el 10-abr-2026 el marco 23/5 de Nasdaq, con una Night Session de 21:00 a 04:00 ET. El arranque previsto es el **6-dic-2026**, condicionado a que los SIP estén listos. NYSE Arca tiene aprobación para 22 h y Cboe tiene planes similares. Al 2026-10-21 **todavía no opera**. | EVIDENCIA (fecha de arranque sujeta a cambio) | Troutman (abr-2026) [25]; Simpson Thacher [26]; Euronews (ago-2026) [27] |
| M3 | Blue Ocean ATS da trading nocturno a brokers minoristas (Robinhood y otros) desde 2023. 24X planea operación nocturna en el segundo semestre de 2026. | EVIDENCIA (Blue Ocean) / NO VERIFICADO (fecha de 24X) | [28] |
| M4 | **Implicación de M2/M3:** el "cierre" y la "apertura" pierden nitidez. Los datos OHLC diarios de proveedores podrían empezar a incluir o excluir sesiones nocturnas de forma inconsistente. Hay que definir explícitamente qué sesión usamos (recomiendo la sesión regular de 09:30 a 16:00 ET) y guardar la fuente y la sesión como metadato. Además, la literatura de "overnight vs intraday returns" quedará contaminada por el cambio de régimen después de dic-2026. | Inferencia propia | — |
| M5 | **0DTE:** en 2025 representó el **59% del volumen de opciones SPX** (ADV de 2.3M contratos), con un pico mensual de 62.4% en ago-2025. Cboe estima que los minoristas aportan ~53% de ese volumen. Para nosotros es un tema de régimen y volatilidad intradía, no una estrategia. | EVIDENCIA | Cboe [29][30] |
| M6 | **PFOF / Order Competition Rule:** la SEC actual retiró las propuestas de la era Gensler (Order Competition Rule, Reg Best Execution y otras), así que el PFOF sigue vigente. | EVIDENCIA [fecha exacta NO VERIFICADA contra la fuente primaria de la SEC] | Global Trading [31] |

---

## 3. Expectativas realistas (opinión informada, no evidencia directa)

| Concepto | Rango realista | Nota |
|---|---|---|
| Sharpe neto de una estrategia sistemática individual en acciones/ETFs, con datos diarios y baja rotación | **0.2 – 0.6** | Trend, momentum y factores publicados después del decaimiento [1][3] |
| Sharpe neto de una cartera de 3–5 estrategias poco correlacionadas | **0.5 – 0.9** | La diversificación es la principal fuente de mejora |
| Sharpe de backtest que debe disparar alarma | **> 1.5** en diario y **> 3** en cualquier cosa | Aplicar DSR/PBO antes de creer en el resultado |
| Costo ida y vuelta (comisión + spread + slippage) en ETFs líquidos y large caps | ~2–10 pb | En small caps puede ser 20–100+ pb |
| Haircut esperado de backtest a real | 30–60% | Coherente con McLean-Pontiff [3] y la experiencia práctica |

El valor más probable del proyecto está en el **proceso** (disciplina, gestión de riesgo, evitar errores conductuales) y en la **asignación sistemática** (trend + diversificación + control de volatilidad), no en descubrir alfa nuevo con ML.

---

## 4. Qué NO hacer

1. **No hacer day trading ni scalping.** La evidencia de E9–E11 es contundente.
2. **No creer un backtest sin contar cuántas variantes se probaron.** Cada corrida va a MLflow, y hay que reportar DSR y PBO.
3. **No usar K-fold aleatorio ni `train_test_split(shuffle=True)`** con series financieras. Usar purged/embargoed CV o walk-forward [18].
4. **No usar un universo de acciones "actuales"** (sesgo de supervivencia). Se necesita un universo point-in-time con deslistadas.
5. **No usar fundamentales sin fecha de publicación real** (look-ahead). Hay que guardar `fecha_evento` y `fecha_disponible` por separado.
6. **No evaluar LLMs sobre periodos anteriores a su cutoff.** Cualquier señal de LLM se valida **solo** con datos posteriores al cutoff del modelo y con titulares anonimizados [10][11].
7. **No usar TSFMs (Chronos, TimesFM) como oráculo de precios.** A lo mucho sirven como feature o baseline, y siempre comparados contra la caminata aleatoria con una prueba Diebold-Mariano [13].
8. **No perseguir anomalías de microcaps ni de "trading frictions".** Ahí está el 96% de las que fallan [1], y el ML saca su alfa de ahí [4].
9. **No optimizar decenas de hiperparámetros sobre un solo periodo histórico.** Preferir pocas reglas con justificación económica.
10. **No ignorar costos, impuestos ni el riesgo de ejecución.** Se modelan desde el primer backtest.
11. **No operar opciones 0DTE** ni productos apalancados diarios (ETFs 2x/3x) como vehículo de una estrategia de días a semanas (efecto de decaimiento por volatilidad).
12. **No construir sobre librerías abandonadas** (backtrader, ib_insync, `ta`) ni con licencias problemáticas (mlfinlab).
13. **No comprar cursos, señales ni "bots con IA" con rendimientos mensuales prometidos.** Es [MARKETING] por definición.

---

## 5. Estrategias candidatas para la fase 2 (con hipótesis falsables)

Criterio de aceptación común para las 6 candidatas:

- Out-of-sample walk-forward o CPCV con purga y embargo.
- Costos realistas.
- **DSR > 0.95** considerando todas las pruebas registradas.
- **PBO < 0.2**.
- Sharpe neto mayor que el benchmark (SPY buy & hold o 60/40) **ajustado por riesgo**, o en su defecto una correlación baja con él.
- Paper trading de al menos 3 meses antes de usar dinero real.

### C1. Trend following multi-activo con ETFs (TSMOM con escalamiento por volatilidad)

- **Universo:** 10–20 ETFs líquidos (acciones EE.UU./intl., bonos, oro, commodities, REITs).
- **H1:** una señal de tendencia (retorno de 3–12 meses o cruce de medias) con posición escalada a una volatilidad objetivo obtiene, entre 2005 y 2026 y neta de 5 pb por operación, un Sharpe superior al de la cartera equiponderada estática con la misma volatilidad. **Se rechaza** si la diferencia de Sharpe no es significativa (prueba Jobson-Korkie/Memmel o bootstrap, p < 0.05), o si el resultado depende de una sola ventana de lookback (sensibilidad: el resultado debe sostenerse en la mayoría de las ventanas entre 3 y 12 meses).
- **Base:** [19], considerando la crítica de [20].

### C2. Momentum cross-sectional en sectores/ETFs (rotación sectorial)

- **H2:** ordenar los 11 ETFs sectoriales SPDR por su retorno 12-1 y mantener el top 3, con rebalanceo mensual, supera a SPY en Sharpe neto entre 2000 y 2026. **Se rechaza** si el alfa CAPM no es significativo (t < 2) o si desaparece al cambiar el día de rebalanceo (prueba de robustez al "timing luck").
- **Base:** [2] (momentum es de los temas que replican), [1].

### C3. Control de volatilidad / régimen como overlay de riesgo

- **H3:** reducir la exposición a acciones cuando la volatilidad realizada a 20 días supera su percentil 80 histórico (en expansión) mejora el Sharpe y el max drawdown de SPY sin reducir el CAGR más de 1.5 pp/año (2000–2026, neto). **Se rechaza** si la mejora de Sharpe no es significativa en CPCV o si el resultado depende de 2008 y 2020 (se prueba excluyendo cada crisis).

### C4. Ranking de acciones large-cap con LightGBM sobre factores replicados (experimento, no producción)

- **Universo:** S&P 500 point-in-time con deslistadas. Features: momentum, reversión de 1 mes, volatilidad, liquidez, value y profitability. Horizonte de 5–20 días. Rebalanceo semanal.
- **H4:** el long-only del decil superior según LightGBM supera en Sharpe neto (10 pb por lado) a un ranking lineal simple con los mismos features (baseline tipo z-score promedio). **Se rechaza** si la ganancia frente al baseline lineal no es significativa con DSR, o si PBO > 0.2. Hipótesis nula esperada según [4][5]: el ML no aporta nada en large caps neto de costos.
- **Requisito:** datos point-in-time. Si no los tenemos, C4 se pospone.

### C5. Sentimiento de noticias con LLM (solo como experimento forward)

- **H5:** el score de sentimiento de un LLM con cutoff anterior a la fecha T, aplicado a titulares de T en adelante y anonimizados, predice el retorno anormal de 1–5 días con un IC de rango mayor a 0.02, de forma significativa en al menos 6 meses de datos **forward**. **Se rechaza** si el IC no es significativo o si no supera a un baseline barato (FinBERT o diccionario Loughran-McDonald).
- **Nota:** el backtest histórico **no cuenta como evidencia** [10][11]. Además, la señal se está arbitrando conforme crece la adopción [9].

### C6. PEAD en large/mid caps (prueba de "¿sigue vivo?")

- **H6:** comprar el quintil de sorpresa positiva (SUE o reacción del día del anuncio) y mantener 20–60 días genera un retorno anormal significativo después de 2015, neto de costos. **Hipótesis nula a priori: no** [21]. Vale la pena solo si conseguimos datos de earnings con timestamp confiable.

**Prioridad sugerida:** C1 → C3 → C2 (simples, baratos en datos, robustos) → C4 → C6 → C5 (forward).

---

## 6. Librerías y herramientas (verificado contra PyPI/GitHub el 2026-10-21)

Sobre la columna "Windows":

- "Sí (rueda)" significa que hay wheel `win_amd64` en PyPI.
- "Sí (puro)" significa que es un paquete Python puro o con dependencias que tienen wheels.
- En los casos marcados con WSL/Docker no hay soporte nativo.

### 6.1 Backtesting

| Librería | Versión / fecha | Licencia | Windows | Actividad | Veredicto |
|---|---|---|---|---|---|
| **vectorbt (OSS)** | 1.2.0 / 2026-10-19 | Apache 2.0 + **Commons Clause** (no se puede vender como producto) | Sí (puro, usa numba) | Activo (push 2026-10-19) | **Usar** para la investigación vectorizada. La licencia no afecta el uso personal. |
| vectorbt PRO | Privado, por suscripción (no está en PyPI) | Comercial | Sí | — | Evaluar solo si OSS se queda corto (paralelismo, órdenes limit) |
| **NautilusTrader** | 1.231.0 / 2026-08-02 | LGPL-3.0 | Sí (rueda) | Muy activo (push 2026-10-21) | **Evaluar** para la fase de ejecución event-driven (backtest y live con el mismo código). Curva de aprendizaje alta. |
| backtrader | 1.9.78.123 / **2023-04-19** | GPL-3.0 | Sí (puro) | Sin releases desde 2023, último push ago-2024 | **Evitar** (abandonado de facto) |
| zipline-reloaded | 3.2.0 / 2026-10-18 | Apache-2.0 | Sí (rueda) | Activo (Stefan Jansen) | Evaluar (bueno para factores cross-sectional con pipeline, pero pesado y con bundles de datos rígidos) |
| LEAN / QuantConnect (`lean` CLI) | 1.0.230 / 2026-10-15 | Apache-2.0 | Sí, pero **requiere Docker** | Muy activo | Evaluar (motor robusto, ecosistema C#/Python. Para uso local se necesita Docker Desktop y datos propios. Su nube cobra.) |
| bt | 1.4.1 / 2026-10-10 | MIT | Sí (rueda) | Activo | Evaluar (muy bueno para asignación de activos y rebalanceos, encaja con C1–C3) |
| backtesting.py | 0.6.6 / 2026-07-22 | **AGPL-3.0** | Sí (puro) | Activo | Evitar como núcleo (un solo activo, AGPL). Sirve para prototipos rápidos. |
| Qlib (pyqlib) | 0.9.7 / 2025-08-15 | MIT | Sí (rueda) | Repo activo (push 2026-10-14), pero hace más de 1 año que no saca release en PyPI | Evaluar solo como referencia de pipelines ML. Está orientado a China A-shares y su capa de datos es propietaria. |
| freqtrade | 2026.9 / 2026-09-29 | GPL-3.0 | Sí (mejor con Docker/WSL) | Muy activo | Evitar (solo cripto, fuera de alcance) |

### 6.2 Datos y almacenamiento

| Herramienta | Versión / fecha | Licencia | Windows | Veredicto |
|---|---|---|---|---|
| **DuckDB** | **2.0.0 / 2026-10-21 (salió hoy)**; última 1.x: 1.5.6 / 2026-09-28 | MIT | Sí (rueda) | **Usar.** Fijar `duckdb==1.5.*` hasta que 2.0 tenga 1–2 patch releases (cambia el formato de almacenamiento por defecto, el parser y la C API según la preview de v2.0 [32]). |
| DuckLake | Extensión de DuckDB, repo activo (push 2026-10-21), sin releases en GitHub | MIT | Sí (vía DuckDB) | Evaluar (lakehouse con catálogo SQL. Atractivo para tener time travel en datasets, pero es joven). |
| **Parquet (pyarrow)** | pyarrow 26.0.0 / 2026-10-09 | Apache-2.0 | Sí (rueda) | **Usar** como formato canónico, particionado por fecha y símbolo |
| **Polars** | **2.0.0 / 2026-10-06** (1.44.2 en sep-2026) | MIT | Sí (el binario viene en un paquete runtime aparte) | **Usar**, fijando la versión mayor (2.0 es un salto mayor y puede romper APIs). |
| pandas | 3.0.6 / 2026-09-17 | BSD-3 | Sí (rueda) | Usar para interoperar (muchas libs lo exigen). pandas 3.0 trae copy-on-write y strings con Arrow, así que hay que verificar compatibilidad. |
| Apache Iceberg (pyiceberg) | 0.12.0 / 2026-09-01 | Apache-2.0 | Sí (rueda) | Evitar por ahora (sobreingeniería para un solo usuario y una sola máquina) |
| Delta Lake (deltalake / delta-rs) | 1.6.6 / 2026-09-24 | Apache-2.0 | Sí (rueda) | Evaluar solo si DuckLake no convence |
| ArcticDB | 6.28.1 / 2026-10-20 | **BSL 1.1** (gratis fuera de producción; producción requiere licencia; cada versión pasa a Apache unos 2 años después) | Sí (rueda) | Evaluar con cuidado: es excelente para series de tiempo versionadas, pero hay que confirmar si el uso personal cuenta como "producción" según la licencia. |
| QuestDB (cliente Python) | 5.0.0 / 2026-07-27 | Apache-2.0 | Sí (el servidor corre en Java nativo) | Evitar (pensado para ticks y alta frecuencia; nuestro caso es diario) |
| TimescaleDB | — (extensión de PostgreSQL) | Apache-2.0 (core) / TSL (funciones avanzadas) | Hay instalador para Windows [NO VERIFICADO para 2026] | Evitar (requiere operar un servidor; DuckDB alcanza) |
| ClickHouse (clickhouse-connect 1.11.0 / 2026-10-16) | — | Apache-2.0 | **Servidor sin soporte nativo en Windows** (WSL/Docker) [NO VERIFICADO para 2026] | Evitar |

### 6.3 Features, ML y portafolio

| Librería | Versión / fecha | Licencia | Windows | Veredicto |
|---|---|---|---|---|
| **LightGBM** | 4.7.0 / 2026-07-18 | MIT | Sí (rueda) | **Usar** (modelo principal para datos tabulares; la CPU basta) |
| XGBoost | 3.4.1 / 2026-08-15 | Apache-2.0 | Sí (rueda, CUDA incluido) | Usar como segunda opinión |
| CatBoost | 1.2.10 / 2026-02-18 | Apache-2.0 | Sí (rueda) | Evaluar |
| **scikit-learn** | 1.9.1 / 2026-09-10 | BSD-3 | Sí (rueda) | **Usar** (pipelines y baselines lineales) |
| **PyTorch** | 2.14.1 / 2026-09-30 | BSD/Apache | Sí. **Para la RTX 5080 (sm_120) hay que instalar desde el índice `cu130` o `cu132`** (`download.pytorch.org/whl/cu130`). La rueda de PyPI en Windows es solo CPU, `cu126` no soporta Blackwell y `cu128` se quedó en 2.11. Blackwell tiene soporte estable desde 2.7 + CUDA 12.8 [33]. Validar con `torch.cuda.get_arch_list()`, que debe incluir `sm_120`. | Evaluar (solo si llegamos a C5 o a redes; para nuestros datos el GPU casi no hace falta) |
| statsmodels | 0.15.0 / 2026-08-27 | BSD-3 | Sí (rueda) | Usar (pruebas estadísticas, HAC) |
| arch | 8.0.0 / 2025-10-21 | NCSA | Sí (rueda) | Usar (GARCH, bootstrap estacionario y **SPA/StepM** para pruebas de múltiples estrategias) |
| Optuna | 5.0.0 / 2026-09-07 | MIT | Sí (puro) | Usar **con moderación** (cada trial cuenta como prueba en el DSR) |
| mlfinlab (Hudson & Thames) | Ya no está en PyPI público; repo GitHub sin push desde 2023-10 | **Todos los derechos reservados / comercial** (la licencia cambió de BSD a propietaria) [34] | — | **Evitar.** Implementar purged K-fold, CPCV, triple-barrier y DSR por nuestra cuenta (son ~300 líneas) o tomar implementaciones de skfolio. |
| **skfolio** | 1.9.10 / 2026-10-21 | BSD-3 | Sí (puro) | **Usar** (optimización de portafolio con API de sklearn; incluye CombinatorialPurgedCV) |
| Riskfolio-Lib | 7.4.0 / 2026-10-04 | BSD-3 | Sí (rueda) | Evaluar (más modelos de riesgo; skfolio basta para empezar) |
| **pandas_market_calendars** | 5.5.0 / 2026-10-05 | MIT | Sí (puro) | **Usar** (calendarios NYSE, BMV y otros) |
| exchange_calendars | 4.13.2 / 2026-03-10 | Apache-2.0 | Sí (puro) | Alternativa válida (la usa zipline) |
| ta (bukosabino) | 0.11.0 / **2023-11-02** | MIT | Sí (puro) | Evitar (sin release desde 2023). Los indicadores se escriben en Polars en pocas líneas. |
| pandas-ta | 0.4.71b0 / 2025-09-14 (beta, 1 mantenedor) | No queda claro (enlace a pandas-ta.dev) | Sí (puro) | **Evitar.** El repo `twopirllc/pandas-ta` responde 404 en GitHub hoy, la licencia es ambigua y no hay releases desde hace 13 meses. |
| chronos-forecasting / timesfm | 2.3.2 (2026-09-08) / 3.0.2 (2026-09-09) | Apache-2.0 | Sí (puro, requiere torch) | Evaluar solo como baseline (ver E19 y E20) |
| empyrical-reloaded / pyfolio-reloaded / alphalens-reloaded | 0.7.0 / 0.10.0 / 0.5.0 (oct-2026) | Apache-2.0 | Sí (puro) | Usar alphalens para evaluar factores (IC y quantiles) y empyrical para métricas |
| quantstats | 0.0.86 / 2026-09-27 | Apache-2.0 | Sí (puro) | Usar para reportes HTML rápidos |

### 6.4 Experimentos y orquestación

| Herramienta | Versión / fecha | Licencia | Windows | Veredicto |
|---|---|---|---|---|
| **MLflow** | 3.17.2 / 2026-10-21 | Apache-2.0 | Sí (puro) | **Usar** en modo local (backend SQLite y artefactos en disco). Registrar **cada** corrida para alimentar el DSR. |
| DVC | 3.67.1 / 2026-03-31 | Apache-2.0 | Sí | Evaluar para versionar datasets (o usar DuckLake o snapshots de Parquet con hash) |
| Aim | 3.29.1 / 2025-05-08 | Apache-2.0 | Soporte limitado en Windows [NO VERIFICADO] | Evitar (MLflow cubre lo mismo) |
| **Task Scheduler de Windows** | — | — | Nativo | **Usar** en la fase 1 (descargas diarias con scripts idempotentes) |
| Dagster | 1.13.26 / 2026-10-09 | Apache-2.0 | Sí (puro) | Evaluar para la fase 2 (assets, linaje y particiones por fecha; encaja con un Data Architect) |
| Prefect | 3.9.0 / 2026-10-21 | Apache-2.0 | Sí (puro) | Alternativa a Dagster. Elegir uno, no los dos. |

### 6.5 Ejecución (brokers)

| Librería | Versión / fecha | Licencia | Windows | Veredicto |
|---|---|---|---|---|
| **ib_async** | 2.1.0 / 2025-12-08 (repo activo, push 2026-10-15) | BSD-2 | Sí (puro, requiere TWS o IB Gateway) | **Usar** para IBKR |
| ib_insync | 0.9.86 / 2023-07-02 | BSD-2 | — | **Evitar** (repo **archivado**; ib_async es su sucesor) |
| IBKR TWS API oficial (ibapi) | Stable **1050.02 (2026-09-09)**, Latest 1051.01 (2026-09-29), descarga desde IBKR [35] | Licencia no comercial de IB | Sí | Usar solo vía ib_async o si se necesita algo de bajo nivel. **No usar el paquete `ibapi` de PyPI** (9.81.1, de 2020, no es oficial). |
| **alpaca-py** | 0.44.0 / 2026-08-11 | Apache-2.0 | Sí (puro) | Usar para paper trading y para acciones de EE.UU. sin comisión (verificar si una cuenta desde México es elegible) |

**Stack propuesto (fase 1–2):** `pyarrow/Parquet + DuckDB 1.5.x + Polars 2.x (con pandas 3 para interoperar) + pandas_market_calendars + LightGBM/scikit-learn/statsmodels/arch + skfolio + vectorbt OSS o bt + alphalens/empyrical + MLflow local + Task Scheduler → Dagster + ib_async/alpaca-py`. Además, un módulo propio con `purged_kfold`, `cpcv`, `deflated_sharpe` y `pbo`.

---

## 7. Incertidumbres abiertas

- **DuckDB 2.0** salió hoy. No hay experiencia de la comunidad todavía. Que DuckLabs se integre a AWS es [NO VERIFICADO] (lo encontré en un newsletter de MotherDuck, sep-2026).
- **Arranque de 23 h** (Nasdaq y NYSE Arca, 6-dic-2026): depende de que los SIP estén listos y podría retrasarse.
- **PEAD:** la literatura está dividida (2022 contra 2025).
- **El texto exacto de E10** ("menos del 1%") y **la fecha exacta del retiro de la Order Competition Rule** no se verificaron contra la fuente primaria.
- **Licencia de ArcticDB** para uso personal: hay que confirmar qué cuenta como "producción".
- **Polars 2.0 y pandas 3.0** son saltos mayores. Hay que validar compatibilidad con vectorbt, alphalens y skfolio antes de fijar versiones.
- **Elegibilidad de Alpaca** para residentes en México: no se verificó.

---

## 8. Fuentes

1. Hou, K., Xue, C., Zhang, L. (2020). "Replicating Anomalies." *Review of Financial Studies* 33(5), 2019–2133. https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2019-2133..html
2. Jensen, T.I., Kelly, B., Pedersen, L.H. (2023). "Is There a Replication Crisis in Finance?" *Journal of Finance* 78(5), 2465–2518. DOI 10.1111/jofi.13249. https://www.nber.org/papers/w28432 ; https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf
3. McLean, R.D., Pontiff, J. (2016). "Does Academic Research Destroy Stock Return Predictability?" *Journal of Finance* 71(1). https://rpc.cfainstitute.org/research/cfa-digest/2016/06/does-academic-research-destroy-stock-return-predictability-digest-summary
4. Avramov, D., Cheng, S., Metzker, L. (2023). "Machine Learning vs. Economic Restrictions: Evidence from Stock Return Predictability." *Management Science* 69, 2587–2619. https://papers.ssrn.com/abstract=3450322
5. CUHK Business School, resumen de [4] (cifras de 62%, 68% y 80%). https://cbk.bschool.cuhk.edu.hk/the-limitations-of-using-ai-to-pick-stocks/
6. Barber, B., Lee, Y.-T., Liu, Y.-J., Odean, T., Zhang, K. (2020). "Learning, Fast or Slow." *Review of Asset Pricing Studies* 10(1), 61–93. https://ideas.repec.org/a/oup/rasset/v10y2020i1p61-93..html
7. Barber, B., Lee, Y.-T., Liu, Y.-J., Odean, T. (2014). "The cross-section of speculator skill: Evidence from day trading." *Journal of Financial Markets* 18. https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf
8. Chague, F., De-Losso, R., Giovannetti, B. (2019/2020). "Day Trading for a Living?" SSRN 3423101. https://repositorio.fgv.br/items/e87d04fc-4b4c-4a56-ab5a-1c84c1afde1b/full
9. Lopez-Lira, A., Tang, Y. "Can ChatGPT Forecast Stock Price Movements? Return Predictability and Large Language Models." arXiv 2304.07619 (v6, oct-2025). https://arxiv.org/html/2304.07619v6
10. Lopez-Lira, A., Tang, Y., Zhu, M. (2025). "The Memorization Problem: Can We Trust LLMs' Economic Forecasts?" SSRN 5217505. https://papers.ssrn.com/abstract=5217505
11. Gao, Jiang, Yan (dic-2025). "A Test of Lookahead Bias in LLM Forecasts." arXiv 2512.23847. https://arxiv.org/abs/2512.23847
12. Benhenda (ene-2026). "Look-Ahead-Bench." arXiv 2601.13770. https://arxiv.org/abs/2601.13770 ; también Glasserman & Lin (2023), arXiv 2309.17322. https://arxiv.org/abs/2309.17322
13. Noguer i Alonso, M., Franklin, R.P. (25-jun-2026). "Pretrained Time-Series Foundation Models for Financial Return Forecasting." arXiv 2606.27100. https://arxiv.org/abs/2606.27100
14. Łaniewski, Ślepaczuk (2025). Chronos en S&P 500 / Nasdaq-100, ISD 2025. https://isd2025.fon.bg.ac.rs/wp-content/uploads/ISD_2025_camera_ready_265.pdf
15. Bailey, D.H., López de Prado, M. (2014). "The Deflated Sharpe Ratio." *Journal of Portfolio Management* 40(5). https://papers.ssrn.com/abstract=2460551
16. Bailey, D.H., Borwein, J., López de Prado, M., Zhu, Q.J. (2017). "The Probability of Backtest Overfitting." *Journal of Computational Finance* 20(4). https://papers.ssrn.com/abstract=2326253
17. Gu, S., Kelly, B., Xiu, D. (2020). "Empirical Asset Pricing via Machine Learning." *Review of Financial Studies* 33(5), 2223–2273. https://papers.ssrn.com/abstract=3159577
18. López de Prado, M. (2018). *Advances in Financial Machine Learning*. Wiley. Caps. 7 (purged/embargoed CV) y 12 (CPCV).
19. Moskowitz, T., Ooi, Y.H., Pedersen, L.H. (2012). "Time Series Momentum." *Journal of Financial Economics* 104(2), 228–250.
20. Huang, D., Li, J., Wang, L., Zhou, G. (2020). "Time Series Momentum: Is It There?" *Journal of Financial Economics* 135(3), 774–794. https://ink.library.smu.edu.sg/lkcsb_research/6550
21. Martineau, C. (2022). "Rest in Peace Post-Earnings Announcement Drift." *Critical Finance Review* 11(3-4), 613–646. https://cfr.ivo-welch.info/published/papers/martineau2021rest.pdf
22. UCLA Anderson Review. "Is Post-Earnings Announcement Drift a Thing Again?" https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again/
23. Jegadeesh, N. (1990). "Evidence of Predictable Behavior of Security Returns." *JF* 45(3); Jegadeesh, N., Titman, S. (1993). "Returns to Buying Winners and Selling Losers." *JF* 48(1). [Citas de memoria, no consultadas en esta sesión]
24. SEC, comunicado 2024-62 (T+1, cumplimiento a partir del 28-may-2024). https://www.sec.gov/news/press-release/2024-62
25. Troutman Pepper (29-abr-2026). "Nasdaq 23-Hour Equity Trading Proposal Approved by SEC." https://www.troutman.com/insights/nasdaq-23-hour-equity-trading-proposal-approved-by-sec/
26. Simpson Thacher (29-abr-2026). "Looking Ahead to Extended Trading: SEC Approves Nasdaq's 23/5 Trading Proposal." https://www.stblaw.com/about-us/publications/view/2026/04/29/looking-ahead-to-extended-trading-sec-approves-nasdaq-s-23-5-trading-proposal
27. Euronews (18-ago-2026). "Nasdaq confirms 23-hour trading from December." https://www.euronews.com/2026/08/18/nasdaq-confirms-23-hour-trading-from-december-with-new-overnight-session
28. NYSE (25-oct-2024). Plan de 22 h en NYSE Arca. https://www.businesswire.com/news/home/20241025235193/en/ ; resumen 2026 sobre 24X y Blue Ocean (fuente secundaria). https://daytradingtoolkit.com/market-insights/extended-trading-hours-23-hour-stock-market-day-traders
29. Cboe (ene-2026). "Cboe Global Markets Reports Trading Volume for December and Full Year 2025." https://ir.cboe.com/news/news-details/2026/Cboe-Global-Markets-Reports-Trading-Volume-for-December-and-Full-Year-2025/
30. Cboe Insights. "SPX 0DTE Options Jump to Record 62% Share in August." https://www.cboe.com/insights/posts/spx-0-dte-options-jump-to-record-62-share-in-august
31. Global Trading. "SEC takes hatchet to payment for order flow, best execution proposals and 12 more rules." https://www.globaltrading.net/?p=38776
32. DuckDB (02-sep-2026). "Try DuckDB v2.0-alpha." https://duckdb.org/2026/09/02/try-duckdb-20-alpha ; PyPI duckdb 2.0.0 (2026-10-21). https://pypi.org/project/duckdb/
33. Foros de PyTorch (respuestas del staff): "Pytorch support for sm120". https://discuss.pytorch.org/t/pytorch-support-for-sm120/216099 ; índice de wheels: https://download.pytorch.org/whl/cu130/torch/ (consultado el 2026-10-21: 2.14.1 tiene wheels win_amd64 para cu126, cu130 y cu132; cu128 llega hasta 2.11.0).
34. Discusión de QuantConnect sobre mlfinlab y su licencia. https://www.quantconnect.com/forum/discussion/16833/mlfinlab-where-is-the-hudson-amp-thames-lean-engine/ ; fork famlafl (aclara el "all rights reserved"). https://pypi.org/project/famlafl/
35. Página de descarga de la TWS API de IBKR (consultada el 2026-10-21). https://download2.interactivebrokers.com/installers/tws-api/index.html
36. Metadatos de PyPI (JSON API `https://pypi.org/pypi/<paquete>/json`) y GitHub API (`https://api.github.com/repos/<repo>`) consultados el 2026-10-21 para todas las versiones, fechas, licencias, wheels de Windows, estado de archivado y último push de la sección 6. Repos clave: https://github.com/polakowo/vectorbt , https://github.com/nautechsystems/nautilus_trader , https://github.com/mementum/backtrader , https://github.com/microsoft/qlib , https://github.com/ib-api-reloaded/ib_async , https://github.com/erdewit/ib_insync (archivado) , https://github.com/man-group/ArcticDB , https://github.com/duckdb/ducklake
