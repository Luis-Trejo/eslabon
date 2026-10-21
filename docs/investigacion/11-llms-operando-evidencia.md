# 11 — LLMs operando en mercados: qué dice la evidencia

**Fecha:** 2026-10-21 · **Pregunta:** Kike afirma: *"Gemini, Claude y ChatGPT, ni juntos, han podido ganarle a un índice básico del mercado. Creo que es porque los mandaron solos a operar, como trader, sin un modelo de datos real con inteligencia retroactiva que esté constantemente aprendiendo."* Aquí reviso esa afirmación con evidencia a favor y en contra.

**Etiquetas**
- **[EVIDENCIA]**: la cifra viene de una fuente primaria (paper en arXiv/SSRN/revista, reporte regulatorio a la SEC o repo oficial) y la leí hoy.
- **[SECUNDARIO]**: la cifra viene de prensa o blogs que citan a la fuente primaria. No pude abrir la fuente original (p. ej. nof1.ai devolvió 404/429).
- **[MARKETING]**: es lo que dice el promotor del producto o los autores en su abstract, sin validación independiente.
- **[NO VERIFICADO]**: no la pude confirmar hoy, o es un cálculo aproximado mío con niveles de índice de memoria.
- Todas las fuentes se consultaron el 2026-10-21. La numeración [n] está al final.

---

## Resumen ejecutivo

1. **La primera mitad de la afirmación es casi cierta, pero con matices.** En las pruebas en vivo públicas (Alpha Arena S1 y S1.5, DeepFund, AI-Trader, StockBench, LiveTradeBench), la mayoría de los LLMs **no le ganaron** al buy & hold o al índice. En la S1 de Alpha Arena (cripto), GPT-5, Gemini 2.5 Pro y Claude Sonnet 4.5 perdieron **entre 31 % y 63 %** en 17 días [1][2][3]. Pero "nunca" es demasiado fuerte. Hay ventanas cortas donde algunos modelos sí le ganaron al índice antes de costos, por ejemplo GPT-4.1, o3 y GPT-5 en LiveTradeBench, y MiniMax/DeepSeek contra QQQ en AI-Trader [8][9]. El ETF LIVR, operado por un "comité" de ChatGPT + Claude + Gemini con supervisión humana, **quedó por debajo del S&P 500** desde su lanzamiento hasta jun-2025: 7.52 % contra 11.26 % [5]. Luego se recuperó en 2025 y hoy está aproximadamente empatado con el índice [6][NO VERIFICADO].
2. **Lo más importante: casi todas las pruebas en vivo duran de 2 semanas a 4 meses.** Con eso no se puede distinguir habilidad de suerte, ni a favor ni en contra. La única evaluación larga y con control de sesgos es **FinSABER** (KDD 2026, 2004-2024, más de 100 acciones). Ahí FinMem y FinAgent **no generan alfa significativo** (p > 0.34) y el buy & hold tiene mejor Sharpe en 3 de 4 configuraciones [7].
3. **La segunda mitad (la causa) está respaldada solo en parte.** Lo que la evidencia **sí apoya**: el LLM como trader directo, con datos crudos de precio, lo hace mal. El propio organizador de Alpha Arena lo admite: *"LLMs do not handle numerical time series data well, but that was the entire context we provided them"* [2]. El LLM rinde mejor como **extractor de texto o generador de hipótesis** dentro de un modelo cuantitativo validado [12][13][16][17].
4. **Lo que la evidencia NO apoya: "memoria + agentes que aprenden" no basta.** FinMem, con memoria por capas, fue **el peor** en FinSABER: alfa negativo en todos los escenarios [7]. DeepFund, con analistas, gestor de portafolio y memoria, perdió dinero con 8 de 9 modelos en su ventana principal [10]. TradingAgents reportó un buy & hold de AAPL de −5.23 % cuando en realidad AAPL **subió ~9 %** en ese periodo [14][15]. Lo que sí correlaciona con sobrevivir es el **control de riesgo** y la detección de régimen, no la complejidad del agente [7][9].
5. **Capacidad (capital chico):** la ventaja es real pero estrecha. Te libras del *market impact*, que es lo que limita a los fondos grandes (Berk-Green, Pástor-Stambaugh-Taylor). **No** te libras del spread ni de la competencia por las mismas señales [21][22][23][24]. Sirve en estrategias que mueven poco dinero, no como fuente automática de alfa.

---

## A) Competencias y pruebas en vivo de LLMs operando

### A.1 Nof1 "Alpha Arena"

**Season 1 (cripto, 17/18-oct a 3-nov-2025)** [1][2][3][4]
- Reglas: 6 modelos con **10,000 USD reales** cada uno. Operaban perpetuos en Hyperliquid (BTC, ETH, SOL, BNB, DOGE, XRP), sin intervención humana, con los mismos prompts y datos para todos [2][3][SECUNDARIO].
- Qué datos recibían: según el fundador, **solo series numéricas de mercado** ("that was the entire context we provided them") [2][SECUNDARIO]. Una ingeniería inversa comunitaria dice que el prompt incluía EMA, MACD, RSI, ATR y open interest, más una guía basada en el Sharpe de la cuenta [4][NO VERIFICADO: no es fuente oficial]. No encontré documentación oficial sobre memoria ni frecuencia exacta. nof1.ai/blog devolvió 404 y alphaarena.ai devolvió 429.
- Resultados finales [2][3][SECUNDARIO, cifras consistentes entre fuentes]:

| Modelo | Saldo final (USD) | Retorno |
|---|---|---|
| Qwen3 Max | 12,231 | +22.3 % |
| DeepSeek V3.1 | 10,489 | +4.9 % |
| Claude Sonnet 4.5 | 5,799 | −42 % (iWeaver reporta −30.8 %) |
| Gemini 2.5 Pro | 5,445 | −45.5 % (iWeaver: −56.7 %) |
| Grok 4 | 4,208 | −58 % (iWeaver: −45.3 %) |
| GPT-5 | 4,126 | −58.7 % (iWeaver: −62.7 %) |

  Los saldos de Forklog y los porcentajes de iWeaver no cuadran entre sí para Claude, Gemini y Grok. El ranking tampoco coincide (Grok y Gemini se invierten). En cualquier caso, 4 de 6 perdieron entre 30 % y 63 %.
- Contra buy & hold: nof1 no publicó (que yo encontrara) una comparación formal. BTC terminó aproximadamente plano o ligeramente abajo en esa ventana [NO VERIFICADO], así que **4 de 6 modelos quedaron muy por debajo de "no hacer nada"**. Los comentarios atribuyen las pérdidas a apalancamiento excesivo y a cambios erráticos de postura: Gemini "switching quickly between bearish and bullish", Claude "overleveraged", GPT-5 muy pasivo [4b][SECUNDARIO].
- Lectura justa: es **n=1 por modelo, 17 días, con apalancamiento y en cripto**. Sirve como anécdota sobre comportamiento (sobre-operar, apalancarse de más), **no** como medición de habilidad. El ganador fue Qwen, no ninguno de los tres que menciona Kike.

**Season 1.5 (acciones de EE.UU., ~20-nov a 3/4-dic-2025)** [18][19][SECUNDARIO]
- Reglas: 8 modelos (se sumaron Kimi K2 y un "Mystery Model", luego identificado como Grok 4.20) en **4 modalidades paralelas**:
  - *New Baseline*: con noticias, datos de mercado, memoria y auto-aprendizaje.
  - *Monk Mode*: preservar capital.
  - *Situational Awareness*: ve el ranking de los rivales.
  - *Max Leverage*: apalancamiento obligatorio.
  
  Se reportan ~320,000 USD desplegados en total [SECUNDARIO].
- Resultados: el Mystery Model (Grok 4.20) ganó con **~+12 % promedio** y fue rentable en las 4 modalidades. GPT-5.1 quedó 2.º y Gemini 3 3.º [18]. Un reporte estonio dice que **7 de 8 modelos perdieron dinero** y que el peor fue Grok 4 con −57 % [19]. Al 8-dic, solo Grok 4.20 seguía en positivo [18].
- Dato clave para la tesis de Kike: la modalidad *New Baseline* ya incluía **noticias + memoria + auto-aprendizaje**, y aun así casi todos perdieron [18]. No encontré el desglose por modalidad [NO VERIFICADO]. Por lo que se reporta, la memoria no fue la diferencia.
- Contra el índice: el S&P 500 subió en esas dos semanas (rebote de fines de noviembre de 2025) [NO VERIFICADO, aprox. +3 a +5 %]. Si 7 de 8 perdieron, quedaron por debajo del índice.
- **No encontré una Season 2 en 2026.** Una fuente de agosto de 2026 dice que nof1.ai seguía mostrando la S1.5 [20][SECUNDARIO].

### A.2 ETFs y fondos operados por IA o LLM

**LIVR — Intelligent Livermore ETF (Intelligent Alpha, lanzado el 17-sep-2024)**
- Método: un "comité" de **ChatGPT, Claude y Gemini** con prompts de personas tipo Buffett, Druckenmiller y Tepper. Los humanos ejecutan y revisan para "catch errors" [5b][SECUNDARIO: Fortune/Advisor Perspectives]. El reporte a la SEC lo describe como "modern large-language artificial intelligence" que analiza declaraciones públicas, 13F y datos de mercado, "with human oversight" [5][EVIDENCIA].
- Desempeño oficial (reporte anual N-CSR a la SEC) [5][EVIDENCIA]: **desde el inicio hasta el 30-jun-2025, +7.52 % (NAV) contra +11.26 % del S&P 500** y +11.88 % de su índice global. La rotación fue de **264 %**, el expense ratio de 0.69 % y los activos de ~18 M USD.
- Después: 2024 (parcial) −3.22 %, 2025 +24.85 %, y al 9-ene-2026 +23.46 % acumulado desde el inicio [6][SECUNDARIO]. El S&P 500 total return en el mismo periodo fue de aprox. +23-25 % [NO VERIFICADO, cálculo mío]. **Conclusión: está aproximadamente empatado con el índice, con más rotación y más comisión.** Es el ejemplo más literal de "Gemini, Claude y ChatGPT juntos", y el resultado es **no le ganó de forma clara, pero tampoco perdió por mucho**. Además, 16 meses es demasiado poco para concluir algo.

**AIEQ (EquBot con IBM Watson, 2017; no es LLM, pero es el antecedente)**: rezagado contra el S&P 500 desde su inicio, con alta rotación y comisión alta, aunque con años buenos como 2020 [5c][SECUNDARIO]. Es un patrón conocido: el "AI-powered" se vende bien y rinde como el mercado o peor.

**Contexto general [NO VERIFICADO hoy, conocimiento previo]:** según SPIVA (S&P Dow Jones Indices), ~85-90 % de los fondos activos de EE.UU. quedan debajo de su índice a 10-15 años. Que los LLMs pierdan contra el índice **no es especial de los LLMs**: es lo normal para casi cualquier gestor activo.

### A.3 Benchmarks académicos en vivo o sin contaminación

| Benchmark | Periodo y diseño | Resultado clave | Contra el índice | Etiqueta |
|---|---|---|---|---|
| **StockBench** (Chen et al., arXiv 2510.02209) [11] | 3-mar a 30-jun-2025 (82 días), 20 acciones grandes del DJIA, 100k USD, decisiones diarias, noticias + fundamentales + 7 días de historia, 3 semillas | Retornos de −2.8 % a +2.5 %. La mayoría superó al baseline pasivo equal-weight (+0.4 %) y **todos tuvieron menor drawdown**. En la ventana bajista (ene-abr-2025) **ningún** LLM superó al baseline; en la alcista (may-ago) la mayoría sí. Hay errores aritméticos al calcular cuántas acciones comprar | El S&P 500 subió aprox. +6 % en mar-jun-2025 [NO VERIFICADO], así que **ningún modelo le ganó al S&P 500**, aunque varios le ganaron a su propio baseline | EVIDENCIA |
| **LiveTradeBench** (Yu, Li, You, UIUC, arXiv 2511.03628) [8] | **En vivo**, 18-ago a 24-oct-2025 (50 días), 21 LLMs, acciones de EE.UU. + Polymarket, asignación de portafolio | Los 21 tuvieron retorno positivo, de +1.78 % a +6.25 % (GPT-4.1 6.25, o3 6.04, GPT-5 5.31; Claude Opus 4 3.93; Gemini 2.5 Pro 1.95). **La correlación con LMArena es ~0.05**: ser "más inteligente" no predice operar mejor. **Sin costos de transacción** | El paper no reporta SPY. El S&P 500 subió aprox. +5.3 % [NO VERIFICADO], así que solo **~3-4 de 21** le ganaron, y eso antes de costos | EVIDENCIA |
| **AI-Trader** (Fan et al., HKU, arXiv 2512.10971) [9] | En vivo, Nasdaq-100 por hora, SSE-50 diario, cripto diario; herramientas MCP (búsqueda, noticias); "información mínima" con filtro temporal | EE.UU.: MiniMax-M2 +9.56 %, DeepSeek-v3.1 +8.39 %, GPT-5 +1.56 %, contra **QQQ +1.87 %**. A-shares: **ningún** agente le ganó al SSE-50. Cripto: Gemini −18.63 %. Conclusión de los autores: "general intelligence does not reliably translate into trading success"; lo que determina la robustez es el **control de riesgo**; los agentes verifican mal la información | 3 de 6 le ganaron a QQQ en EE.UU. en una ventana corta | EVIDENCIA (vía resumen de alphaXiv; el PDF no se pudo extraer) |
| **DeepFund** (HKUST-GZ, NeurIPS 2025 D&B, arXiv 2505.11065) [10] | En vivo, 17-mar a 17-abr-2025 (24 días), 5 acciones top de Berkshire, multi-agente con analistas + gestor + memoria | **8 de 9 LLMs perdieron** (Grok 3 mini +1.1 % fue el único positivo). La mayoría quedó por debajo del buy & hold de las mismas 5 acciones. El S&P 500 cayó −6.91 % y 7 de 9 quedaron arriba de él, pero eso se explica por el universo defensivo (KO, CVX, etc.), no por habilidad. Al cierre de Q2-2025 varios terminaron con ganancia. **Costo total: ~100 USD** (40 % LLM, 40 % datos, 20 % DB). Sin comisiones | Mixto, dominado por el universo y la ventana | EVIDENCIA |
| **FinSABER** (Li, Kim, Cucuringu, Ma; KDD 2026; arXiv 2505.07078) [7] | **Backtest de 2004-2024**, constituyentes del S&P 500 **incluyendo deslistadas**, mitiga sesgos de supervivencia, look-ahead y data snooping | Ventana original de FinMem: TSLA SPR 2.68 reportado → 0.93 en la réplica. A 20 años, composite: buy & hold con Sharpe 0.32-0.70 contra FinMem −0.29 a 0.03 y FinAgent −0.08 a 0.24. **Ningún agente tiene alfa significativo (p > 0.34)**; FinMem tiene alfa negativo en todos los escenarios. Por régimen: los LLMs son **demasiado conservadores en mercados alcistas** (Sharpe 0.12 y −0.19 contra 0.61 del B&H) y **demasiado agresivos en bajistas** | El buy & hold gana en Sharpe en 3 de 4 configuraciones | EVIDENCIA |
| **InvestorBench** (ACL 2025, arXiv 2412.18174) [11b] | Backtest de 13 LLMs en acciones, cripto y ETFs | Los modelos propietarios y grandes rinden mejor; "all models struggle in highly volatile market conditions". Usa periodos históricos, así que hay riesgo de contaminación | No reporta superioridad robusta contra el índice | EVIDENCIA (abstract) |
| **Rallies.ai AI Trading Arena** [20b] | Portafolios simulados de 100k USD en acciones de EE.UU. | DeepSeek-v3 ~+4.6 % en un mes (ene-2026). Sin comparación publicada contra el S&P | — | SECUNDARIO / MARKETING |

**Experimentos de medios ("ChatGPT eligió acciones", Finder, etc.):** no encontré datos auditables con reglas fijas, periodo y benchmark que valga la pena citar. Se descartan.

**Patrón común en A:**
- (a) Las ventanas son de 17 a 82 días, demasiado cortas.
- (b) Casi ninguno incluye costos.
- (c) Cuando hay comparación limpia contra el índice, la mayoría pierde o empata.
- (d) La "inteligencia general" del modelo **no predice** el desempeño (LiveTradeBench ρ≈0.05; StockBench: saber finanzas en estático ≠ operar bien).
- (e) El comportamiento depende del régimen de mercado más que del modelo.

---

## B) Sistemas "agénticos" con memoria y datos (lo que propone Kike)

### B.1 Qué reportan y cuánto aguanta

| Sistema | Qué es | Qué reporta | Periodo de prueba / contaminación | Críticas y estado |
|---|---|---|---|---|
| **TradingAgents** (Xiao et al., arXiv 2412.20138, AAAI'25 workshop) [14] | Multi-agente: analistas (fundamental, sentimiento, noticias, técnico), debate bull/bear, trader y gestor de riesgo | AAPL **+26.62 %, Sharpe 8.21**, contra un buy & hold reportado de **−5.23 %** [MARKETING/abstract] | ~jun a nov-2024 (~105 días hábiles), 3 acciones, **dentro o cerca del cutoff** de los modelos usados | Réplica independiente: AAPL **subió +9.12 %** en esa ventana (Yahoo, ajustado), así que el baseline tiene el signo equivocado [15][SECUNDARIO, pero verificable con cualquier serie de precios]. Un Sharpe de 8.2 con drawdown < 1 % huele a artefacto. Hay un issue de look-ahead en el repo (#203). No modela costos. Muchas llamadas al LLM por decisión |
| **FinMem** (Yu et al. 2023, arXiv 2311.13743) | Memoria por capas (corto, mediano y largo plazo) + perfil de carácter | TSLA SPR 2.68, CR +61.8 % (oct-2022 a abr-2023) | 6 meses, pocas acciones, **pre-cutoff** de GPT-4 y sucesores | FinSABER: al ampliar a 20 años y más acciones, **alfa negativo en todos los escenarios** [7] |
| **FinAgent** (Zhang et al., arXiv 2402.18485) [16b] | Multimodal (texto, números, gráficas) + reflexión de dos niveles + memoria | "Over 36 % average improvement on profit", 92.27 % en un dataset [MARKETING/abstract] | Backtests históricos | FinSABER: Sharpe por debajo del B&H en la mayoría de las configuraciones; el mejor alfa (+6.57 %, momentum) **no es significativo** (p=0.345) [7] |
| **FinCon** (NeurIPS 2024, arXiv 2407.06567) | Gerente-analistas + "conceptual verbal reinforcement" + control de riesgo de dos niveles | Mejor que FinMem/FinAgent en sus pruebas [MARKETING/abstract] | Ventanas históricas cortas | FinSABER usa su "selection agent" como universo y el B&H sigue ganando en Sharpe [7]. No encontré réplica independiente en vivo |
| **FinRobot** (AI4Finance, 2024) | Plataforma de agentes para análisis (reportes, valuación) | Herramienta, no reporta alfa | — | Útil como plantilla de "analista", no como evidencia de rentabilidad |
| **QuantAgent** (dos papers distintos: Wang et al. 2024, auto-mejora de factores; y 2025, multi-agente con precio para HFT) | — | Mejoras en backtest [MARKETING] | Históricos | Sin réplica independiente encontrada [NO VERIFICADO] |
| **Alpha-GPT** (2023) / **AlphaAgent** (arXiv 2502.16789) [17] | LLM propone factores alfa (expresiones), que luego se validan con backtest. AlphaAgent penaliza la similitud con factores existentes (AST), exige alineación hipótesis-factor y limita la complejidad, para frenar el *alpha decay* | Alfa "significativo" en CSI 500 y S&P 500 en 2021-2024 [MARKETING/abstract; no leí las tablas] | Los autores reconocen que los LLMs tienden a proponer **factores ya conocidos y saturados**, que decaen más rápido | Lo valioso es el diagnóstico: el LLM sin regularización recicla lo que ya está en su entrenamiento |
| **R&D-Agent-Quant** (Microsoft, NeurIPS 2025 D&B, arXiv 2505.15155) [16] | Ciclo Research → Development → feedback; bandit para elegir dirección; co-optimiza factores y modelo; código en microsoft/RD-Agent | CSI 300 (test 2017 a ago-2020): **ARR 14.21 %, IR 1.74** (o3-mini) contra Alpha158 5.70 % / 0.85, **con costos de transacción** en long-short diario. **Costo < 10 USD.** Fuera de muestra 2024 a jun-2025: NASDAQ-100 IC 0.016, IR 1.77 contra Alpha158 IR 0.03 [EVIDENCIA, tablas del paper] | El test de CSI 300 cae **antes** del cutoff de los LLMs. Los autores argumentan que el LLM solo ve el esquema, no datos ni fechas. El OOS 2024-2025 es más limpio pero corto | Sigue siendo un backtest, no dinero real. Es el resultado más prometedor para el enfoque "LLM como investigador", con la salvedad de que lo publican los mismos autores |

### B.2 ¿LLM como investigador/extractor o LLM como trader?

**Evidencia a favor de "LLM como extractor/investigador + validación cuantitativa":**
- **Lopez-Lira y Tang** (arXiv 2304.07619, v6 oct-2025) [12][EVIDENCIA, abstract]: con titulares **posteriores al cutoff**, el puntaje de GPT-4 captura la reacción inicial (~90 % de acierto portafolio-día, no operable) y **predice el drift posterior, sobre todo en acciones chicas y noticias negativas**. Pero, ojo: *"strategy returns decline as LLM adoption rises"*. La ventaja se está arbitrando.
- **Chronologically Consistent LLMs** (He, Lv, Manela, Wu, arXiv 2502.21206) [13][EVIDENCIA, abstract]: modelos entrenados solo con texto disponible a cada fecha (ChronoBERT/ChronoGPT) logran Sharpe comparable a Llama grande en noticias → retorno del día siguiente. **El look-ahead bias es "modesto" en esa aplicación**, y un modelo de predicción encima del LLM puede compensar la menor calidad del lenguaje. Esto respalda la arquitectura "LLM → features → modelo cuantitativo".
- **R&D-Agent-Q y AlphaAgent** [16][17]: el LLM propone, el backtest decide. Es el único enfoque con mejoras grandes **con costos** en backtest, aunque sin historial en vivo.
- Chen, Kelly y Xiu, "Expected Returns and Large Language Models" (SSRN 4416687, 2022/2023): embeddings de LLM sobre noticias predicen retornos en múltiples mercados [NO VERIFICADO hoy, conocimiento previo].

**Evidencia en contra del "LLM como trader directo":**
- Alpha Arena S1: el organizador admite que darles **solo series de tiempo** los puso "en una posición difícil" [2].
- StockBench: hay errores aritméticos al dimensionar posiciones y errores de esquema JSON en modelos "thinking" [11]. El desempeño cae al aumentar el número de acciones.
- FinSABER: más complejidad del agente ≠ más habilidad. Los autores piden "trend detection and regime-aware risk controls over mere scaling of framework complexity" [7].
- LiveTradeBench: el ranking de capacidad general no predice el ranking operando (ρ≈0.05) [8].

**Veredicto:** la evidencia favorece **LLM como analista/extractor/generador de hipótesis, con validación cuantitativa y reglas de riesgo deterministas**. La evidencia de que eso **le gane al índice neto de costos en vivo** sigue siendo de backtest, no de dinero real.

### B.3 Problemas documentados

| Problema | Evidencia |
|---|---|
| **Look-ahead / memorización** | Lopez-Lira, Tang y Zhu, "The Memorization Problem" (SSRN 5217505, rev. abr-2026) [23b]: GPT-4o recuerda **niveles exactos** del S&P 500 antes de su cutoff. Pedirle que "respete la fecha" **no funciona**, y enmascarar fechas o entidades **tampoco** (las reconstruye). Después del cutoff no hay recuerdo. **Cualquier backtest con LLM antes de su cutoff está contaminado.** DeepFund lo llama "time travel is cheating" [10] |
| **Alucinación / aritmética** | StockBench: errores al calcular cuántas acciones comprar [11]. AI-Trader: los agentes actúan con noticias **no verificadas** (DeepSeek en A-shares) [9] |
| **Sesgos sistemáticos** | Lee et al., "Your AI, Not Your View" (ICAIF'25, arXiv 2507.20957): sesgo hacia **tecnología, large caps y estrategias contrarian**, más **sesgo de confirmación** ante contra-evidencia [24b]. "Beyond the Reported Cutoff" (arXiv 2504.00042): GPT-4o etiqueta como "BUY" a las large caps con más frecuencia y se abstiene en small caps [24c]. Zhi et al. (arXiv 2503.08750): sesgo de producto en recomendaciones [24d] |
| **Régimen** | Muy conservadores en mercados alcistas y muy agresivos en bajistas [7]. Ningún LLM le ganó al baseline en la ventana bajista de StockBench [11] |
| **Sobre-operación / apalancamiento** | Alpha Arena S1: cambios erráticos de postura y sobre-apalancamiento [4b][SECUNDARIO]. DeepFund: DeepSeek opera con alta frecuencia y concentración, poco cash y el peor drawdown; Grok opera con baja frecuencia y diversificado, y gana [10]. LIVR: rotación de 264 % [5] |
| **Costos** | Casi ningún benchmark incluye comisiones ni slippage (LiveTradeBench y DeepFund lo admiten) [8][10]. Costo del LLM: DeepFund ~100 USD/mes por 9 modelos [10]; R&D-Agent-Q < 10 USD por corrida [16]. Los multi-agentes tipo TradingAgents hacen muchas llamadas por decisión [NO VERIFICADO el costo exacto] |
| **No determinismo** | StockBench promedia 3 semillas porque hay varianza entre corridas [11]. Nof1 planeaba probar varios prompts en paralelo en S2 porque el resultado depende del prompt [2] |
| **Errores en los propios papers** | El baseline de TradingAgents tiene el signo equivocado [15]. DeepFund tiene inconsistencias internas de drawdown (3 % en el texto contra 5.5 % en la tabla) [10] |

---

## C) Síntesis

### C.1 ¿Por qué los LLMs solos pierden contra el índice? Causas con evidencia

1. **Ganarle al índice es difícil para todos.** La mayoría de los gestores activos pierde a 10-15 años (SPIVA) [NO VERIFICADO hoy]. Los day traders minoristas pierden casi todos: Taiwán, menos del 1 % con habilidad persistente; Brasil, 97 % pierde (ver doc 09). El LLM no parte de una ventaja.
2. **No tienen ventaja informativa.** Leen lo mismo que todos, y su conocimiento es público y está en el precio. Los LLMs reciclan factores conocidos y saturados [17]. El retorno de las señales LLM cae conforme se adoptan [12].
3. **Son malos con series numéricas y con la aritmética** [2][11].
4. **Comportamiento mal calibrado al régimen:** se quedan cortos en mercados alcistas y se exceden en bajistas [7]. En mercados alcistas (la mayoría del tiempo), el buy & hold siempre está 100 % invertido.
5. **Sobre-operación y apalancamiento** sin un gestor de riesgo duro [4b][10]. Los costos, casi nunca modelados, empeorarían todo [8][10].
6. **Sesgos de entrenamiento** (large caps, tecnología, confirmación) [24b][24c].
7. **No determinismo y sensibilidad al prompt** [2][11].
8. **Los resultados "buenos" publicados suelen ser contaminados o de ventanas cortas** [7][14][15][23b].

### C.2 Qué parte de la intuición de Kike está respaldada

| Afirmación de Kike | Veredicto | Por qué |
|---|---|---|
| "Ni juntos han podido ganarle a un índice" | **Mayormente cierto, pero exagerado** | En vivo, la mayoría pierde o empata. LIVR (los 3 juntos) quedó debajo del S&P 500 hasta jun-2025 y luego quedó aprox. empatado [5][6]. Hay ventanas cortas donde algunos le ganaron [8][9]. Nada es estadísticamente concluyente porque las muestras son muy cortas |
| "Porque los mandaron solos, como trader" | **Respaldado** | El organizador lo admite [2]. El LLM como extractor o investigador dentro de un pipeline cuantitativo tiene mejor evidencia [12][13][16] |
| "Sin un modelo de datos real (point-in-time)" | **Respaldado** | FinSABER muestra que, al quitar sesgos de supervivencia y look-ahead, las ventajas desaparecen [7]. La memorización contamina cualquier backtest antes del cutoff [23b]. Tener datos point-in-time es **condición necesaria para medir**, aunque no garantiza ganar |
| "Con inteligencia retroactiva que esté constantemente aprendiendo" | **NO respaldado como solución** | FinMem (memoria por capas) fue el peor [7]. FinCon y FinAgent (reflexión + memoria) no tienen alfa significativo [7]. DeepFund (con memoria) perdió [10]. La modalidad de Alpha Arena 1.5 con memoria y auto-aprendizaje no evitó que 7 de 8 perdieran [18][19]. Además, "aprender constantemente" con pocos datos = **sobreajuste** al último régimen. Lo que sí ayuda según la evidencia: control de riesgo, conciencia de régimen y validación fuera de muestra [7][9] |

### C.3 Diseño que sugiere la evidencia para un sistema propio barato

1. **Benchmark primero:** todo se mide contra VOO/SPY buy & hold, neto de costos e impuestos mexicanos. Esquema núcleo-satélite: el grueso del capital en el índice y una fracción chica para las hipótesis.
2. **LLM como extractor, no como decisor:** convierte texto (8-K, 10-Q, transcripciones, noticias) en **campos estructurados con timestamp** (sorpresa, guía, tono, eventos). Usar un modelo barato en batch diario. Costo de referencia: decenas de USD al mes [10][16].
3. **Modelo de datos point-in-time:** cada dato con `as_of` (cuándo se supo), no solo con la fecha del evento. Universo con deslistadas. Esto es lo que rompe el sesgo que FinSABER expuso [7].
4. **LLM como generador de hipótesis/factores** (estilo R&D-Agent-Q o AlphaAgent) [16][17]: propone, y un backtest walk-forward **con costos** decide. Penalizar factores parecidos a los conocidos. Registrar **todas** las pruebas para poder deflactar el Sharpe por número de intentos.
5. **Evaluación sin contaminación:** cualquier componente LLM solo se evalúa con datos **posteriores a su cutoff** [23b], o con modelos cronológicamente consistentes [13]. Lo demás va a paper trading en vivo con criterios de muerte pre-registrados.
6. **Gestor de riesgo determinista (código, no LLM):** sin apalancamiento, tamaño máximo por posición, límite de rotación, *buy/hold spread* para reducir operaciones [22], y stop de sistema por drawdown. La evidencia dice que esto es lo que separa a los que sobreviven [7][9][10].
7. **"Memoria de lecciones" = bitácora humana y registro de hipótesis**, no memoria libre que el LLM reinyecta en sus decisiones. Sirve para no repetir errores y para auditar, no para "aprender" de cada operación.
8. **Determinismo:** temperatura 0, prompts versionados, salidas en JSON validadas, y varias muestras con votación si la decisión importa [11].

### C.4 El argumento de capacidad (capital chico)

- **A favor [EVIDENCIA / literatura clásica]:**
  - **Berk y Green (2004, *JPE* 112(6))** [21]: los rendimientos decrecientes a escala explican por qué los gestores con habilidad no le ganan al índice después de recibir flujos. El alfa se lo come el tamaño.
  - **Pástor, Stambaugh y Taylor (2015, *JFE* 116(1))** [21b]: hay rendimientos decrecientes a escala **a nivel industria**.
  - **Novy-Marx y Velikov (2016, *RFS*)** [22]: las anomalías con rotación < 50 % mensual sobreviven a los costos si se diseñan para mitigarlos. Las de alta rotación casi nunca. Las anomalías son más fuertes en acciones chicas, que son **mucho más caras de operar**. Momentum tiene un break-even de fondo de ~410 M USD contra ~38 mil millones para value (Brière et al.) [22b].
  
  Un capital de cientos o miles de USD está muy por debajo de cualquier límite de capacidad: **el market impact es ~0**.
- **En contra o matices:**
  - El costo dominante para una cuenta chica en acciones poco líquidas es el **spread**, no el impacto, y el spread lo pagan igual el chico y el grande.
  - Frazzini, Israel y Moskowitz encuentran que los costos reales de los institucionales son **mucho menores** de lo que estimaban los académicos, así que la capacidad de los grandes es mayor de lo que se creía y le dejan menos espacio al chico [22c].
  - McLean y Pontiff (2016, *JF*): las anomalías pierden ~58 % de su retorno después de publicarse [23][ver doc 09].
  - El chico tampoco tiene mejores datos ni mejor ejecución.
  
  **Conclusión:** la ventaja de capacidad existe solo en nichos que a los grandes no les cabe operar (micro/small caps, eventos chicos, mercados poco líquidos). Ahí mismo los spreads, el riesgo de datos malos y la baja frecuencia de oportunidades limitan mucho. **Es una condición que permite, no una fuente de alfa.**

### C.5 Incertidumbres

- No pude abrir las páginas oficiales de nof1 (404/429). Las cifras de Alpha Arena son de prensa y no tengo el desglose por modalidad de la S1.5.
- Los rendimientos de los índices en las ventanas de StockBench, LiveTradeBench, Alpha Arena 1.5 y LIVR después de jun-2025 son **cálculos aproximados míos** [NO VERIFICADO].
- No leí las tablas completas de AI-Trader (PDF ilegible), AlphaAgent, FinCon ni InvestorBench.
- Todas las pruebas en vivo son cortas: la evidencia es consistente pero estadísticamente débil, en ambas direcciones.
- Puede existir sesgo de publicación: se publican los agentes que "ganan" en backtest, y los fondos que funcionan no publican.

---

## Fuentes (consultadas el 2026-10-21)

1. GNcrypto, "Qwen wins Alpha Arena Season 1 with 22 percent returns", 4-nov-2025. https://www.gncrypto.news/ru/news/qwen-wins-alpha-arena-season-1-with-22-percent-returns/
2. Forklog, "Four out of six AI models suffer losses in trading tournament", 4-nov-2025 (cita a Jay A. Zhang, fundador de Nof1). https://forklog.com/en/four-out-of-six-ai-models-suffer-losses-in-trading-tournament/
3. iWeaver, "Alpha Arena Season 1 Results: Final Ranking and Lessons", 4-ago-2026. https://www.iweaver.ai/blog/alpha-arena-ai-trading-season-1-results/
4. Gist comunitario (ingeniería inversa del prompt de nof1, no oficial). https://gist.github.com/wquguru/7d268099b8c04b7e5b6ad6fae922ae83
4b. TechnTrek, "Field report: LLM trading", 26-oct-2025. https://techntrek.is-a.dev/posts/2025-10-llm-trading
5. SEC EDGAR, reporte anual (N-CSR/TSR) de Intelligent Livermore ETF (LIVR), periodo 17-sep-2024 a 30-jun-2025. https://www.sec.gov/Archives/edgar/data/1592900/000159290025002593/ck0001592900-20250630.htm
5b. Advisor Perspectives / Financial Planning, "Chatbot ETF promises to mimic Warren Buffett, David Tepper", 18-sep-2024. https://www.advisorperspectives.com/articles/2024/09/18/chatbot-etf-promises-mimic-warren-buffett-david-tepper · https://www.financial-planning.com/articles/intelligent-alpha-launches-chatbot-powered-etf
5c. Seeking Alpha, "AIEQ: Mobilizing AI Resources For Disappointing Results"; TechBrew 26-ene-2022. https://seekingalpha.com/article/4702788-aieq-mobilizing-ai-resources-for-disappointing-results · https://www.techbrew.com/stories/2022/01/26/how-the-world-s-first-ai-managed-etf-stacks-up-almost-five-years-later
6. Alphacubator, "LIVR Performance Analysis" (al 9-ene-2026). https://www.alphacubator.com/analysis/LIVR · ETFRC https://www.etfrc.com/LIVR
7. Li, Kim, Cucuringu, Ma, "Can LLM-based Financial Investing Strategies Outperform the Market in Long Run?" (FinSABER), arXiv 2505.07078 v5, KDD 2026. https://arxiv.org/html/2505.07078v5
8. Yu, Li, You, "LiveTradeBench: Seeking Real-World Alpha with Large Language Models", arXiv 2511.03628. https://arxiv.org/html/2511.03628v1
9. Fan et al., "AI-Trader: Benchmarking Autonomous Agents in Real-Time Financial Markets", arXiv 2512.10971 (HKU). https://www.arxiv.org/pdf/2512.10971 · resumen https://alphaxiv.org/overview/2512.10971v1
10. "Time Travel is Cheating: Going Live with DeepFund for Real-Time Fund Investment Benchmarking", arXiv 2505.11065, NeurIPS 2025 D&B. https://arxiv.org/html/2505.11065v2
11. Chen et al., "StockBench: Can LLM Agents Trade Stocks Profitably in Real-world Markets?", arXiv 2510.02209. https://arxiv.org/html/2510.02209v1
11b. "InvestorBench", arXiv 2412.18174, ACL 2025. https://arxiv.org/abs/2412.18174v1 · https://aclanthology.org/2025.acl-long.126
12. Lopez-Lira y Tang, "Can ChatGPT Forecast Stock Price Movements? Return Predictability and Large Language Models", arXiv 2304.07619 v6 (oct-2025). https://arxiv.org/abs/2304.07619v6
13. He, Lv, Manela, Wu, "Chronologically Consistent Large Language Models", arXiv 2502.21206. https://arxiv.org/html/2502.21206v3
14. Xiao et al., "TradingAgents: Multi-Agents LLM Financial Trading Framework", arXiv 2412.20138. https://arxiv.org/abs/2412.20138v6 · repo https://github.com/TauricResearch/TradingAgents
15. T-row (DEV Community), "The most starred LLM trading paper claims buy-and-hold lost 5.23 %; it actually gained 9.12 %". https://dev.to/trow126/the-most-starred-llm-trading-paper-claims-buy-and-hold-lost-523-it-actually-gained-912-1jj6
16. "R&D-Agent-Quant: A Multi-Agent Framework for Data-Centric Factors and Model Joint Optimization", arXiv 2505.15155 v2, NeurIPS 2025 D&B. https://arxiv.org/html/2505.15155v2 · repo https://github.com/microsoft/RD-Agent
16b. Zhang et al., "A Multimodal Foundation Agent for Financial Trading" (FinAgent), arXiv 2402.18485. https://arxiv.org/abs/2402.18485v2
17. "AlphaAgent: LLM-Driven Alpha Mining with Regularized Exploration to Counteract Alpha Decay", arXiv 2502.16789. https://arxiv.org/html/2502.16789v1
18. Forklog, "AI model Grok 4.2 triumphs in trading tournament", 8-dic-2025. https://forklog.com/en/ai-model-grok-4-2-triumphs-in-trading-tournament/amp · Yahoo Finance/Benzinga https://finance.yahoo.com/news/elon-musks-grok-4-20-123855766.html
19. Abit.ee, "AI mudelid ebaõnnestusid taas börsil: Alpha Arena Season 1.5 tulemused". https://abit.ee/et/tehisintellekt/ai-mudelid-ebaonnestusid-taas-borsil-alpha-arena-season-1-5-tulemused
20. Búsqueda de una Season 2026 (sin resultados). iWeaver y OneDayAdvisor (18-ene-2026). https://www.onedayadvisor.com/2026/01/AI-stock-trading.html
20b. Rallies.ai AI Trading Arena, vía OneDayAdvisor (fuente anterior).
21. Berk y Green (2004), "Mutual Fund Flows and Performance in Rational Markets", *Journal of Political Economy* 112(6): 1269-1295 [conocimiento previo, cita estándar].
21b. Pástor, Stambaugh y Taylor (2015), "Scale and Skill in Active Management", *Journal of Financial Economics* 116(1): 23-45 [conocimiento previo, cita estándar].
22. Novy-Marx y Velikov (2016), "A Taxonomy of Anomalies and Their Trading Costs", *Review of Financial Studies* 29(1). https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf
22b. Brière et al., break-even fund sizes de anomalías (HAL). https://ideas.repec.org/p/hal/wpaper/hal-02283349.html
22c. Frazzini, Israel y Moskowitz, "Trading Costs" (AQR / SSRN), vía Alpha Architect. https://alphaarchitect.com/transaction-costs/
23. McLean y Pontiff (2016), "Does Academic Research Destroy Stock Return Predictability?", *Journal of Finance* 71(1): 5-32 (verificado en el doc 09).
23b. Lopez-Lira, Tang y Zhu, "The Memorization Problem: Can We Trust LLMs' Economic Forecasts?", SSRN 5217505 (rev. abr-2026) / arXiv 2504.14765. https://papers.ssrn.com/abstract=5217505 · https://arxiv.org/html/2504.14765v2
24b. Lee et al., "Your AI, Not Your View: The Bias of LLMs in Investment Analysis", arXiv 2507.20957, ICAIF'25. https://alphaxiv.org/abs/2507.20957
24c. "Beyond the Reported Cutoff: Where Large Language Models Fall Short on Financial Knowledge", arXiv 2504.00042. https://arxiv.org/pdf/2504.00042
24d. Zhi et al., "Exposing Product Bias in LLM Investment Recommendation", arXiv 2503.08750. https://arxiv.org/pdf/2503.08750
