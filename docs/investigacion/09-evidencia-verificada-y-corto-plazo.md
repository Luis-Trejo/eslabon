# 09 — Evidencia verificada y oportunidades de corto plazo

**Fecha:** 2026-10-21 · **Alcance:** (1) verificar contra fuente primaria las cifras de papers que en `07-conocimiento-fuentes.md` y `04-estado-del-arte-y-librerias.md` se citaron de memoria; (2) revisar con evidencia, a favor y en contra, la intuición de Kike de que hay oportunidades de **corto plazo** (intradía/horas/días) en instrumentos líquidos; (3) costos y reglas reales para operar ETFs rápido con 270-1,100 USD.

**Convenciones**
- **[VERIFICADO-PDF]**: leí la cifra en el texto completo del paper (PDF extraído con `pdftotext`).
- **[VERIFICADO-ABSTRACT]**: la cifra aparece en el abstract oficial (NBER, journal o índice RePEc/IDEAS).
- **[SECUNDARIO]**: la cifra viene de un resumen confiable (VoxEU, UCLA Anderson, CXO, etc.), no de la fuente primaria.
- **[NO VERIFICADO]**: no la pude confirmar hoy.
- Fuentes: [A#] = Tarea 1, [B#] = Tarea 2, [C#] = Tarea 3. Todas consultadas el 2026-10-21.

---

## Resumen ejecutivo

1. **Las cifras clave de los papers de "información" se confirmaron.** Insiders oportunistas: 82 pb/mes. Lazy Prices: *hasta* 188 pb/mes. Robinhood: −4.7 % en 20 días. Day traders con habilidad en Taiwán: "menos del 1 %". Ke-Kelly-Xiu: Sharpe neto de 2.3 con 10 pb de costo. **Pero casi ninguna tiene réplica independiente posterior a la publicación**, y la regla general (McLean-Pontiff) es que las anomalías publicadas pierden ~58 % de su retorno después de publicarse.
2. **ETFs: sí, se compran y venden en segundos.** SPY, IWM, TLT, EEM, EFA, etc. cotizan con spread de 1 centavo (0.1-2 pb) y mueven decenas de millones de acciones al día. Con 1,000 USD tu orden no mueve el precio. Las tarifas regulatorias son menos de 0.3 pb. **El costo de operar rápido no es la barrera.**
3. **La barrera es que exista una ventaja neta.** Los patrones intradía en índices son reales y salen en *JFE*: momentum de la primera a la última media hora y presión de cobertura al cierre. Sin embargo, son **pequeños** (unos pb por operación). Los dos que se midieron después de publicarse **murieron**: el overnight drift (confirmado por la NY Fed en jul-2026) y el pre-FOMC drift (desaparece después de 2015). Los backtests intradía "rentables" para minoristas (Zarattini et al.) no tienen revisión por pares, y la única réplica independiente que encontré da ~0 neto.
4. **Veredicto justo sobre la intuición de Kike:** tiene razón en algo que no es menor. En corto plazo hay **más observaciones**, así que la estadística se valida más rápido que en un swing de meses: con 250 días/año sabes en 6-12 meses si algo funciona. No hay evidencia pública de que un algoritmo intradía minorista gane neto de forma consistente. Lo defendible es tratar 2-3 patrones documentados como **hipótesis a probar en paper trading con criterios de muerte**, no como ventaja demostrada.
5. **Regla PDT:** se eliminó. FINRA RN 26-10 está vigente desde el 4-jun-2026 y quita el mínimo de 25k. Los brokers tienen hasta el 20-oct-2027 para implementarla. En **cuenta cash** sigue la liquidación T+1: con 1,000 USD es ~1 rotación completa del capital por día, a menos que lo partas en tramos. Una **cuenta margin sin apalancar** quita ese límite.

---

## TAREA 1 — Verificación de papers citados

### 1.1 Tabla de verificación

| # | Paper (cita exacta) | Cifra verificada | Muestra / horizonte | ¿Sobrevive costos? | ¿Decayó / réplicas? | Veredicto |
|---|---|---|---|---|---|---|
| 1 | Cohen, Malloy & Pomorski (2012), "Decoding Inside Information", *Journal of Finance* 67(3): 1009-1043, DOI 10.1111/j.1540-6261.2012.01740.x (NBER WP 16454, 2010) [A1][A2] | "A portfolio strategy that focuses solely on opportunistic insider trades yields value-weight abnormal returns of **82 basis points per month**, while the abnormal returns associated with routine traders are essentially zero" **[VERIFICADO-ABSTRACT]**. Las rutinarias son más de la mitad de todas las operaciones de insiders | 1986-2007; rebalanceo mensual | Probable: rotación mensual, acciones con Form 4. Los autores no presentan una versión neta explícita [NO VERIFICADO en tablas] | **No encontré réplica independiente con datos posteriores a 2007** ni estudio de decaimiento específico [NO VERIFICADO]. En Reino Unido 2000-2010, Ozkan & Trzeciakiewicz hallan contenido informativo más débil que en la literatura previa [A21]. Hay evidencia de que la SEC casi no hace cumplir el plazo del Form 4 y de que los reportes tardíos tienen más alfa [A22] | **Sólida en su muestra; vigencia actual desconocida.** Hay que probarla en 2008-2026 antes de presupuestarla |
| 2 | Cohen, Malloy & Nguyen (2020), "Lazy Prices", *Journal of Finance* 75(3): 1371-1415, DOI 10.1111/jofi.12885 (NBER WP 25084) [A3][A4] | Long "non-changers" / short "changers": "**up to 188 basis points per month** in alpha (over 22% per year)" **[VERIFICADO-ABSTRACT]**. Ojo: "**up to**" es el máximo entre especificaciones, no la cifra típica. Sin reacción el día del filing; el retorno llega cuando la información sale a la luz | 10-K/10-Q de 1995-2014; horizonte de meses | Probable (rotación trimestral/anual). Sin cifra neta en el abstract | **No encontré réplica limpia posterior a la publicación** [NO VERIFICADO]. Una variante (similitud de lenguaje *positivo*) da ~5 %/año con tenencia de 1 mes [A5] [SECUNDARIO], mucho menos que 22 % | **Sólida en su muestra; probablemente decayó** (señal muy conocida, implementada por quants desde 2016-2018). Esperar una fracción del 22 % |
| 3 | Barber, Huang, Odean & Schwarz (2022), "Attention-Induced Trading and Returns: Evidence from Robinhood Users", *Journal of Finance* 77(6): 3141-3190, DOI 10.1111/jofi.13183 [A6] | "Intense buying by Robinhood users forecasts negative returns. Average **20-day abnormal returns are −4.7%** for the top stocks purchased each day" **[VERIFICADO-ABSTRACT]**. El working paper de 2020 decía −3 % (−6 %) a 5 días [A6]. **Corrección al doc 07: decía "~−5 %"; la cifra publicada es −4.7 %** | Robintrack, may-2018 a ago-2020; 5-20 días | Como señal *short*, el costo de préstamo de meme stocks suele ser altísimo. Como filtro de "no comprar", el costo es cero | La muestra solo cubre 2018-2020: Robintrack se cerró y **no hay réplica fuera de muestra**. **Contrapeso:** Welch (2022, *JF* 77(3): 1489-1527) encuentra que el portafolio *agregado* de Robinhood tuvo "good timing and good alpha" de mediados de 2018 a mediados de 2020 [A7]. Los dos resultados son compatibles: el herding *extremo* pierde, la cartera promedio no | **Sólida en su muestra, pero episódica.** Útil como filtro, no como estrategia |
| 4 | Bradley, Hanousek, Jame & Xiao (2024), "Place Your Bets? The Value of Investment Research on Reddit's Wallstreetbets", *Review of Financial Studies* 37(5): 1409-1459 [A9] | Antes de GameStop (ene-2021), los posts DD de WSB predecían retornos y noticias de flujo de caja. **Después, la predictibilidad desapareció**, junto con un aumento de posts de "price pressure" **[VERIFICADO-ABSTRACT]**. El abstract no trae cifras numéricas | 2018-2022 aprox.; días-semanas | No aplica | **Decayó, y los propios autores lo documentan** | **Decayó.** No usar WSB como señal de compra |
| 5 | Ke, Kelly & Xiu (2019/2021), "Predicting Returns with Text Data", NBER WP 26186. **Sin versión publicada en revista** a la fecha de búsqueda [A10] | **[VERIFICADO-PDF]**, versión 1-ago-2019: long-short **equal-weighted con Sharpe anualizado de 4.29 bruto**; value-weighted 1.33. Respuesta a 1 día: SESTM 33 pb vs RavenPack 18 vs Loughran-McDonald 12. Noticia fresca: 39 pb vs 23 pb para noticia "stale". Acciones grandes: **11 pb en el primer día, y la respuesta termina en 1 día**; acciones chicas: 52 pb en los primeros 15 minutos y 3 días hasta incorporarse. **Neto de costos (10 pb diarios, "costo de grandes gestores"): Sharpe neto máximo de 2.3** con un control de rotación (EWCT, λ=0.5) | Dow Jones Newswires 1989-2017; **fuera de muestra feb-2004 a jul-2017**; posición en la apertura de t+1, rebalanceo diario | **Sí, para un institucional** (10 pb y ejecución en la apertura), sobre todo en equal-weighted, es decir con acciones chicas. **Para Kike:** sin feed Dow Jones en tiempo real y con noticias de large caps, el efecto es de ~11 pb y se agota en 1 día | Sin réplica independiente encontrada. El propio paper muestra que en large caps el precio incorpora la noticia en 1 día | **Sólida como evidencia de que el texto predice. Débil como estrategia minorista** en large caps |
| 6 | Tetlock (2007), "Giving Content to Investor Sentiment: The Role of Media in the Stock Market", *Journal of Finance* 62(3): 1139-1168, DOI 10.1111/j.1540-6261.2007.01232.x [A11] | "High media pessimism predicts downward pressure on market prices followed by a reversion to fundamentals" **[VERIFICADO-ABSTRACT]**. Magnitud: **+1 desv. est. de pesimismo → −8.1 pb en el DJIA al día siguiente (in-sample)**, según la cita de Ke-Kelly-Xiu [A10] [SECUNDARIO] | Columna "Abreast of the Market" del WSJ, 1984-1999; 1-5 días con reversión | No: ~8 pb que se revierten en una semana | García (2013, *JF* 68(3): 1267-1300), con NYT 1905-2005, encuentra que la predictibilidad **se concentra en recesiones** (~12 pb/día por desv. est.) [A12] | **Sólida pero pequeña y transitoria.** No es estrategia |
| 7 | Loughran & McDonald (2011), "When Is a Liability Not a Liability? Textual Analysis, Dictionaries, and 10-Ks", *Journal of Finance* 66(1): 35-65 [A13] | "**Almost three-fourths** of the words identified as negative by the widely used Harvard Dictionary are words typically not considered negative in financial contexts" **[VERIFICADO-ABSTRACT]**. Sin ponderación de términos, la lista LM supera a Harvard; con ponderación, quedan parecidas | 10-K de 1994-2008, 50,115 firm-years | No aplica (es una herramienta, no una estrategia) | Es el estándar de facto del área | **Sólida como herramienta.** El doc 07 la describe bien |
| 8 | Da, Engelberg & Gao (2011), "In Search of Attention", *Journal of Finance* 66(5): 1461-1499 [A14] | "An increase in SVI predicts **higher stock prices in the next 2 weeks and an eventual price reversal within the year**" **[VERIFICADO-ABSTRACT]**. Magnitud: >30 pb en 2 semanas, casi totalmente revertida en el año [A14] [SECUNDARIO, Freakonomics] | Russell 3000, 2004-2008; **semanal** | Dudoso: unos 30 pb brutos en 2 semanas en acciones chicas | **Réplicas débiles o contrarias:** tesis 2017 (S&P 500, 2004-2016) con evidencia en contra con un estimador; tesis 2019 (S&P 500, 2014-2018) con efecto **negativo** significativo [A15]. Son tesis de maestría, no revisión por pares | **Débil / no replicó con claridad** fuera de la muestra original |
| 9 | Barber, Lee, Liu & Odean (2014), "The Cross-Section of Speculator Skill: Evidence from Day Trading", *Journal of Financial Markets* 18(1), DOI 10.1016/j.finmar.2013.05.006 [A16] | **[VERIFICADO-PDF]** (versión 2011): "only the 1,000 most profitable day traders (**less than 1 percent** of the total population of day traders) from the prior year go on to earn reliably positive abnormal returns net of trading costs in the subsequent year". ~360,000 day traders por año. **~13 % gana neto en un año típico** (suerte, no persistencia). Top 500: 49.5 pb/día bruto y 28.1 neto. Perdedores previos: −34.2 pb/día neto | Taiwán, 1992-2006 | La mayoría no sobrevive: el grupo activo gana 13.1 pb/día bruto y pierde 6.8 pb/día neto | Consistente con Brasil (Chague et al.: 97 % pierde) [B23] | **Sólida.** E10 del doc 04 queda **VERIFICADO**. Matiz útil: sí existe habilidad persistente, pero es rarísima |
| 10 | Martineau (2022), "Rest in Peace Post-Earnings Announcement Drift", *Critical Finance Review* 11(3-4): 613-646 [A17] | En large caps el PEAD "has been non-existent since 2006"; en microcaps desapareció recientemente **[VERIFICADO-ABSTRACT]** | EE.UU.; 1-60 días | — | **Debate 2025-2026** (UCLA Anderson, 21-ene-2026) [A18]: Dickerson-Julliard-Mueller (*JFE*, en prensa) dicen que PEAD "remains a major market factor"; Hirshleifer-Peng-Wang (2025, *RFS* 38(3): 883-937) lo encuentran con t≈14. **Subrahmanyam** replica feb-2001 a dic-2024: **t=2.18 con todas las acciones y t=1.43 (no significativo) sin microcaps**, así que las microcaps explican el "sigue vivo" | **En large/mid caps: decayó.** En microcaps: dudoso y caro de operar | **Decayó en lo operable para Kike.** Sigue vivo solo donde los costos se lo comen |

### 1.2 Contexto general: ¿cuánto decae una anomalía publicada?

- **McLean & Pontiff (2016), *JF* 71(1): 5-32** [A19]: en 97 predictores, los retornos son **26 % menores fuera de muestra y 58 % menores después de publicarse**. Los autores atribuyen la diferencia (~32 puntos) a inversionistas que aprenden de los papers. **Regla práctica para el proyecto: descontar ~50-60 % a cualquier cifra de paper anterior a la publicación, antes de costos minoristas.**
- **Jensen, Kelly & Pedersen (2023), *JF* 78(5): 2465-2518** [A20]: la mayoría de los factores replica en su construcción académica (long-short, sin costos minoristas) y funciona en 93 países. No contradice lo anterior: un factor puede seguir "existiendo" con la mitad de su tamaño original.

### 1.3 Correcciones a docs 04 y 07

| Doc / línea | Decía | Corrección |
|---|---|---|
| 07, C4 / tabla | Robinhood "~−5 % en 20 días" | **−4.7 % a 20 días** (publicado en *JF*); el working paper decía −3 % (−6 %) a 5 días |
| 07, C5b | Lazy Prices "~22 % anual… ~188 pb/mes en algunas especificaciones" | Correcto. Precisar: "**hasta** 188 pb/mes (más de 22 %/año)", muestra 1995-2014, **sin réplica post-publicación encontrada** |
| 07, C6 | Insiders "long-short value-weighted ~82 pb/mes" | Cifra correcta (82 pb/mes, value-weighted, 1986-2007). La etiqueta "long-short" no la confirmé en el abstract, que dice "portfolio strategy that focuses solely on opportunistic insider trades" |
| 07, C8 | KKX "Sharpe ~4.3 EW antes de costos; con costos el alfa cae mucho" | **Verificado:** 4.29 bruto EW, 1.33 VW; **neto máximo de 2.3** con 10 pb/día y control de rotación (OOS 2004-2017). Large caps: 11 pb, agotado en 1 día |
| 07, fila 32 | Da-Engelberg-Gao "[NO VERIFICADO hoy]" | Verificado: +2 semanas y luego reversión en el año (2004-2008). **Réplicas débiles o negativas** |
| 04, E10 | "menos del 1 %" [NO VERIFICADO] | **VERIFICADO-PDF**: "less than 1 percent" (1,000 de ~360,000) |

---

## TAREA 2 — Patrones de corto plazo en ETFs/índices líquidos de EE.UU.

### 2.1 Tabla de evidencia

| # | Patrón / estudio | Cita | Horizonte | Magnitud verificada | Costos supuestos | Estado | Credibilidad |
|---|---|---|---|---|---|---|---|
| 1 | **Market intraday momentum** | Gao, Han, Li & Zhou (2018), *JFE* 129(2): 394-414 [B1][B2] | Retorno del cierre previo + primera media hora → última media hora (SPY) | **[VERIFICADO-PDF]** R² 1.6 % in-sample y 1.2 % OOS (2.6 %/1.8 % si se agrega la media hora 12). Timing: **6.67 %/año bruto, 4.46 %/año neto de spread**; spread de SPY ~1.2 pb desde 2005. Muestra 1993-2013 más 10 ETFs | Spread al entrar a las 15:30; salida en la subasta de cierre; **sin comisiones** | **Probablemente debilitado después de 2013** (Rosa, solo citado por Zarattini et al. [B9]) [NO VERIFICADO directo]. QuantConnect reporta un Sharpe menor (tutorial, no paper) [B3] | Alta (*JFE*). Riesgo de data snooping en la elección de ventanas [B4] |
| 2 | **Hedging demand (gamma) y momentum intradía** | Baltussen, Da, Lammers & Martens (2021), *JFE* 142(1): 377-403 [B5] | Retorno hasta las 15:30 → última media hora; **se revierte en los días siguientes** | **[VERIFICADO-PDF]** 60+ futuros, 1974-2020. **Sharpe de 0.87-1.73 por clase de activo, sin costos.** Igual en 1974-1999 y 2000-2020. Mecanismo: gamma negativo de market makers de opciones y rebalanceo de ETFs apalancados | **Sin costos**, salvo que en futuros S&P con 1 tick el Sharpe neto sigue positivo | Vivo hasta 2020 (dentro de su muestra) | Alta. Da el "por qué" económico: flujos forzados al cierre |
| 3 | End-of-day reversal (acciones individuales) | Baltussen, Da & Soebhag (abr-2025), WP; 2º lugar Quantpedia Awards 2025 [B6] | Últimos 30 min: las perdedoras del día rebotan | **[VERIFICADO-PDF]** L-S **3.78 pb/día VW (~9.5 %/año)** y 6.86 pb/día EW, brutos; alfa FF6 de 3.71 pb (t=10.6) | Bruto; rotación diaria | Vivo según los autores (sin revisión por pares aún) | Media-alta. Es de acciones, no de ETFs |
| 4 | **ORB de 5 min en QQQ** | Zarattini & Aziz (2023), "Can Day Trading Really Be Profitable?", SSRN 4416622 (WP) [B7][B8] | Intradía: dirección de la primera vela de 5 min, stop en el extremo opuesto, cierre al final del día | **[VERIFICADO-PDF]** 2016-feb 2023: 33 %/año de alfa, Sharpe 1.12, 1,795 operaciones, +0.13R por operación, 24 % de aciertos | **$0.0005/acción, slippage cero (supuesto explícito), apalancamiento 4x**, cuenta de 25k | **Réplica independiente (MQL5, 25-sep-2026, CFDs 2015-2026): el bruto se reproduce (+0.131R en NQ), pero el neto es ~0, con 4 de 5 índices negativos** [B10] | **Baja-media.** Sin revisión por pares; el coautor vende cursos. Con 1,000 USD en cuenta cash no se puede replicar (apalancamiento 4x) |
| 5 | **"Beat the Market"** (momentum intradía SPY, "noise area" + VWAP) | Zarattini, Aziz & Barbon (2024), SFI Research Paper 24-97, v. 3-feb-2025 [B9][B11] | Intradía | **[VERIFICADO-PDF]** Base: **6.2 %/año** (2007-2024). Versión final (sizing por volatilidad, hasta 4x): **19.6 %/año, Sharpe 1.33, drawdown 25 %**, 43 % de aciertos | **$0.0035/acción + $0.001 de slippage**, calibrados con >1,000 órdenes reales | Sin réplica independiente; solo hay OOS que afirman los autores [B12] | **Media.** Coautor académico (St. Gallen); costos medidos. Pero el salto de 6.2 % a 19.6 % sale de optimización in-sample y apalancamiento |
| 6 | Overnight vs intradía | Lou, Polk & Skouras (2019), *JFE* 134(1): 192-213 [B13]; Kelly & Clark (2011), *J. Asset Mgmt* 12(2): 132-145 [B14] | Cierre→apertura vs apertura→cierre | LPS: de 14 estrategias, el retorno sale *todo* overnight (momentum) o *todo* intradía (reversión, etc.). K&C: QQQ 1999-2006, +23.7 % overnight vs −23.3 % intradía (geométrico) | Brutos | Ver fila 7. El ETF "overnight" NSPY cerró en ~14 meses | Alta como hecho estadístico. Operable solo con 2 transacciones al día en la subasta |
| 7 | **Overnight drift** (02:00-03:00 ET) | Boyarchenko, Larsen & Whelan (2023), *RFS* 36(9): 3502-3547 [B15]; actualización en Liberty Street Economics, **1-jul-2026** [B16] | Apertura europea, E-mini | 1998-2020: ~**3.7 %/año** en esa hora (>60 % del retorno). **2021-2025: ~0** | Brutos | **DECAYÓ, confirmado por los propios autores** | Alta. Ejemplo de manual de "se publicó y se apagó" |
| 8 | **Pre-FOMC drift** | Lucca & Moench (2015), *JF* 70(1): 329-371 [B17]; Kurov, Wolfe & Gilbert (2021), *FRL* 40 [B18]; BIS WP 1079 [B19] | 24 h antes del FOMC | L&M 1994-2011: ~**49 pb** en 24 h [SECUNDARIO, VoxEU]. KWG: **desaparece después de 2015** (hasta 2019). BIS: después de 2011 se movió a t−2 y bajó a ~22 pb | Brutos | **DECAYÓ.** Sin evidencia post-2020 | Alta en el original; el decaimiento también está publicado |
| 9 | Reversión de 1 día a 1 semana en índices | Baltussen et al. 2021 (reversión después del momentum de cierre) [B5]; Martin (2021), *J. Fin. Econometrics* [B20] | Días | No encontré paper moderno de reversión diaria en ETFs neta de costos [NO VERIFICADO] | — | — | **Débil** como estrategia operable |
| 10 | 0DTE y volatilidad intradía | Brogaard, Han & Won (WP) [B21]; Dim, Eraker & Vilkov (2024, WP) [B22] | Intradía | Brogaard et al.: +1 desv. est. de volumen 0DTE ≈ +14 % de volatilidad diaria [NO VERIFICADO-PDF]. DEV: el gamma 0DTE **no** propaga volatilidad; se asocia con *menor* volatilidad intradía | — | **Evidencia en conflicto** | Media (todo son working papers). No hay patrón explotable demostrado |
| 11 | Rentabilidad de day trading minorista | Barber-Lee-Liu-Odean (2014) [A16]; Chague, De-Losso & Giovannetti (2019/2020), SSRN 3423101 [B23]; Wiecki et al. (2016), Quantopian [B24] | Intradía | Taiwán: <1 % con habilidad persistente. Brasil: **97 %** de quienes duraron >300 días perdió. Quantopian (888 algoritmos): el Sharpe del backtest predice el Sharpe OOS con **R² < 0.025** | Netos (dinero real) | — | Alta. **No encontré ningún estudio independiente que muestre rentabilidad neta de algoritmos intradía minoristas automatizados** (es ausencia de evidencia, no evidencia en contra) |

### 2.2 Lectura justa: a favor y en contra de la intuición de Kike

**A favor (con evidencia):**
- Los patrones intradía en índices **existen** y tienen explicación económica, no son data mining puro. Hay flujos forzados de cobertura gamma y ETFs apalancados al cierre (Baltussen et al., *JFE*) y momentum de la primera a la última media hora (Gao et al., *JFE*). Están documentados en *JFE* con décadas de datos y en muchos activos.
- La ventaja estadística del corto plazo es real **para validar**: con 250 sesiones/año, un patrón de un trade diario junta ~125-250 observaciones en 6-12 meses. Un swing de meses necesitaría años para lo mismo. Así se distingue "ventaja" de "apuesta" más rápido y más barato.
- En ETFs grandes el costo de ejecución es casi cero (Tarea 3). En SPY el spread es ~0.13 pb, mucho menos que los ~1.2 pb que asumía Gao et al.

**En contra (con evidencia):**
- Las magnitudes son de **unos pb por operación**. Gao et al. neto: ~4.5 %/año antes de 2013. Un slippage de 1-2 pb o un mal fill en el stop se come la ventaja.
- **Los dos patrones que se midieron después de publicarse murieron**: el overnight drift (2021-2025 ≈ 0, confirmado por los autores) y el pre-FOMC (después de 2015). McLean-Pontiff: −58 % promedio.
- Los backtests "para minoristas" más citados (ORB, Beat the Market) suponen apalancamiento de 4x y slippage cero o casi cero, y la única réplica independiente da ~0 neto.
- La evidencia con dinero real de day traders humanos es demoledora (<1 % con habilidad; 97 % pierde). Automatizar quita sesgos emocionales, pero **no crea ventaja**. Quantopian mostró que el backtest casi no predice el OOS (R² < 0.025).

**Conclusión:** la intuición es **razonable como programa de investigación**, no como ventaja conocida. Hipótesis candidatas para paper trading, cada una con criterio de muerte:
1. **H-ID1 (Gao/Baltussen):** signo del retorno de 9:30 a 15:30 (o de la primera media hora) → posición en SPY de 15:30 a 16:00, salida en la subasta de cierre. Muere si después de ~120 sesiones el retorno neto promedio por trade no supera 0 con t>2, o si es menor que el spread más 1 pb.
2. **H-ID2 (ORB simple sin apalancamiento):** replicar Zarattini-Aziz en QQQ **1x** con slippage realista (≥1 pb por lado más el gap en el stop). Muere con la misma regla.
3. **H-ID3 (filtro de atención, días):** no comprar los "top" de herding minorista (Barber et al.). Es un filtro, no una estrategia.

Antes de cualquier dinero real: backtest 2014-2026 (después de la muestra de Gao) con costos de la Tarea 3 y comparación contra comprar y mantener SPY.

---

## TAREA 3 — Liquidez y costos reales de operar ETFs rápido

**¿Se pueden comprar y vender ETFs rápido?** Sí. Un ETF cotiza en bolsa igual que una acción, durante toda la sesión (y en extended hours según el broker). La orden se ejecuta en milisegundos al mejor bid/ask. Los ETFs de abajo tienen spread de ~1 centavo y volúmenes de millones de acciones diarias. Con 1,000 USD (de ~1.3 acciones de SPY a ~41 de KWEB) el tamaño es irrelevante frente a la profundidad del libro.

### 3.1 Spread bid-ask mediano de 30 días (publicado por el emisor, datos al 20-oct-2026)

Los emisores redondean a 2 decimales de %, así que "0.00 %" o "0.01 %" ≈ **1 tick (USD 0.01)**. "1 tick en pb" = 0.01/precio. SSGA publica solo el volumen del día previo **en la bolsa primaria**, que subestima el consolidado.

| ETF | Emisor | Spread mediano 30d | Precio 20-oct-26 | 1 tick = pb | Spread aprox. USD | Volumen | Fuente |
|---|---|---|---|---|---|---|---|
| SPY | SSGA | 0.00 % | 769.05 | 0.13 | ~0.01 | 7.34 M (día previo, solo bolsa primaria) | [C1] |
| QQQ | Invesco | no lo pude extraer [NO VERIFICADO]; etf.com ~0.0068 % sin fecha | n/d | ~0.17 [NO VERIFICADO] | ~0.01 [NO VERIFICADO] | "2º ETF más operado de EE.UU." (30-jun-26) | [C2] |
| IWM | iShares | 0.00 % | 275.78 | 0.36 | ~0.01 | **25.9 M** prom. 30d | [C3] |
| DIA | SSGA | 0.01 % | 524.36 | 0.19 | 0.01-0.05 | 0.80 M (bolsa primaria) | [C4] |
| GLD | SSGA | 0.01 % | 377.65 | 0.26 | 0.01-0.04 | 1.37 M (bolsa primaria) | [C5] |
| XLK | SSGA | 0.01 % | 185.44 | 0.54 | 0.01-0.02 | 1.46 M (bolsa primaria) | [C6] |
| XLF | SSGA | 0.02 % | 55.72 | 1.8 | ~0.01 | 6.0 M (bolsa primaria) | [C7] |
| XLE | SSGA | 0.02 % | 67.97 | 1.5 | ~0.01 | 9.7 M (bolsa primaria) | [C8] |
| XLV | SSGA | 0.01 % | 179.82 | 0.56 | 0.01-0.02 | 1.8 M (bolsa primaria) | [C9] |
| TLT | iShares | 0.01 % | 80.13 | 1.25 | ~0.01 | **48.4 M** prom. 30d | [C10] |
| EWY | iShares | 0.02 % | 153.99 | 0.65 | ~0.03 (2-3 ticks) | **15.0 M** | [C11] |
| FXI | iShares | 0.03 % | 33.51 | 3.0 | ~0.01 | **18.5 M** | [C12] |
| MCHI | iShares | 0.02 % | 50.96 | 2.0 | ~0.01 | **1.9 M** | [C13] |
| EEM | iShares | 0.01 % | 63.32 | 1.6 | ~0.01 | **20.2 M** | [C14] |
| EFA | iShares | 0.01 % | 103.69 | 0.96 | ~0.01 | **15.4 M** | [C15] |
| KWEB | KraneShares | 0.04 % | 24.35 | 4.1 | ~0.01 | no publicado | [C16] |
| AAPL / NVDA | — | sin fuente oficial; se cita 1 tick (<1 pb) [NO VERIFICADO] | — | — | ~0.01 | — | — |

**Costo de cruzar el spread en una ida y vuelta con 1,000 USD:** SPY ≈ USD 0.013 (0.13 pb), XLF ≈ USD 0.18 (1.8 pb), KWEB ≈ USD 0.41 (4 pb). **Ojo con EWY, FXI, MCHI y KWEB:** el subyacente cotiza en Asia mientras el ETF opera en horario de EE.UU., así que el spread se abre en la apertura y en días de noticias. La mediana esconde esas colas. Para estrategias intradía, quedarse en SPY/QQQ/IWM/DIA/TLT.

### 3.2 Tarifas regulatorias por venta (2026)

| Concepto | Vigente | Con una venta de 1,000 USD | Fuente |
|---|---|---|---|
| **SEC Section 31** | **USD 20.60 por millón** vendido, para ventas con charge date desde el **4-abr-2026** (antes: USD 0.00). Sigue hasta 60 días después de que se apruebe el presupuesto FY2027 de la SEC | USD 0.0206 (~0.2 pb); el broker redondea a 0.01-0.03 | [C17][C18][C19] **verificado en sec.gov** |
| **FINRA TAF** (acciones/ETFs) | Programada 2026: **USD 0.000195/acción vendida, tope USD 9.79**. **Pausada a USD 0.00 del 1-oct al 31-dic-2026** (SR-FINRA-2026-021, efecto inmediato). En 2027: USD 0.000232/acción, tope USD 11.61 | Hoy USD 0; en 2027, ~USD 0.004 | [C20][C21][C22] (no confirmé si la SEC objetó la pausa [NO VERIFICADO]) |
| Comisión del broker | 0 en la mayoría de brokers minoristas de EE.UU. (ver doc de brokers) | — | — |

**Conclusión:** las tarifas son ruido (<0.3 pb). El spread pesa más que todas juntas, salvo en SPY.

### 3.3 Regla PDT en 2026

| Punto | Estado | Fuente |
|---|---|---|
| Aprobación SEC | SR-FINRA-2025-017, aprobación acelerada del **14-abr-2026** | [C23][C24] |
| Aviso | **FINRA Regulatory Notice 26-10** (publicado el 20-abr-2026), "FINRA Adopts New Intraday Margin Standards to Replace the Day Trading Margin Requirements". **Elimina la designación por conteo de day trades y el mínimo de USD 25,000.** Lo reemplaza con un cálculo de **"intraday margin deficit"** (Regla 4210) | [C25] **verificado en finra.org** |
| Vigencia | **4-jun-2026**. Los brokers pueden implementarla en fases **hasta el 20-oct-2027** | [C25] |
| Mecánica nueva | Los deficits se cubren "as promptly as possible" (máximo 15 días hábiles). Si fallas seguido en cubrirlos para el día 5, viene una **restricción de 90 días**. Se excluyen deficits ≤ el menor entre 5 % del equity y USD 1,000 | [C25][C26] |
| Mínimo para apalancamiento | **USD 2,000** de equity (Reg T/FINRA, sin cambio). Con menos, la cuenta margin opera **sin apalancamiento** | [C27] |
| Schwab | Dejó de contar day trades a partir del 8-jun-2026 [NO VERIFICADO directo; la página dio 403] | [C28] |
| Robinhood | Anunció que quitó las restricciones PDT [NO VERIFICADO en fuente primaria; vía Benzinga] | [C29] |
| Alpaca | Su documentación dice que ya no hay definición de PDT ni mínimo de 25k; puede tener reglas "house" | [C30] |
| IBKR, Webull | Fecha de implementación no encontrada [NO VERIFICADO] | — |

### 3.4 Cuenta cash con liquidación T+1

| Regla | Contenido | Fuente |
|---|---|---|
| T+1 | Acciones y ETFs de EE.UU. liquidan en T+1 desde el 28-may-2024 | [C31][C32] |
| Freeriding (Reg T) | Comprar y vender sin haber pagado la compra lleva a **congelamiento de 90 días** (solo compras con efectivo ya liquidado) | [C33][C34] |
| Good faith violation | Comprar con dinero no liquidado y vender esa posición antes de que liquide. Lo común: 3 GFV en 12 meses dan restricción de 90 días [NO VERIFICADO; varía por broker] | [C34][C35] |
| ¿Cambia con la nueva regla? | No. El PDT nunca aplicó a cuentas cash; las restricciones de liquidación siguen | [C27][C33] |

### 3.5 ¿Cuánto se puede operar al día con 1,000 USD?

| Tipo de cuenta | Capacidad | Detalle |
|---|---|---|
| **Cash, 1,000 USD** | **~1 ida y vuelta al día con todo el capital** | Compras con efectivo liquidado y vendes el mismo día sin problema. El producto de la venta liquida en T+1; recomprar con él y volver a vender ese mismo día es GFV. Para N operaciones al día hay que partir el capital en N tramos (p. ej. 4 × 250 USD). El spread en pb no cambia por partir el capital |
| **Margin < 2,000 USD (sin apalancamiento)** | Sin límite regulatorio por conteo desde el 4-jun-2026, sujeto a la implementación del broker | Operas solo con tu efectivo; normalmente sin GFV, así que el producto de una venta se reusa de inmediato [NO VERIFICADO por broker] |
| **Margin ≥ 2,000 USD** | Sin límite por conteo | Poder de compra intradía según el modelo de riesgo del broker (mantenimiento de 25 %, hasta ~4x teórico). **No recomendado** en esta fase |

**Implicación práctica:** para las hipótesis H-ID1/H-ID2 (un trade al día) basta una **cuenta cash**. Con varios trades al día conviene una **cuenta margin sin apalancar** en un broker que ya aplique RN 26-10. Así se quita el cuello de botella T+1 sin tomar deuda.

---

## Incertidumbres abiertas

1. **Insiders oportunistas y Lazy Prices:** no encontré réplica independiente con datos posteriores a la publicación. Su vigencia actual es la mayor incógnita del bloque "información", y hay que medirla nosotros con EDGAR (costo 0).
2. Gao et al. después de 2013: la evidencia de debilitamiento (Rosa) solo la vi citada, no leída. Tampoco hay réplica académica 2014-2026.
3. La cifra de 49 pb de Lucca-Moench viene de VoxEU, no del PDF. No hay evidencia pre-FOMC posterior a 2020.
4. 0DTE: los resultados se contradicen; ningún PDF verificado.
5. QQQ: no obtuve el spread oficial de Invesco. Tampoco el volumen consolidado de los SPDR.
6. Implementación de RN 26-10 en IBKR y Webull, y la política de GFV en cuentas margin <2k por broker: sin confirmar.
7. Ke-Kelly-Xiu sigue sin publicarse en revista (búsqueda del 2026-10-21); las cifras son del WP de 2019.
8. La magnitud de Tetlock (8.1 pb) viene de la cita de Ke-Kelly-Xiu, no del PDF de Tetlock.

---

## Fuentes (todas consultadas el 2026-10-21)

### Tarea 1
- [A1] NBER WP 16454, Cohen-Malloy-Pomorski, "Decoding Inside Information" (abstract). https://www.nber.org/papers/w16454 ; PDF https://www.nber.org/papers/w16454.pdf
- [A2] Registro *JF* 67(3): 1009-1043, DOI 10.1111/j.1540-6261.2012.01740.x (Harvard DASH). https://dash.harvard.edu/entities/publication/73120379-15cc-6bd4-e053-0100007fdf3b
- [A3] NBER WP 25084, "Lazy Prices" (abstract). https://www.nber.org/papers/w25084
- [A4] IDEAS/RePEc, "Lazy Prices", *JF* 75(3): 1371-1415, DOI 10.1111/jofi.12885. https://ideas.repec.org/a/bla/jfinan/v75y2020i3p1371-1415.html
- [A5] Quantpedia, "The Positive Similarity of Company Filings and the Cross-Section of Stock Returns". https://quantpedia.com/the-positive-similarity-of-company-filings-and-the-cross-section-of-stock-returns/
- [A6] IDEAS, Barber-Huang-Odean-Schwarz, *JF* 77(6): 3141-3190. https://ideas.repec.org/a/bla/jfinan/v77y2022i6p3141-3190.html ; WP SSRN 3715077: https://www.smallake.kr/wp-content/uploads/2020/12/SSRN-id3715077.pdf
- [A7] IDEAS, Welch (2022), "The Wisdom of the Robinhood Crowd", *JF* 77(3): 1489-1527. https://ideas.repec.org/a/bla/jfinan/v77y2022i3p1489-1527.html
- [A8] CXO Advisory, "Herding off the cliff at Robinhood". https://www.cxoadvisory.com/individual-investing/herding-off-the-cliff-at-robinhood/
- [A9] IDEAS, Bradley-Hanousek-Jame-Xiao, *RFS* 37(5): 1409-1459. https://ideas.repec.org/a/oup/rfinst/v37y2024i5p1409-1459..html
- [A10] Ke-Kelly-Xiu, PDF 1-ago-2019. https://www.econ.upenn.edu/system/files/2019-08/Sentiment_27.pdf ; NBER https://www.nber.org/papers/w26186 ; versión 2021 https://par.nsf.gov/servlets/purl/10289824
- [A11] IDEAS, Tetlock (2007), *JF* 62(3): 1139-1168. https://ideas.repec.org/a/bla/jfinan/v62y2007i3p1139-1168.html ; PDF https://www.columbia.edu/~pt2238/papers/Tetlock_Media_Sentiment_JF.pdf
- [A12] García (2013), "Sentiment during Recessions", *JF* 68(3). https://vivo-cub.colorado.edu/display/pubid_138060 ; WP https://nbs.rs/export/sites/NBS_site/documents/seminari/2011/DiegoGarcia_wp2.pdf
- [A13] Loughran-McDonald, SSRN 1331573. https://papers.ssrn.com/abstract=1331573 ; IDEAS https://ideas.repec.org/a/bla/jfinan/v66y2011i1p35-65.html
- [A14] Da-Engelberg-Gao, abstract: https://academicnewsletter.sufe.edu.cn/info/360414 ; WP https://rady.ucsd.edu/faculty/directory/engelberg/pub/portfolios/GOOGLE.pdf ; https://freakonomics.com/2011/10/07/can-google-searches-predict-stock-price-performance ; IDEAS https://ideas.repec.org/a/bla/jfinan/v66y2011i5p1461-1499.html
- [A15] Réplicas (tesis BI): https://biopen.bi.no/bi-xmlui/handle/11250/2479644 ; https://biopen.bi.no/bi-xmlui/handle/11250/2622686
- [A16] Barber-Lee-Liu-Odean, PDF 2011. https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf ; versión publicada https://www.escholarship.org/content/qt7k75v0qx/qt7k75v0qx.pdf
- [A17] Martineau (2022), *CFR* 11(3-4). https://ideas.repec.org/a/now/jnlcfr/104.00000122.html ; PDF https://cfr.ivo-welch.info/published/papers/martineau2021rest.pdf
- [A18] UCLA Anderson Review, "Is Post-Earnings Announcement Drift a Thing Again?" (21-ene-2026). https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again/
- [A19] McLean & Pontiff (2016), *JF* 71(1): 5-32. https://ivey.uwo.ca/media/3775549/pontiff.pdf
- [A20] Jensen-Kelly-Pedersen (2023), *JF* 78(5). https://www.nber.org/papers/w28432
- [A21] Ozkan & Trzeciakiewicz, insiders en Reino Unido 2000-2010. https://hull-repository.worktribe.com/output/436844/informative-content-of-insider-purchases-evidence-from-the-financial-crisis
- [A22] Estudio Wharton sobre Form 4 tardíos. https://faculty.wharton.upenn.edu/?p=32560

### Tarea 2
- [B1] https://academicnewsletter.sufe.edu.cn/info/356150
- [B2] Gao et al., WP completo: https://c.mql5.com/forextsd/forum/173/intraday_momentum_-_the_first_half-hour_return_predicts_the_last_half-hour_return.pdf
- [B3] https://www.quantconnect.com/research/15348/intraday-etf-momentum/
- [B4] https://www.cxoadvisory.com/momentum-investing/intraday-stock-price-momentum-and-reversal-trading/
- [B5] https://ideas.repec.org/a/eee/jfinec/v142y2021i1p377-403.html ; PDF https://academicweb.nd.edu/~zda/intramom.pdf
- [B6] https://academicweb.nd.edu/~zda/EOD.pdf ; https://www.eur.nl/en/news/end-day-reversal-pattern-second-place-quantpedia-awards-2025
- [B7] https://papers.ssrn.com/abstract=4416622
- [B8] https://concretumgroup.com/wp-content/uploads/2026/02/Can-Day-Trading-Really-Be-Profitable.pdf
- [B9] https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content
- [B10] Réplica independiente ORB (25-sep-2026): https://www.mql5.com/en/blogs/post/776235
- [B11] https://www.sfi.ch/de/publications/n-24-97-beat-the-market-an-effective-intraday-momentum-strategy-for-s-p500-etf-spy
- [B12] https://quantifiedstrategies.substack.com/p/systematic-intraday-trend-following
- [B13] https://eprints.lse.ac.uk/87481/
- [B14] https://ideas.repec.org/a/pal/assmgt/v12y2011i2d10.1057_jam.2011.2.html
- [B15] https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf
- [B16] https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/
- [B17] https://ideas.repec.org/a/bla/jfinan/v70y2015i1p329-371.html ; https://cepr.org/voxeu/columns/predictable-movements-asset-prices-around-fomc-meetings
- [B18] https://ideas.repec.org/a/eee/finlet/v40y2021ics1544612320315956.html ; https://www.skidmore.edu/economics/documents/KurovWolfeGilbert-TheDisappearingPre-FOMC-Announce-Drift-200914.pdf
- [B19] https://www.bis.org/publ/work1079.pdf
- [B20] https://researchonline.lse.ac.uk/id/eprint/106215
- [B21] https://www.bnnbloomberg.ca/zero-day-options-are-reordering-the-way-the-stock-market-behaves-1.1921930
- [B22] https://www.maths.ox.ac.uk/node/67396
- [B23] https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101 ; https://ideas.repec.org/p/fgv/eesptd/525.html
- [B24] Wiecki et al. (2016), "All that Glitters Is Not Gold": https://c.mql5.com/forextsd/forum/208/All%20that%20Glitters%20Is%20Not%20Gold%20-%20Comparing%20Backtest%20and%20Out-of-Sample%20Performance%20on%20a%20Large%20Cohort%20o.pdf

### Tarea 3
- [C1] https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-500-etf-trust-spy
- [C2] https://www.invesco.com/qqq-etf/en/home.html ; https://www.etf.com/sections/news/etfs-highest-lowest-trading-spreads
- [C3] https://www.ishares.com/us/products/239710/ishares-russell-2000-etf
- [C4] https://www.ssga.com/us/en/intermediary/etfs/spdr-dow-jones-industrial-average-etf-trust-dia
- [C5] https://www.ssga.com/us/en/intermediary/etfs/spdr-gold-shares-gld
- [C6] https://www.ssga.com/us/en/intermediary/etfs/technology-select-sector-spdr-fund-xlk
- [C7] https://www.ssga.com/us/en/intermediary/etfs/financial-select-sector-spdr-fund-xlf
- [C8] https://www.ssga.com/us/en/intermediary/etfs/energy-select-sector-spdr-fund-xle
- [C9] https://www.ssga.com/us/en/intermediary/etfs/health-care-select-sector-spdr-fund-xlv
- [C10] https://www.ishares.com/us/products/239454/ishares-20-year-treasury-bond-etf
- [C11] https://www.ishares.com/us/products/239681/ishares-msci-south-korea-capped-etf
- [C12] https://www.ishares.com/us/products/239536/ishares-china-largecap-etf
- [C13] https://www.ishares.com/us/products/239619/ishares-msci-china-etf
- [C14] https://www.ishares.com/us/products/239637/ishares-msci-emerging-markets-etf
- [C15] https://www.ishares.com/us/products/239623/ishares-msci-eafe-etf
- [C16] https://kraneshares.com/kweb/
- [C17] SEC Fee Rate Advisory 2026-2 (27-feb-2026): https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2
- [C18] https://www.sec.gov/files/rules/other/2026/34-104909.pdf
- [C19] https://www.finra.org/rules-guidance/notices/information-notice-20260317
- [C20] https://www.finra.org/rules-guidance/rule-filings/sr-finra-2024-019/fee-adjustment-schedule
- [C21] https://www.finra.org/sites/default/files/2026-09/SR-FINRA-2026-021.pdf
- [C22] https://www.finra.org/rules-guidance/guidance/faqs/trading-activity-fee
- [C23] https://www.sec.gov/files/rules/sro/finra/2026/34-105226.pdf
- [C24] https://www.sec.gov/files/rules/sro/finra/2026/34-104572.pdf
- [C25] FINRA Regulatory Notice 26-10 (20-abr-2026): https://www.finra.org/rules-guidance/notices/26-10
- [C26] https://www.finra.org/sites/default/files/2026-04/Regulatory-Notice-26-10-Attachment-A.pdf
- [C27] https://www.finra.org/investors/insights/intraday-margin-requirements
- [C28] https://international.schwab.com/story/sec-approves-scrapping-25000-day-trader-minimum
- [C29] https://cdn1.benzinga.com/trading-ideas/movers/26/06/53007723/robinhood-webull-interactive-brokers-set-to-gain-as-pdt-rule-dies-today
- [C30] https://docs.alpaca.markets/docs/intraday-margin-rule-for-non-leverage-margin-accounts
- [C31] https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/new-t1-settlement-cycle-what-investors-need-know-investor-bulletin
- [C32] https://www.sec.gov/exams/educationhelpguidesfaqs/t1-faq
- [C33] https://www.investor.gov/additional-resources/general-resources/glossary/freeriding
- [C34] https://www.sec.gov/investor/alerts/cashaccounts.pdf
- [C35] https://ally.com/stories/invest/what-are-unsettled-funds
