# 07 — Capa de conocimiento: fuentes, costos, legalidad y evidencia

> Fecha de consulta de todas las fuentes: **2026-10-21** (salvo que se indique otra).
> Contexto: uso personal NO comercial, residente en México, horizonte días-semanas, EE.UU. primero, luego Corea y HK/China.
> Regla del proyecto: **ninguna fuente se paga ni se mantiene si no demuestra poder predictivo fuera de muestra.**

## Convenciones

- **[EVIDENCIA]**: confirmado en documentación oficial o paper revisado por pares consultado/conocido.
- **[MARKETING]**: afirmación del proveedor sin validación independiente.
- **[NO VERIFICADO]**: dato de terceros, de memoria, o que no pude confirmar en la fuente oficial hoy (sitio bloqueado, página sin el dato, etc.). **Hay que confirmarlo antes de presupuestar o programar contra él.**
- Los números `[n]` remiten a la lista de fuentes al final.

---

## 1. Resumen ejecutivo

1. **P0 (gratis, legal, primaria, point-in-time nativo):** SEC EDGAR (submissions + XBRL + Form 4 + 8-K), con el `acceptanceDateTime` como sello temporal. Es la única fuente donde el "cuándo lo supo el mercado" viene garantizado por el regulador.
2. **P1:** OpenDART (Corea, gratis con API key), noticias Benzinga vía Alpaca (si el plan gratuito lo sigue incluyendo), GDELT, Reddit Data API (no comercial), OpenFIGI para resolución de entidades.
3. **P2 / prueba con presupuesto acotado:** X API pago por uso (≈0.005 USD por post leído), transcripciones de earnings calls por API de pago, StockTwits (estado de la API incierto).
4. **Descartar:** raspar X, Seeking Alpha, HKEXnews o Google News (términos lo prohíben o es frágil); TikTok Research API (no elegible desde México como particular); RavenPack/LSEG (precio institucional).
5. **Evidencia:** las señales de texto con mejor respaldo reciente para días-semanas son (a) noticias procesadas con modelos modernos (Ke-Kelly-Xiu; Lopez-Lira-Tang) — pero el grueso del efecto ocurre en 0-2 días y se concentra en small caps y costos altos; (b) insiders "oportunistas" Form 4 (Cohen-Malloy-Pomorski); (c) cambios en 10-K/10-Q ("Lazy Prices", horizonte meses). Sentimiento de redes: evidencia débil o de reversión; Bollen 2011 no replicó. PEAD en large caps está prácticamente muerto desde ~2006 (Martineau 2022), con debate abierto.

---

## 2. Tabla maestra de fuentes

Leyenda latencia: RT = tiempo real (segundos-minutos); D+1 = siguiente día.

| # | Fuente | Mercado | Costo/mes (USD) | Términos / legalidad de scraping | Latencia | Profundidad histórica | Evidencia de valor predictivo | Prioridad |
|---|---|---|---|---|---|---|---|---|
| 1 | **SEC EDGAR APIs** (data.sec.gov: submissions, companyfacts, companyconcept, frames) | EE.UU. | 0 | Pública, sin API key. Política de acceso justo: **máx. 10 req/s** y **User-Agent con nombre + email** obligatorio [1][2] [EVIDENCIA] | Submissions ~1 s; XBRL ~1 min tras difusión [1] | Filings desde 1993-2001 (EDGAR completo); XBRL desde ~2009 | Fundamento de casi toda la evidencia (10-K, 8-K, Form 4) [C3-C6] | **P0** |
| 2 | **EDGAR bulk** (`submissions.zip`, `companyfacts.zip`) | EE.UU. | 0 | Igual que #1 | Se reconstruyen cada noche ~3:00 a.m. ET [1] | Completa | Base para backtests sin pegarle a la API | **P0** |
| 3 | **EDGAR RSS / índices diarios / Feed** | EE.UU. | 0 | Igual que #1. Índices diarios se publican ~22:00 ET [2] | RSS "latest filings" casi RT; índice diario D+0 noche | Índices desde 1993; RSS XBRL mensual desde 2005-04 [2] | Detección temprana de 8-K y Form 4 | **P0** |
| 4 | **EDGAR full-text search (efts.sec.gov)** | EE.UU. | 0 | Endpoint usado por la web de la SEC; no está documentado como API formal [NO VERIFICADO]; respetar 10 req/s | RT | Desde 2001 [NO VERIFICADO] | Útil para descubrir temas, no como señal | P1 |
| 5 | **Form 4 (insiders)** vía EDGAR | EE.UU. | 0 | Igual que #1. Form 3/4/5 se aceptan hasta las 22:00 ET el mismo día [2] | Plazo legal 2 días hábiles tras la operación | 2003+ en XML estructurado | Compras "oportunistas" ≈ 0.8-1.0 %/mes de alfa (long-short) [C6] | **P0** |
| 6 | **13F** vía EDGAR | EE.UU. | 0 | Igual que #1 | 45 días tras fin de trimestre (información vieja) | 1999+ | Débil para días-semanas (rezago enorme) | P2 |
| 7 | **FINRA short interest / SEC FTD** | EE.UU. | 0 | Archivos públicos descargables | Short interest 2×/mes con ~1 semana de rezago; FTD quincenal | Años | Short interest alto predice retornos bajos (mensual); mencionar solo | P2 |
| 8 | **Put/call ratio (Cboe, gratis diario)** | EE.UU. | 0 | Datos publicados por Cboe; revisar términos de redistribución | D+0 | Años | Evidencia mixta a nivel mercado | P2 |
| 9 | **OpenDART** (opendart.fss.or.kr) | Corea | 0 | Abierto a "cualquiera (individuos, empresas, instituciones)" con **API key** [3]. Límite diario: **no lo pude confirmar** (se cita ~20,000/día; la librería dart-fss advierte bloqueo si >100 req/min) [4] [NO VERIFICADO] | RT al publicarse en DART | Disclosures desde ~1999; estados financieros estructurados desde 2015 [NO VERIFICADO] | Sin evidencia específica revisada; análoga a EDGAR | **P1** (P0 al llegar a Corea) |
| 10 | **KIND (kind.krx.co.kr)** | Corea | 0 | Web de KRX, en coreano; sin API pública documentada [NO VERIFICADO]. No raspar sin revisar términos | RT | Años | Duplica DART para avisos de bolsa | P2 |
| 11 | **HKEXnews** | HK | 0 (web) / licencia (feed) | Términos de HKEX **prohíben acceso programático/scripted y recuperación sistemática para crear bases de datos sin permiso escrito** [5]. Existe un "Issuer Information Feed Service" con licencia de pago [6] [NO VERIFICADO precio] | RT | ~1999+ | Sin evidencia revisada | **Descartar scraping**; feed solo si HK se vuelve prioritario |
| 12 | **CNINFO** (A-shares) | China | 0 web | Sin API oficial abierta documentada para extranjeros [NO VERIFICADO]; revisar términos antes de cualquier cosa | RT | Años | — | P2 (más adelante) |
| 13 | **Benzinga vía Alpaca News API** | EE.UU. | 0 (plan gratis, si sigue incluido) / 99 (Algo Trader Plus) | API con cuenta Alpaca. Fuente: Benzinga; ~130 artículos/día; historia desde 2015; WebSocket RT [7]. Al lanzarse era gratis con límite de 200 req/min [8]; la página de precios actual no menciona news [9] [NO VERIFICADO hoy] | RT | 2015+ | Ver Ke-Kelly-Xiu / Lopez-Lira-Tang [C8][C9] | **P1** |
| 14 | **Benzinga vía Massive (ex-Polygon)** | EE.UU. | Stocks Starter ~29; add-on Benzinga sin precio público [10] [NO VERIFICADO] | Licencia del proveedor; no redistribuir | RT | Años | Igual que #13 | P2 |
| 15 | **GDELT** | Global (incl. Corea, HK) | 0 | Datos abiertos, uso libre con atribución | Actualización cada 15 min | 2015+ (GDELT 2.0) | Evidencia académica débil/ruidosa para acciones individuales [NO VERIFICADO paper específico] | P1 (contexto macro/geopolítico) |
| 16 | **Google News RSS** | Global | 0 | Sin API oficial; uso de feeds para apps automatizadas no está claramente permitido por términos de Google [NO VERIFICADO] | RT | Corta (no histórico) | — | **Descartar** como fuente sistemática |
| 17 | **Finnhub news / transcripts** | EE.UU.+global | Free tier para news; transcripts y audio son **premium** [11] [NO VERIFICADO precio] | API con licencia | RT | Variable | — | P2 |
| 18 | **NewsAPI.org** | Global | Developer 0 (100 req/día, **24 h de retraso**, 1 mes, solo desarrollo); Business **449**; Advanced **1,749** [12] | El free **no permite producción**; contenido truncado | RT (pago) | 5 años (pago) | Ninguna específica | **Descartar** (caro para lo que da) |
| 19 | **Tiingo news** | EE.UU. | Incluido en planes Tiingo (~10-30) [NO VERIFICADO] | API con licencia | RT | ~2016+ [NO VERIFICADO] | — | P2 |
| 20 | **Marketaux** | Global | Free limitado; pagos ~desde decenas de USD [NO VERIFICADO] | API | RT | Corta | — | P2 |
| 21 | **Alpha Vantage NEWS_SENTIMENT / EARNINGS_CALL_TRANSCRIPT** | EE.UU. | Free 25 req/día [NO VERIFICADO]; premium desde ~50 | API. Transcripts con ~15 años de historia según terceros [11] [NO VERIFICADO] | D+0 | ~2010+ | Sentimiento "precocinado" = [MARKETING] hasta probarlo | P2 |
| 22 | **FMP (Financial Modeling Prep)** — calendario y transcripts | EE.UU. | ~20-100 según plan [NO VERIFICADO] | API con licencia | D+0 | Años | — | P1 para calendario de resultados (si se paga un plan) |
| 23 | **API Ninjas earnings transcripts** | EE.UU. | Free key con límites [11] [NO VERIFICADO] | API | D+0 | Variable | — | P2 |
| 24 | **Seeking Alpha / Motley Fool transcripts** | EE.UU. | — | Términos de Seeking Alpha prohíben "spider, robot, scraper" [13] (copia de terceros; [NO VERIFICADO] texto oficial). Motley Fool: transcripción con copyright, scraping no autorizado | D+0 | Años | — | **Descartar scraping** |
| 25 | **Quartr / Koyfin / LSEG (Refinitiv) / RavenPack** | Global | Quartr y Koyfin decenas-cientos/mes; LSEG y RavenPack institucional (miles-decenas de miles/año) [NO VERIFICADO] | Licencias comerciales | RT | Profunda | RavenPack tiene literatura académica abundante | **Descartar** (referencia) |
| 26 | **Yonhap (inglés)** | Corea | 0 web | Revisar términos; usar RSS oficial si existe [NO VERIFICADO] | RT | — | — | P2 |
| 27 | **X API (pago por uso)** | Global | Variable: **0.005 USD por post leído**, 0.010 por usuario; **tope 3 M posts/mes** en pay-per-use [14] | Scraping prohibido por ToS de X | RT | Búsqueda completa solo en tiers altos [NO VERIFICADO] | Débil/inconsistente [C1][C2] | P2 (piloto ≤20 USD/mes) |
| 28 | **Reddit Data API** | Global | 0 no comercial (con aprobación) | ~100 QPM por cliente OAuth; comercial requiere acuerdo aparte [15] [NO VERIFICADO en sitio oficial: bloqueado] | RT | Solo lo que exponga la API (sin Pushshift) | Mixta: WSB tiene algo de información pero con riesgo de reversión [C3][C4] | P1 (barato de probar) |
| 29 | **StockTwits API** | EE.UU. | ? | Estado de registro de nuevas apps **incierto**; integraciones de terceros reportan que se retiró acceso (2024) [16] [NO VERIFICADO] | RT | — | Cookson-Niessner: desacuerdo predice volumen, no retornos claros [C2] | P2 (si abre acceso) |
| 30 | **TikTok Research API** | — | — | Solo académicos en EE.UU./EEE/UK/Canadá/Suiza y ONGs selectas; **México no es elegible** [17] | — | — | Ninguna | **Descartar** |
| 31 | **YouTube Data API** | Global | 0 (cuota 10,000 unidades/día) [NO VERIFICADO hoy] | API oficial, ToS de Google | RT | Metadatos completos | Ninguna seria para retornos | P2 |
| 32 | **Google Trends API (alpha)** | Global | Sin precio publicado | Alpha por solicitud, acceso gradual; 1,800 días de historia, valores relativos [18] | D+1 | ~5 años | Evidencia académica de "atención" (Da-Engelberg-Gao 2011) a nivel semanal [NO VERIFICADO hoy] | P2 (solicitar acceso; evitar pytrends no oficial) |
| 33 | **OpenFIGI** | Global | 0 | API pública gratis; con key 250 req/min y 100 jobs por request; sin key 25 req/min y 10 jobs [19] | — | — | Infraestructura (resolución de entidades) | **P0** |

---

## 3. Fuentes primarias — detalle

### 3.1 SEC EDGAR (EE.UU.) — P0

- **APIs** en `data.sec.gov`, JSON, sin autenticación ni API key, sin CORS [1]:
  - `/submissions/CIK##########.json` — historia de filings del emisor, nombres anteriores, tickers y bolsas. Actualización "en tiempo real, típicamente en menos de un segundo" [1].
  - `/api/xbrl/companyfacts/CIK##########.json` — todos los hechos XBRL de un emisor.
  - `/api/xbrl/companyconcept/...` — un concepto por emisor.
  - `/api/xbrl/frames/...` — corte transversal por periodo (`CY2025Q3I`, etc.). XBRL se actualiza en ~1 minuto [1].
- **Bulk:** `companyfacts.zip` y `submissions.zip`, reconstruidos cada noche ~3:00 a.m. ET [1].
- **Acceso justo:** **máximo 10 solicitudes/segundo**; User-Agent declarando empresa/nombre y correo de contacto (ej. `radar-mercados <nombre> <correo-de-contacto>`) [2]. Exceder = bloqueo temporal de IP.
- **Horarios clave para point-in-time** [2]: EDGAR acepta filings 6:00-22:00 ET en días hábiles; lo presentado después de las **17:30 ET** se difunde el siguiente día hábil, **excepto Forms 3/4/5, que se aceptan hasta las 22:00 ET** con fecha del mismo día.
- **Sello temporal correcto:** usar `acceptanceDateTime` (campo en submissions y en el header `<ACCEPTANCE-DATETIME>` del filing), **no** `filingDate` ni `reportDate`. Un 8-K aceptado a las 16:45 ET solo es "conocible" para la sesión siguiente (o after-hours). [EVIDENCIA — campo presente en la API de submissions; regla de negocio propia].
- **RSS:** feed "latest filings" (`/cgi-bin/browse-edgar?action=getcurrent&output=atom`) y RSS XBRL mensuales desde 2005 [2]. El índice diario (`/Archives/edgar/daily-index`) se actualiza ~22:00 ET [2].
- **Full-text search (`efts.sec.gov/LATEST/search-index`)**: es el backend de la búsqueda web de la SEC; útil pero no está listado como API oficial en la página de APIs [1] → tratar como no garantizado.
- **Formas relevantes:** 8-K (eventos materiales; ítems 1.01, 2.02 resultados, 5.02 cambios de directivos), Form 4 (insiders, XML estructurado), 10-K/10-Q (texto para "Lazy Prices"), 13F (rezago 45 días, poco útil para días-semanas), SC 13D/G (activistas).

### 3.2 Corea — OpenDART y KIND

- **OpenDART** [3]: la página oficial dice que "cualquiera que desee usarlo (individuos, empresas, instituciones)" puede hacerlo; se requiere **solicitar una API key** (40 caracteres según librerías [4]). Ofrece 6 grupos de API (DS001-DS006): información de divulgación pública, información clave de informes periódicos, estados financieros de informes periódicos, participaciones accionarias, informes de hechos relevantes, y registros de valores; 83 servicios listados; descarga del documento original en **XML** y de **estados financieros XBRL** [3].
- **Límite diario:** la cifra de **~20,000 llamadas/día no la pude confirmar** en las páginas consultadas (está en el FAQ/"이용한도" que no cargó). La documentación de `dart-fss` advierte restricciones con **>100 solicitudes por minuto** [4]. [NO VERIFICADO] → confirmar al registrar la key.
- **Idioma:** coreano (existe versión en inglés del portal, pero los documentos y campos están en coreano). Requiere traducción/LLM o diccionario de cuentas K-IFRS.
- **KIND (KRX):** avisos de bolsa (suspensiones, avisos de inversión, divulgaciones de bolsa). Sin API pública documentada; no raspar sin revisar términos. Prioridad baja porque DART cubre la mayoría.

### 3.3 Hong Kong y China

- **HKEXnews**: no encontré API ni RSS oficial en el portal [20]. Los **términos de uso de HKEX prohíben** acceder "por medios programáticos, scripted o mecánicos" y la "recuperación sistemática para construir bases de datos" sin permiso escrito [5]. → **No raspar.** La vía legal es el *Issuer Information Feed Service* (licencia; precio no público) [6] [NO VERIFICADO] o un proveedor de datos con licencia.
- **CNINFO** (A-shares, 巨潮资讯): portal oficial de divulgación de SZSE/SSE; no confirmé API abierta para extranjeros [NO VERIFICADO]. Dejar para fase posterior.

### 3.4 Calendarios de resultados y transcripciones

- **Calendario gratis y legal:** las fechas reales se pueden inferir de EDGAR (8-K ítem 2.02 con `acceptanceDateTime`) *ex post*; para calendario *ex ante* se necesita proveedor (FMP, Finnhub, Alpha Vantage, Nasdaq). El 8-K 2.02 es la fuente point-in-time más limpia de "cuándo salió el resultado".
- **Transcripciones:** no son documentos públicos de la SEC (excepto cuando se adjuntan como exhibit, raro). Las transcripciones tienen copyright del transcriptor.
  - Seeking Alpha: términos prohíben scrapers [13]; Motley Fool: copyright, sin licencia de reutilización. **Descartar raspado.**
  - APIs de pago (Finnhub premium, Alpha Vantage, FMP, API Ninjas, EODHD) [11] [NO VERIFICADO precios]: rango típico 0-100 USD/mes para un particular. Alternativa casi gratis y legal: **audio del webcast** (público en IR del emisor) + **Whisper local** en la RTX 5080 → transcripción propia. Revisar términos de cada sitio de IR.
  - Quartr/Koyfin/LSEG: comercial, fuera de presupuesto.

### 3.5 Noticias

- **Alpaca News (Benzinga)** [7][8][9]: REST + WebSocket, desde 2015, ~130 artículos/día. Nota: el feed RT incluía solo notas del equipo de Benzinga, no comunicados de prensa (reporte de foro [8]). Si el plan gratuito sigue incluyendo news, es la mejor relación costo/valor para EE.UU.
- **GDELT**: gratis, global, cada 15 min; muy ruidoso para emisores individuales; mejor como contexto macro/geopolítico (útil para Corea/HK).
- **NewsAPI.org** [12]: free solo para desarrollo, 24 h de retraso → inútil para trading; Business 449 USD/mes. **Descartar.**
- **RavenPack**: referencia académica (muchos papers lo usan) pero precio institucional.
- **Corea:** Yonhap (inglés) + títulos de DART; **HK:** prensa en inglés (SCMP, RTHK) solo vía RSS oficiales si sus términos lo permiten.

---

## 4. Redes sociales — costos reales 2026 y términos

| Plataforma | Costo real (oct-2026) | Límites | Términos / riesgo | Veredicto |
|---|---|---|---|---|
| **X (Twitter) API** | **Pago por uso** desde inicios de 2026: **0.005 USD por post leído**, 0.010 por usuario leído, 0.001 por like/mute/block; "owned reads" 0.001; sin suscripción ni mínimo; tope **3 M posts leídos/mes** (más volumen = Enterprise) [14]. Los planes Basic (200 USD/mes) y Pro (5,000 USD/mes) quedaron solo para suscriptores existentes; el Free quedó prácticamente eliminado salvo apps de "bien público" [21][22] [terceros; el detalle de Basic/Pro no aparece en la página oficial]. Enterprise desde ~42,000 USD/mes [21] [NO VERIFICADO]. | Recursos idénticos dentro de 24 h UTC se cobran una vez (garantía "suave") [14] | ToS prohíbe scraping. X **perdió** su demanda contra Bright Data (N.D. Cal., mayo 2024: el juez Alsup desestimó por preemption de copyright y falta de daño) [23] — pero eso **no autoriza** a un particular a raspar: el riesgo de bloqueo de cuenta/IP y de violación contractual sigue. | P2: piloto con tope de gasto (ej. 20 USD = 4,000 posts/mes) sobre una lista de ~50 tickers; solo seguir si pasa la prueba OOS. |
| **Terceros para X** (twitterapi.io, Apify actors, SocialData, etc.) | Baratos (centavos por mil tweets) [NO VERIFICADO] | — | Operan raspando o con cuentas; **violan ToS de X**; riesgo de que desaparezcan sin aviso (inestables) y de que los datos no sean point-in-time | **Descartar** (incompatible con la regla de respetar términos) |
| **Reddit Data API** | Gratis para uso **no comercial** aprobado; ~100 QPM por cliente OAuth [15] [NO VERIFICADO oficial; redditinc.com bloqueó la consulta]. Desde fines de 2025 la "Responsible Builder Policy" cerró el registro instantáneo de apps: hay que **solicitar acceso y esperar aprobación** [15] [NO VERIFICADO]. Comercial: acuerdo aparte; el famoso **0.24 USD/1,000 llamadas** (2023) es histórico, no lo encontré como precio vigente oficial [15]. | 100 QPM | Pushshift ya no es público. Prohibido usar datos para entrenar modelos sin permiso [NO VERIFICADO]. | **P1**: barato, solicitar acceso para r/wallstreetbets, r/stocks; guardar con fecha de ingesta propia. |
| **StockTwits** | Desconocido | — | Documentación de API existe (v2, OAuth), pero integraciones de terceros reportan retiro de acceso desde 2024 [16]; no pude cargar el portal oficial (403) [NO VERIFICADO]. Raspar la web: no. | P2 condicionada a acceso oficial. |
| **TikTok** | — | — | Research API solo para académicos de EE.UU./EEE/UK/Canadá/Suiza, ONGs en UE y casos en Brasil; requiere afiliación institucional y revisión ética [17]. Display API solo muestra contenido del propio usuario autenticado. | **Descartar.** |
| **YouTube Data API** | Gratis, cuota estándar 10,000 unidades/día (búsqueda = 100 unidades) [NO VERIFICADO hoy] | ~100 búsquedas/día | ToS de Google | P2: solo metadatos/conteos de videos de "finfluencers"; sin evidencia de valor. |
| **Google Trends** | API oficial **alpha** (anunciada 2025-07-24), por solicitud, sin precio publicado; 1,800 días, agregación diaria/semanal/mensual, filtros por región [18]. `pytrends` es no oficial (raspa) y se rompe con frecuencia. | — | Usar solo la API oficial si dan acceso | P2: solicitar acceso (categoría no comercial). |

---

## 5. Evidencia de poder predictivo

Formato: **hallazgo · horizonte · magnitud · ¿sobrevive costos? · ¿decayó?** Las magnitudes son las reportadas por los autores; las cito de memoria salvo donde indico consulta [NO VERIFICADO las cifras exactas — revisar PDFs antes de usarlas como benchmark].

### 5.1 Redes sociales

- **C1. Bollen, Mao & Zeng (2011), "Twitter mood predicts the stock market"**, *J. Computational Science*. Afirmó 87.6 % de acierto direccional del DJIA con el "mood" de Twitter. · Diario · · **No replicó**: muestra corta (feb-dic 2008), muchas pruebas, y fondos que lo intentaron (Derwent Capital) cerraron. Lebedeva/ otros réplicas no encontraron efecto robusto. → **Ejemplo de manual de sobreajuste.** [EVIDENCIA de falla: consenso en la literatura; NO VERIFICADO réplica específica hoy]
- **C2. Cookson & Niessner (2020), "Why Don't We Agree? Evidence from a Social Network of Investors"**, *Journal of Finance*. Con StockTwits: el desacuerdo entre inversionistas (sobre todo entre "modelos" distintos de inversión) predice **volumen** anormal; la relación con retornos es débil. · Diario · Señal de volumen, no de dirección. Otros trabajos con StockTwits (Renault 2017, *JBF*) encuentran que el sentimiento de la primera media hora predice el retorno de la última media hora del índice — **intradía**, fuera del horizonte del proyecto.
- **C3. Bradley, Hanousek, Jame & Xiao (2024), "Place Your Bets? The Value of Investment Research on Reddit's Wallstreetbets"**, *Review of Financial Studies*. Las recomendaciones "DD" de WSB predecían retornos positivos **antes** del episodio GameStop (ene-2021), pero el valor **desapareció después**, cuando la comunidad creció y se llenó de ruido. · Días-semanas · Pequeño · Decayó. 
- **C4. Literatura de meme stocks** (p. ej. Barber, Huang, Odean & Schwarz 2022, *JF*, "Attention-Induced Trading and Returns: Evidence from Robinhood Users"): las compras por atención masiva (herding) predicen **retornos negativos** posteriores (~-5 % en 20 días para los "top" de Robinhood). · 1-4 semanas · Señal **contraria**, más útil para evitar/shortear (shortear meme stocks tiene costos de préstamo altísimos).
- **Conclusión redes:** la evidencia apoya, como mucho, (a) atención extrema → reversión, (b) volumen. **No** hay evidencia robusta de que el "sentimiento" de X/StockTwits prediga retornos direccionales días-semanas netos de costos en large caps. Pagar X API solo se justifica como experimento barato.

### 5.2 Noticias

- **C7. Tetlock (2007), "Giving Content to Investor Sentiment"**, *JF*. Pesimismo en la columna "Abreast of the Market" del WSJ predice caída del Dow al día siguiente y **reversión** en la semana. · 1-5 días · Pequeño · Efecto de sentimiento, no información; se revierte.
- **Tetlock, Saar-Tsechansky & Macskassy (2008)**, *JF*: palabras negativas en noticias de empresa predicen ganancias bajas y retornos con subreacción breve (1 día).
- **C8. Ke, Kelly & Xiu (2019/2021), "Predicting Returns with Text Data"** (NBER WP 26186). Modelo SESTM entrenado con Dow Jones Newswires: estrategia long-short diaria con Sharpe muy alto (~4.3 equal-weighted antes de costos, reportado), pero **la mayor parte del retorno se concentra en el día 0-1** y en acciones pequeñas; con costos realistas el alfa cae mucho, y se mantiene algo de deriva hasta ~unos días. · 0-5 días · Alto bruto, moderado neto · El efecto rápido es capturado por HFT; para un particular con datos retrasados casi no queda.
- **C9. Lopez-Lira & Tang (2023), "Can ChatGPT Forecast Stock Price Movements? Return Predictability and Large Language Models"** (arXiv 2304.07619 / SSRN). Puntajes de ChatGPT sobre titulares predicen el retorno del día siguiente; supera a diccionarios; efecto mayor en small caps y tras noticias negativas. · 1 día · Significativo · **Críticas:** (i) **look-ahead**: si el modelo vio el periodo de prueba en su entrenamiento, "sabe" lo que pasó; los autores lo mitigaron evaluando después del corte de conocimiento de GPT. (ii) **Glasserman & Lin (2023)** [24] separan *look-ahead* vs *distraction* (el modelo usa lo que sabe de la empresa): fuera de muestra el look-ahead no fue el problema principal, pero la "distracción" sí, sobre todo en large caps; anonimizar la empresa ayuda. (iii) Trabajos 2025-2026 [25][26] encuentran firma de contaminación por look-ahead en ventanas pre-corte y proponen LLMs "cronológicamente consistentes" (entrenados solo con datos hasta la fecha t). (iv) El efecto decae conforme los LLMs se masifican (predicción teórica; los propios autores lo sugieren).
- **Conclusión noticias:** hay señal real pero **rápida** (0-2 días) y concentrada donde operar es caro. Para horizonte días-semanas, el valor más plausible está en **eventos estructurados** (guía, M&A, cambios de directivos, demandas) más que en "sentimiento" genérico.

### 5.3 Filings

- **C5. Loughran & McDonald (2011), "When Is a Liability Not a Liability?"**, *JF*. Los diccionarios genéricos (Harvard GI) clasifican mal el lenguaje financiero (~3/4 de las palabras "negativas" no lo son en finanzas); proponen listas LM. Relación del tono del 10-K con retornos alrededor del filing: modesta. **Uso práctico:** diccionario LM como baseline gratis y transparente.
- **C5b. Cohen, Malloy & Nguyen (2020), "Lazy Prices"**, *JF*. Las empresas que **cambian** sustancialmente el texto de su 10-K/10-Q respecto al anterior tienen retornos futuros bajos; long "no cambian" / short "cambian": ~**22 % anual** en el portafolio de 5 factores (reportado ~188 pb/mes en algunas especificaciones). Efecto se acumula en **meses** (hasta 12-18), no hay reversión → el mercado no lo procesa. · Meses · Grande · Al ser de baja rotación, **sobrevive costos** razonablemente. Publicado 2020; posible decaimiento post-publicación [NO VERIFICADO estudios de réplica 2023+]. **Muy relevante y barato:** solo requiere EDGAR + similitud de texto (coseno/embeddings).
- **C6. Cohen, Malloy & Pomorski (2012), "Decoding Inside Information"**, *JF*. Distinguen insiders "rutinarios" (operan el mismo mes cada año) de "oportunistas". Solo las operaciones oportunistas predicen: long-short value-weighted ~**82 pb/mes** (~10 % anual); las rutinarias ≈ 0. También predicen noticias futuras. · 1-6 meses · Moderado · Sobrevive costos (baja rotación). Literatura previa (Lakonishok & Lee 2001; Jeng-Metrick-Zeckhauser 2003) confirma que **compras** informan más que ventas. Decaimiento: evidencia mixta; las compras de clusters de insiders en small caps siguen citándose como anomalía viva [NO VERIFICADO dato reciente]. **P0 por costo cero.**

### 5.4 Resultados (earnings)

- **PEAD (Ball & Brown 1968; Bernard & Thomas 1989):** deriva de 60 días en la dirección de la sorpresa.
  - **Martineau (2022), "Rest in Peace Post-Earnings Announcement Drift"**, *Critical Finance Review* 11: 613-646 [27]: en **large caps el PEAD es inexistente desde ~2006**; en microcaps desapareció más recientemente. Los precios incorporan la sorpresa el día del anuncio.
  - **Contraargumento:** en 2025 dos papers aceptados afirman que PEAD "sigue vivo"; Subrahmanyam argumenta que la discrepancia es por decisiones de diseño (medida de sorpresa, ponderación, universo) [28]. Kettell-McInnis-Zhao atribuyen la caída a menor persistencia de las ganancias [27b].
  - **Para el proyecto:** no apostar a PEAD en large caps; si se prueba, usar sorpresa vs consenso **y** reacción del día 0 (EAR), small/mid caps, y medir neto de costos.
- **Tono de earnings calls:** Price, Doran, Peterson & Bliss (2012, *JBF*) — el tono de la sesión de Q&A predice retornos anormales y la deriva en los 60 días siguientes, más que el comunicado. Mayew & Venkatachalam (2012, *JF*) — afecto vocal de directivos con información incremental. Trabajos recientes con LLMs sobre calls (2023-2025) reportan mejoras, pero con el mismo riesgo de look-ahead [NO VERIFICADO cifras]. **Magnitud modesta; requiere transcripciones (costo).**

### 5.5 Síntesis para priorizar

| Señal | Horizonte | Magnitud reportada | ¿Neto de costos para particular? | Estado | Costo de dato |
|---|---|---|---|---|---|
| Insiders oportunistas (Form 4) | 1-6 meses | ~0.8 %/mes L-S | Probable | Vivo, quizá atenuado | 0 |
| Lazy Prices (cambios 10-K/Q) | 3-12 meses | ~1-2 %/mes L-S | Probable (baja rotación) | Publicado 2020; vigilar decaimiento | 0 |
| Noticias + modelo moderno | 0-2 días | Alto bruto | Dudoso (el efecto es rápido) | Decayendo con adopción LLM | 0-99 USD |
| 8-K eventos estructurados | días-semanas | Variable por tipo | Por probar | — | 0 |
| PEAD | 1-60 días | ~0 en large caps | No en large caps | Debatido | 0 (EDGAR) / calendario pago |
| Tono earnings call | días-60 días | Modesta | Por probar | — | 0-100 USD (o Whisper local) |
| Sentimiento X/StockTwits | días | Débil/no robusto | No | Bollen no replicó | 0-? USD |
| Atención extrema (Reddit/Robinhood) | 1-4 semanas | Reversión ~-5 %/20 d (top) | Útil como filtro "no comprar" | Vivo pero episódico | 0 |

---

## 6. Diseño de la base de conocimiento

### 6.1 Point-in-time (lo no negociable)

Cada registro guarda **al menos tres tiempos** (bitemporal):

| Campo | Significado | Ejemplo |
|---|---|---|
| `event_time` | Cuándo ocurrió el hecho | fecha de la operación del insider |
| `published_at` | Cuándo se hizo **público** (fuente oficial) | `acceptanceDateTime` de EDGAR; timestamp de Benzinga; `rcept_dt` de DART |
| `ingested_at` | Cuándo **nuestro sistema** lo tuvo | `now()` al guardar |
| `available_at` (derivado) | `max(published_at, ingested_at)` para datos en vivo; para histórico descargado después = `published_at` + latencia realista conservadora | — |

Reglas:
- **As-of joins:** toda unión señal↔precio es `ASOF JOIN` por `available_at <= t_decision` (DuckDB y Postgres/Timescale lo soportan; en Polars `join_asof`). Nunca unir por fecha calendario.
- **Mapeo a sesión:** convertir `available_at` a la **siguiente sesión operable** (un 8-K a las 16:45 ET → se opera en la apertura del día siguiente). Para Corea/HK usar zona horaria local (KST / HKT) y calendario de su bolsa.
- **Inmutabilidad:** nunca sobrescribir; las revisiones (10-K/A, noticias corregidas, XBRL re-expresado) son filas nuevas con su propio `published_at`. `companyfacts` mezcla valores re-expresados → para fundamentales usar el campo `filed`/`accn` de cada hecho y quedarse con el primero conocido a la fecha.
- **Sesgo de supervivencia:** mantener emisores deslistados (EDGAR los conserva; el mapeo ticker→CIK cambia en el tiempo).
- **Registro de versión del modelo:** cada puntaje de sentimiento guarda `model_id`, `model_version`, `prompt_hash` y la fecha de corte de conocimiento del modelo.

### 6.2 Estructurado vs vectores

- **Estructurado (tablas, DuckDB/Parquet o Postgres):**
  - `filings(accession, cik, form, items, accepted_at, ingested_at, url)`
  - `insider_tx(accession, cik_issuer, cik_insider, role, tx_date, code, shares, price, is_routine)`
  - `events(entity_id, event_type, published_at, source, payload_json)` — taxonomía cerrada (resultados, guía, M&A, cambio CEO, litigio, recompra, dilución).
  - `sentiment(entity_id, doc_id, published_at, model_id, score, confidence)`
  - `doc_similarity(entity_id, doc_id, prev_doc_id, cosine, jaccard)` — para "Lazy Prices".
  - `entity_map` (ver 6.3).
- **Vectores (solo para búsqueda semántica/RAG, no como fuente de señal directa):**
  - **pgvector** (extensión Postgres): madura, HNSW e IVFFlat; buena opción si ya hay Postgres/Timescale [NO VERIFICADO versión actual].
  - **LanceDB**: embebido, formato columnar Lance, bueno para muchos documentos en disco local; sin servidor [NO VERIFICADO estado 2026].
  - **DuckDB VSS**: extensión con índice HNSW; históricamente **la persistencia del índice HNSW era experimental** (requería un flag y había riesgo de corrupción/pérdida en caso de cierre abrupto) [29] [NO VERIFICADO estado en DuckDB 2.0 — la página redirige a docs 2.0 y no pude leer el contenido]. Recomendación: si se usa, tratar el índice como reconstruible desde Parquet.
  - Recomendación práctica: **DuckDB + Parquet para todo lo estructurado** y **LanceDB o pgvector** para embeddings; los embeddings siempre llevan `published_at` para poder filtrar "solo lo conocido antes de t" (filtro previo, no posterior, en la búsqueda).

### 6.3 Resolución de entidades

- Clave interna `entity_id` estable + tabla `entity_map(entity_id, scheme, value, valid_from, valid_to)` con esquemas: `CIK`, `TICKER_US`, `FIGI`/`ShareClassFIGI`, `KRX_CODE` (6 dígitos), `DART_CORP_CODE` (8 dígitos, distinto del código KRX), `HKEX_CODE` (5 dígitos), `ISIN`, `LEI`.
- Fuentes: `company_tickers.json` de la SEC (ticker↔CIK actual; el histórico sale de submissions → `formerNames`/tickers), `corpCode.xml` de OpenDART (corp_code↔stock_code) [NO VERIFICADO nombre exacto del endpoint], **OpenFIGI** para ticker+bolsa→FIGI (gratis; 250 req/min y 100 jobs por request con key) [19].
- Para noticias/redes: extracción de entidades (cashtags `$AAPL`, nombres) → candidato → validación contra `entity_map` vigente **a la fecha del documento** (los tickers se reciclan).

### 6.4 Modelos de sentimiento: local vs API

- **Local (RTX 5080, 16 GB VRAM):**
  - **FinBERT** (ProsusAI/finbert, ~110 M parámetros): clasificación pos/neg/neu de frases financieras; corre a miles de oraciones/segundo en GPU. Entrenado con Financial PhraseBank (Reuters, pre-2019) → riesgo de look-ahead bajo para periodos posteriores. Baseline obligado junto con el diccionario Loughran-McDonald.
  - Variantes: FinBERT-tone (Huang, Wang & Yang 2023, *CAR*), DeBERTa-v3 afinado en finanzas.
  - **LLMs locales 7-14B cuantizados (4-bit, ~5-9 GB VRAM)** caben en 16 GB para clasificación por evento/titular (ej. familias Llama/Qwen/Mistral). Ventaja: costo marginal 0 y reproducibilidad (versión congelada). Desventaja: su corte de conocimiento también puede contaminar backtests.
  - **Whisper** local para transcribir webcasts de earnings calls.
- **API (precios Anthropic oficiales, caché del 2026-10-06)** [30]: Claude Haiku 5.5 **0.10 / 0.50 USD** por millón de tokens (entrada/salida; hasta 100K tokens de prompt), Sonnet 5.5 **2 / 10**, Opus 5.5 **4 / 20**; Batch API **50 % de descuento**. Ejemplo: 3,000 titulares/día × 100 tokens ≈ 0.3 M tokens/día → con Haiku 5.5 en batch ≈ **centavos al mes**. El costo **no** es la restricción; la restricción es el **look-ahead**.
- **Riesgo de look-ahead con LLMs (crítico):**
  1. Todo backtest con un LLM cuyo corte de conocimiento es posterior al periodo de prueba está **contaminado** (el modelo puede "recordar" el resultado o el destino de la empresa) [24][25].
  2. Mitigaciones: (a) solo validar en periodos **posteriores** al corte del modelo (forward test real, desde hoy); (b) **anonimizar** empresa y fechas en el prompt (reduce *distraction* y look-ahead) [24]; (c) usar modelos con corte antiguo o "cronológicamente consistentes" [26]; (d) comparar contra FinBERT/LM (corte conocido) — si el LLM solo gana dentro del periodo pre-corte, es contaminación.
  3. Congelar `model_version`: los proveedores de API retiran modelos; guardar los puntajes calculados, no solo el prompt.

### 6.5 Protocolo para que una fuente "se gane su lugar"

1. Ingerir con `published_at`/`ingested_at` desde el día 1 (aunque no se use aún).
2. Definir la señal *antes* de mirar resultados (pre-registro en el repo).
3. Validación walk-forward con embargo; métricas: IC de rango por horizonte (1, 5, 20 días), retorno L-S neto de costos (spread + comisión + impacto), turnover.
4. Prueba incremental: ¿agrega sobre factores básicos (momentum, tamaño, value, reversión de corto plazo) y sobre las señales ya aceptadas?
5. Periodo **verdaderamente fuera de muestra**: ≥ 6 meses de forward test en vivo (papel) para fuentes de pago o basadas en LLM.
6. Si falla → se apaga la ingesta y se cancela el pago.

---

## 7. Fuentes numeradas (consultadas 2026-10-21)

1. SEC — EDGAR Application Programming Interfaces. https://www.sec.gov/search-filings/edgar-application-programming-interfaces [EVIDENCIA]
2. SEC — Accessing EDGAR Data (fair access 10 req/s, User-Agent, horarios, índices). https://www.sec.gov/os/accessing-edgar-data [EVIDENCIA]
3. OpenDART — página principal / intro y lista de APIs. https://opendart.fss.or.kr/intro/main.do ; https://opendart.fss.or.kr/intro/infoApiList.do [EVIDENCIA; límite diario no mostrado]
4. dart-fss (PyPI) — nota sobre >100 req/min. https://pypi.org/project/dart-fss/0.3.10/ ; opendart client https://pypi.org/project/opendart [NO VERIFICADO oficial]
5. HKEX — Terms of Use. https://www.hkex.com.hk/Global/Exchange/Terms-of-Use?sc_lang=en [EVIDENCIA vía resumen de búsqueda; no leí el texto completo]
6. Issuer Information Feed Service Agreement (copia antigua). https://lawinsider.com/contracts/d3zfffTlDBN [NO VERIFICADO vigencia]
7. Alpaca — Historical News Data. https://docs.alpaca.markets/docs/historical-news-data [EVIDENCIA]
8. Alpaca — Introducing News API (lanzamiento, 200 req/min plan free). https://alpaca.markets/blog/introducing-news-api-for-real-time-fiancial-news/ ; foro: https://forum.alpaca.markets/t/real-time-news-source-not-pulling-press-releases/9281 [EVIDENCIA histórica]
9. Alpaca — Market Data pricing (Free 0 / Algo Trader Plus 99). https://alpaca.markets/data [EVIDENCIA; no menciona news]
10. Massive (ex-Polygon) precios, vía terceros. https://apicostcalc.com/blog/polygon-massive-rebrand-api-pricing.html [NO VERIFICADO]
11. Guías de APIs de transcripciones 2026 (terceros). https://site.financialmodelingprep.com/insights/platform/best-earnings-transcripts-and-earnings-calendar-apis-in ; https://qveris.ai/guides/free-earnings-transcripts-api [MARKETING / NO VERIFICADO]
12. NewsAPI.org — Pricing. https://newsapi.org/pricing [EVIDENCIA vía resumen]
13. Seeking Alpha — Terms of Use. https://about.seekingalpha.com/terms [texto anti-scraping visto en copia de terceros: NO VERIFICADO]
14. X Developer Platform — Pricing (pago por uso). https://docs.x.com/x-api/getting-started/pricing [EVIDENCIA]
15. Reddit API 2026 (terceros): https://www.socialcrawl.dev/blog/reddit-api-key-limits-alternatives-2026 ; https://apiserpent.com/blog/best-reddit-api-providers-2026 ; oficial (no accesible hoy): https://redditinc.com/policies/data-api-terms , https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki [NO VERIFICADO]
16. OneUp — StockTwits retiró acceso API (2024). https://help.oneupapp.io/en-us/article/does-oneup-support-stocktwits-1fxjlx0/ ; portal: https://api.stocktwits.com/developers (403) [NO VERIFICADO]
17. TikTok for Developers — Research API (elegibilidad). https://developers.tiktok.com/products/research-api/ [EVIDENCIA]
18. Google Search Central — Introducing the Google Trends API (alpha), 2025-07-24. https://developers.google.com/search/blog/2025/07/trends-api [EVIDENCIA]
19. OpenFIGI — API documentation. https://www.openfigi.com/api/documentation [EVIDENCIA]
20. HKEXnews portal. https://www.hkexnews.hk/ [EVIDENCIA: sin API/RSS visibles]
21. Open Terms Archive — X reemplaza el plan de 200 USD por pago por uso. https://opentermsarchive.org/en/memos/x-replaces-its-dollar200-entry-level-api-plan-with-a-pay-per-use-model/ [terceros confiable]
22. Cobertura X API 2026: https://www.medianama.com/2026/02/223-x-developer-api-pricing-pay-per-use-model/ ; https://roboin.io/article/en/2026/02/08/x-transitions-api-to-pay-per-use-model-ending-free-plan/ ; https://www.postproxy.dev/blog/x-api-pricing-2026/ [NO VERIFICADO; algunas citan tope 2 M, la oficial dice 3 M]
23. CNBC — X pierde demanda contra Bright Data (2024-05-10). https://www.cnbc.com/2024/05/10/elon-musks-x-loses-lawsuit-against-bright-data-over-data-scraping.html ; Morrison Foerster: https://www.mofo.com/resources/insights/240604-california-federal-court-holds-x-s-claims [EVIDENCIA; estado de apelación NO VERIFICADO]
24. Glasserman & Lin (2023), "Assessing Look-Ahead Bias in Stock Return Predictions Generated by GPT Sentiment Analysis". https://arxiv.org/abs/2309.17322 [EVIDENCIA]
25. "Detecting Lookahead Bias in LLM Forecasts" (2025). https://arxiv.org/pdf/2512.23847 ; "DatedGPT" (2026) https://arxiv.org/pdf/2603.11838 [EVIDENCIA, preprints]
26. "Chronologically Consistent Large Language Models" (2025). https://alphaxiv.org/abs/2502.21206 [preprint]
27. Martineau (2022), "Rest in Peace Post-Earnings Announcement Drift", *Critical Finance Review* 11(3-4):613-646. https://nowpublishers.com/article/Details/CFR-0122 ; PDF https://cfr.ivo-welch.info/published/papers/martineau2021rest.pdf [EVIDENCIA]
   27b. Kettell, McInnis & Zhao — "PEAD declined over time". https://business.columbia.edu/sites/default/files-efs/imce-uploads/CEASA/Events%20Page/PEAD_Declined_over_time.pdf
28. UCLA Anderson Review — "Is Post-Earnings Announcement Drift a Thing Again?". https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again/ [EVIDENCIA secundaria]
29. DuckDB — VSS extension (redirige a docs 2.0). https://duckdb.org/docs/2.0/core_extensions/vss.html [NO VERIFICADO contenido]
30. Anthropic — precios de modelos (documentación de la API, caché 2026-10-06). https://docs.anthropic.com/en/docs/about-claude/pricing [EVIDENCIA]
31. Lopez-Lira & Tang (2023), "Can ChatGPT Forecast Stock Price Movements?". https://arxiv.org/abs/2304.07619 [conocido; no reabierto hoy]

**Papers citados de memoria (no reabiertos hoy; verificar cifras en el PDF antes de usarlas):**
- Bollen, Mao & Zeng (2011), *Journal of Computational Science* 2(1). doi:10.1016/j.jocs.2010.12.007
- Cookson & Niessner (2020), *Journal of Finance* 75(1). doi:10.1111/jofi.12852
- Renault (2017), *Journal of Banking & Finance* 84.
- Bradley, Hanousek, Jame & Xiao (2024), *Review of Financial Studies* 37(5).
- Barber, Huang, Odean & Schwarz (2022), *Journal of Finance* 77(6).
- Tetlock (2007), *Journal of Finance* 62(3); Tetlock, Saar-Tsechansky & Macskassy (2008), *JF* 63(3).
- Ke, Kelly & Xiu (2019), NBER WP 26186, "Predicting Returns with Text Data".
- Loughran & McDonald (2011), *Journal of Finance* 66(1).
- Cohen, Malloy & Nguyen (2020), *Journal of Finance* 75(3), "Lazy Prices".
- Cohen, Malloy & Pomorski (2012), *Journal of Finance* 67(3), "Decoding Inside Information".
- Price, Doran, Peterson & Bliss (2012), *Journal of Banking & Finance* 36(4); Mayew & Venkatachalam (2012), *JF* 67(1).
- Huang, Wang & Yang (2023), "FinBERT: A Large Language Model for Extracting Information from Financial Text", *Contemporary Accounting Research*.
- Da, Engelberg & Gao (2011), "In Search of Attention", *Journal of Finance* 66(5).

---

## 8. Incertidumbres abiertas (a confirmar antes de implementar)

1. Límite diario real de OpenDART (¿20,000/día?) — confirmar en el FAQ al registrar la key.
2. ¿El plan gratuito de Alpaca sigue incluyendo News API (Benzinga) en 2026?
3. Reddit: proceso de aprobación vigente, límite exacto (100 vs 60 QPM) y si aplica a un particular en México.
4. StockTwits: si acepta nuevas apps.
5. X: el tope oficial es 3 M posts/mes (terceros dicen 2 M); profundidad de búsqueda histórica en pago por uso.
6. HKEX Issuer Information Feed: precio y si existe licencia para particulares.
7. Estado de persistencia HNSW en DuckDB 2.0.
8. Precios actuales de transcripciones (FMP, Finnhub, Alpha Vantage, API Ninjas).
9. Réplicas post-publicación de "Lazy Prices" e insiders oportunistas (2021-2026).
