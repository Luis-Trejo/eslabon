# 03 — Fuentes de datos de mercado (EE.UU., Corea, Hong Kong/China)

- **Proyecto:** radar-mercados (uso personal, NO profesional; residente en México)
- **Fecha de consulta de todas las fuentes:** 2026-10-21
- **Alcance:** datos históricos e intradía para acciones/ETFs de EE.UU. (prioridad), luego KRX (Corea) y HKEX/China. Macro y datos alternativos baratos.
- **Método:** páginas oficiales de precios, docs y términos, más fuentes secundarias solo cuando no había oficial. No se crearon cuentas ni se usaron credenciales.

### Convención de etiquetas

| Etiqueta | Significado |
|---|---|
| **[EVIDENCIA]** | Leído directamente en página oficial (precios, docs, términos) en la fecha de consulta. |
| **[MARKETING]** | Afirmación del proveedor sin forma de verificarla (calidad, latencia, "survivorship-free", etc.). |
| **[NO VERIFICADO]** | Viene de fuente secundaria (foros, blogs, wrappers) o no se pudo leer la página oficial (403/404/precio tras login). |

> Ojo: los precios cambian seguido. Antes de pagar, revisa la página de precios del día. Varias páginas (FMP, Norgate, Sharadar, IBKR campus) bloquearon la lectura automática o esconden el precio tras login; eso está marcado.

---

## 1. Tabla comparativa — EE.UU.

Precios en USD/mes, plan individual/no profesional, facturación mensual salvo que se indique.

| Fuente | Costo mensual (plan personal) | Diario | Minuto | Tick (trades/quotes) | Profundidad histórica | Ajustes (crudo + factores) | Deslistadas | Fundamentales / acciones corporativas | Bulk / API | Rate limit | Licencia uso personal / trading automatizado |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Massive (ex-Polygon.io)** | Basic $0; Starter $29; Developer $79; Advanced $199 [EVIDENCIA 1] | Sí | Sí (Starter+ también segundos) | Trades desde Developer; quotes solo Advanced [EVIDENCIA 1] | 2 / 5 / 10 / 20+ años según plan [EVIDENCIA 1] | REST con `adjusted=true/false`; endpoint de splits/dividendos [NO VERIFICADO 51,5] | Sí, vía `active=false`; pero fechas de deslistado poco confiables y reutilización de tickers [NO VERIFICADO 5] | Corporate actions y referencia en todos; Financials en Advanced o add-on $29 [EVIDENCIA 1] | REST, WebSocket (Starter+), **Flat Files S3** (Starter+) [EVIDENCIA 1] | Basic 5 llamadas/min; pagados "ilimitado" [EVIDENCIA 1] | Planes marcados "Individual use"; Advanced "Non-pros only" [EVIDENCIA 1,4]; detalle de trading automatizado no leído [NO VERIFICADO] |
| **Databento** | Pago por uso (+$125 créditos gratis, expiran a 6 meses); Standard $199; Plus $1,750 en license fees (anual); Unlimited $4,500 [EVIDENCIA 6] | Sí (EQUS.SUMMARY ohlcv-1d, crudo) | Sí (ohlcv-1m) | Sí: MBO/L3, MBP-10, MBP-1, trades (XNAS.ITCH, XNYS.PILLAR, etc.) [EVIDENCIA 8,9] | Standard: L0 16+ años, L1 12 meses, L2/L3 1 mes (más historia por uso) [EVIDENCIA 6]; XNAS.ITCH desde 2018-05-01 [NO VERIFICADO] | **Crudo**; datasets separados de *adjustment factors* y *corporate actions* [EVIDENCIA 9,10] | Datos por venue a nivel mensaje incluyen lo que cotizó en su momento (implícito) [NO VERIFICADO] | Corporate actions, security master, adjustment factors (datasets aparte) [EVIDENCIA 9] | API HTTP/TCP, flat files, DBN/CSV/JSON; clientes Python/C++/Rust [EVIDENCIA 8] | No documentado en lo leído | "Personal use, up to 2 devices" aparece en la página sin aclarar el plan [EVIDENCIA 6, ambiguo] |
| **Alpaca Market Data** | Free $0; Algo Trader Plus $99 [EVIDENCIA 11,12] | Sí | Sí | Trades y quotes | Desde 2016 [EVIDENCIA 11] ("7+ años" [MARKETING 12]) | Crudo por defecto; parámetro `adjustment=raw/split/dividend/all` [NO VERIFICADO 13]; errores reportados en ajustes [NO VERIFICADO 13] | No documentado | Corporate actions incluidos en ambos planes [EVIDENCIA 12] | REST + WebSocket | Free 200 llamadas/min; Plus 10,000/min o "ilimitado" (la página se contradice) [EVIDENCIA 11,12] | Free: tiempo real solo IEX; no deja consultar los últimos 15 min [EVIDENCIA 11] |
| **Interactive Brokers (TWS API)** | Bundle US Securities Snapshot & Futures Value $10, exento con ≥$30 en comisiones/mes [NO VERIFICADO 16] | Sí | Sí | Barras ≤30 s solo últimos 6 meses; Time & Sales ≤3 años [NO VERIFICADO 15] | Variable por tamaño de barra | Opciones TRADES/ADJUSTED_LAST [NO VERIFICADO] | **No**: "data for securities which are no longer trading" no disponible [NO VERIFICADO 15] | Limitados | Solo API de petición (sin bulk) | Pacing: >60 peticiones / 10 min, idénticas en 15 s, 6+ del mismo contrato en 2 s → violación; BID_ASK cuenta doble [NO VERIFICADO 14] | Requiere cuenta de corretaje; datos para uso propio |
| **Tiingo** | Starter $0; Power $30 individual ($300/año); $50 uso comercial interno [EVIDENCIA 17] | Sí, 30+ años | IEX intradía, ventana corta (~2,000 barras) [NO VERIFICADO] | No (solo IEX) | Precios 30+ años; fundamentales 5 / 15+ años [EVIDENCIA 17] | **Sí: crudo + ajustado (metodología CRSP) + `divCash` + `splitFactor`** [EVIDENCIA 18] | No documentado explícitamente; `endDate` en metadata [EVIDENCIA 18] | Fundamentales como add-on [EVIDENCIA 17] | REST; `supported_tickers.zip` diario [EVIDENCIA 18] | Free 50/h, 1,000/día, 500 símbolos/mes; Power 10k/h, 100k/día [EVIDENCIA 17] | "Internal use only"; no redistribución [EVIDENCIA 17] |
| **EODHD** | Free $0; Historian (EOD) $19.99; Active trader (EOD+intradía) $29.99; Fundamentals $59.99; All-in-one $99.99 [EVIDENCIA 19] | Sí, 30+ años | Sí: 1m EE.UU. desde 2004; otros intervalos desde oct-2020 [EVIDENCIA 19, FAQ] | No | 30+ años EOD | Close + adjusted_close; splits/dividendos por endpoint | **Sí**: `delisted=1`; ~60,191 deslistadas en US; post-2018 con EOD+fundamentales, post-2021 con intradía, pre-2018 solo EOD [EVIDENCIA 20] | Fundamentales desde 1985 (EE.UU.) en planes con fundamentales [EVIDENCIA 19] | REST, bulk EOD por exchange | Pagados: 100k llamadas/día, 1,000/min; free 20/día [EVIDENCIA 19] | Planes "personal"; comerciales aparte [EVIDENCIA 19] |
| **Financial Modeling Prep** | Precios contradictorios: Starter ~$22, Premium ~$59, Ultimate $99–149 (anual) [NO VERIFICADO 21] | Sí | Sí (planes superiores) | No | Varía por plan | Ajustado y no ajustado | Endpoint de deslistadas [NO VERIFICADO] | Fuerte en fundamentales | REST, bulk en planes altos | Basic 250/día; Starter 300/min; Premium 750/min; Ultimate 3,000/min [NO VERIFICADO 21] | Página de precios devolvió 403 |
| **Alpha Vantage** | Free 25 peticiones/día; premium $49.99 (75/min) a $249.99 (1,200/min) [EVIDENCIA 22] | Sí | Sí | No | No especificado | Endpoints ajustados | No documentado | Algunos fundamentales | REST | Ver costo | Tiempo real / delayed EE.UU. requiere "entitlement" aparte [EVIDENCIA 22] |
| **Sharadar (Nasdaq Data Link / QuantRocket)** | Precio tras login [EVIDENCIA 23,24] | Sí (SEP desde 1998; ETFs aparte) | No | No | Fundamentales desde 1990; SEP desde 1998; S&P500 constituents desde 1957 [EVIDENCIA 23] | Crudo + ajustes (SEP) [NO VERIFICADO] | **Sí: "includes active and delisted tickers"** [MARKETING/EVIDENCIA 23] | Fundamentales, insiders, institucionales, 8-K [EVIDENCIA 23] | API/bulk de Nasdaq Data Link | — | Licencia No-Profesional con certificación (QuantRocket) [EVIDENCIA 23]; algunos feeds de NDL solo institucionales [EVIDENCIA 24] |
| **Norgate Data** | Precio no visible (calculadora) [EVIDENCIA 25]; 12 meses = 10% desc. vs 6 meses | Sí | No | No | Silver 10 años; Gold 20; **Platinum desde 1990; Diamond desde 1950** [EVIDENCIA 25] | Crudo y ajustado [NO VERIFICADO] | **Platinum/Diamond sí** (Silver/Gold no) [EVIDENCIA 25] | Fundamentales actuales; **constituyentes históricos de índices** (Platinum+) [EVIDENCIA 25] | Updater local en **Windows** [EVIDENCIA 26]; paquete Python `norgatedata` | — | Prueba gratis 3 semanas [EVIDENCIA 26] |
| **yfinance (Yahoo)** | $0 | Sí | 1m solo ~30 días recientes [NO VERIFICADO] | No | Larga en diario | Close + Adj Close (ajustes retroactivos, no point-in-time) | **No** (tickers deslistados desaparecen) | Algo de fundamentales | Scraping no oficial | Rate limit agresivo desde feb-2025 (`YFRateLimitError`) [NO VERIFICADO 29] | "Intended for personal use only"; no afiliado a Yahoo [EVIDENCIA 27] |
| **Stooq** | $0 | Sí | Bulk intradía no confirmado | No | Larga | Ajustado | No | No | ZIP CSV en stooq.com/db/h | Cuota diaria; API key vía CAPTCHA desde 2026 [NO VERIFICADO 30] | Sin términos claros |
| **FirstRate Data** | Compra única del bundle (precio no visible) + **$59.95/mes actualizaciones** ($79 con fundamentales) [EVIDENCIA 31] | Sí | 1m/5m/30m/1h | Tick aparte (~10 años) [EVIDENCIA 31] | Desde enero-2000 [EVIDENCIA 31] | **Ajustado y no ajustado** [EVIDENCIA 31] | **Sí: 7,000+ deslistadas** [EVIDENCIA 31] | Fundamentales opcional | CSV zip; API solo en bundles | — | Ver página de licencia (no leída) |
| **Kibot** | Desde $19 por pedido; SPY+QQQ 1m historia completa $125 (único) [EVIDENCIA 32] | Desde 1962 | Desde 1998 | Tick con NBBO desde 2009 (compra aparte) [EVIDENCIA 32] | Larga | **Crudo, split-adjusted y full-adjusted** [EVIDENCIA 32] | No documentado | No | HTTP API | 5 conexiones, 40 en vuelo [EVIDENCIA 32] | — |
| **Twelve Data** | Basic $0 (8/min, 800/día); Grow $79; Pro $229 (página con cifras contradictorias: tabla dice $29/$99) [EVIDENCIA 33] | Sí | Sí | No | No especificado | Sí | No documentado | Algo | REST + WS | Ver costo | Planes individuales: "personal, internal, non-commercial" [EVIDENCIA 33] |
| **Tradier** | Lite $0; Pro $10; Pro Plus $35 (son planes de corretaje) [EVIDENCIA 34] | Sí | 1m: 20 días (sesión regular) / 10 días (todas); 5m/15m: 40/18 días; tick 5 días [EVIDENCIA 34] | Streaming | Muy corta en intradía | — | No | No | REST + streaming | — | Tiempo real solo para cuentahabientes [EVIDENCIA 34] |

---

## 2. Detalle por fuente — EE.UU.

### 2.1 Massive (antes Polygon.io)
- **Cambio de marca:** [EVIDENCIA 2] el post "Polygon.io is Now Massive" se publicó el **30-oct-2025**. Las llaves y endpoints siguieron funcionando (api.polygon.io y api.massive.com en paralelo) [NO VERIFICADO 51].
- **Precios 2026** [EVIDENCIA 1]: Basic $0 (2 años, EOD + agregados por minuto, 5 llamadas/min); Starter $29 (5 años, minuto y segundo, 15 min de retraso, Flat Files, WebSocket); Developer $79 (10 años, + trades); Advanced $199 (20+ años, + quotes, tiempo real, Financials & Ratios). Todos marcados "Individual use"; descuento de 20% anual. Add-ons: Financials & Ratios $29, NYSE Order Imbalances $49. Se cobra por clase de activo (acciones y opciones van por separado).
- **Novedades 2026** [EVIDENCIA 2]: futuros (may-2026), x402 para agentes de IA (sep-2026) y un post sobre el **paso a negociación 23/5 el 6-dic-2026** (ver riesgos).
- **Calidad** [NO VERIFICADO 5]: un análisis de dic-2025 documenta (a) **reutilización de tickers** (el backtest de META mezcló un ETF con Facebook: "A ticker in Polygon is not a company"), (b) tickers inactivos sin `delisted_utc` confiable, (c) CIK con formatos inconsistentes. Conclusión: sirve, pero hay que construir tu propio maestro de valores (ticker + CIK/FIGI + rangos de fechas).
- **Veredicto:** la mejor relación costo/cobertura en minuto para EE.UU. con bulk S3 (Starter $29).

### 2.2 Databento
- **Planes** [EVIDENCIA 6]: pago por uso sin suscripción (la tabla de la página lo pinta solo para CME histórico, pero el catálogo de US Equities dice "historical data available at usage-based rates" [EVIDENCIA 8]); **$125 de créditos gratis** para histórico, expiran a los 6 meses, uno por equipo. Standard $199/mes: live sin license fees, L0 (OHLCV, definiciones, estadísticas) 16+ años, L1 12 meses, L2/L3 1 mes. Plus $1,750 y Unlimited $4,500 (contrato anual).
- **Cambios 2025** [EVIDENCIA 7]: en ene-2025 lanzó "Databento US Equities" (EQUS.SUMMARY: OHLCV EOD consolidado de todos los exchanges y ATS; EQUS.MINI: BBO mezclado que reemplazó IEX TOPS en vivo el 1-feb-2025; "US Equities Max" planeado para Q2-2025).
- **Datasets** [EVIDENCIA 9]: XNAS.ITCH (TotalView, L3), XNYS.PILLAR, ARCX.PILLAR, BATS/EDGX PITCH, IEXG.TOPS, XNAS.BASIC, EQUS.MINI, EQUS.SUMMARY, más referencia: *adjustment factors*, *corporate actions*, *security master*.
- **Ajustes** [EVIDENCIA 10]: EQUS.SUMMARY viene **sin ajustar**; los ajustes se aplican con los datasets de factores. Es el modelo correcto para point-in-time (crudo + factores), pero el precio de esos datasets de referencia no se pudo leer [NO VERIFICADO].
- **Costo exacto por GB:** no visible sin cuenta; se calcula con `metadata.get_cost` [NO VERIFICADO].
- **Veredicto:** ideal para investigación de microestructura puntual (ITCH/MBO) pagando por uso con los $125 gratis. Caro como fuente diaria de un universo completo si se requiere live ($199).

### 2.3 Alpaca Market Data
- [EVIDENCIA 11,12]: Free $0 (200 llamadas/min, tiempo real solo IEX, 30 símbolos en WebSocket, no deja consultar los últimos 15 minutos); Algo Trader Plus $99 (todos los exchanges/SIP, OPRA). Historia desde 2016.
- **SIP histórico gratis:** un empleado en el foro dice que el plan gratis accede al SIP completo con más de 15 min de antigüedad usando `feed=sip` [NO VERIFICADO]. Si se confirma, es la mejor fuente gratis de barras de minuto consolidadas desde 2016.
- **Calidad** [NO VERIFICADO 13]: varios hilos reportan ajustes por split/dividendo incorrectos (spin-off registrado como split, dividendos en 2026). Usa `adjustment=raw` y ajusta tú mismo.
- **México:** no se verificó si un residente mexicano puede abrir una cuenta solo de datos [NO VERIFICADO].

### 2.4 Interactive Brokers
- Pacing [NO VERIFICADO 14, página oficial bloqueó la lectura]: máximo 60 peticiones históricas en 10 min; nada de peticiones idénticas en 15 s; 6+ peticiones del mismo contrato en 2 s → violación; BID_ASK cuenta doble.
- Limitaciones [NO VERIFICADO 15]: **no hay datos de valores que ya no cotizan** (sesgo de supervivencia garantizado); barras ≤30 s de más de 6 meses no disponibles; si un valor cambia de exchange se pierde la historia previa (ej. SOXX antes de 2010).
- Costo [NO VERIFICADO 16]: bundle básico $10/mes, exento con ≥$30 de comisiones; snapshots $0.01.
- **Veredicto:** úsalo para ejecución y datos en vivo si es tu bróker, no como fuente de backtest.

### 2.5 Tiingo
- [EVIDENCIA 17,18]: Free (50/h, 1,000/día, 500 símbolos únicos/mes) y Power $30 individual. EOD de 30+ años con **crudo + ajustado (CRSP) + `divCash` + `splitFactor`**: es de las pocas fuentes baratas que entregan ambas series y los eventos para reconstruir ajustes. Licencia "internal use only".
- Intradía IEX: ventana corta, solo IEX [NO VERIFICADO].
- Deslistadas: no se documenta de forma explícita [NO VERIFICADO].

### 2.6 EODHD
- [EVIDENCIA 19]: Historian $19.99 (EOD 30+ años), Active trader $29.99 (+ intradía), All-in-one $99.99. 100k llamadas/día, 1,000/min.
- **Deslistadas** [EVIDENCIA 20]: lista por exchange con `delisted=1`; ~60k en EE.UU. a sep-2026. Cobertura depende de la fecha de deslistado (pre-2018 solo EOD).
- **Calidad** [NO VERIFICADO]: un blog reporta reutilización de tickers (ej. ABS.US). Mismo problema que Massive.
- **Veredicto:** la opción más barata con deslistadas documentadas en diario (≈$17–20/mes).

### 2.7 Financial Modeling Prep
- La página de precios devolvió 403. Agregadores dan Starter ~$22, Premium ~$59, Ultimate $99–149 (anual) con 300/750/3,000 llamadas/min [NO VERIFICADO 21]. Fuerte en fundamentales; para precios no aporta sobre EODHD/Massive.

### 2.8 Alpha Vantage
- [EVIDENCIA 22]: free 25 peticiones/día (inútil para universos); premium $49.99–$249.99. El tiempo real/delayed de EE.UU. requiere un trámite de entitlement aparte. No recomendado.

### 2.9 Sharadar (Nasdaq Data Link)
- [EVIDENCIA 23]: SEP (precios EOD desde 1998, sin ETFs), SF1 (fundamentales desde 1990), S&P 500 constituents desde 1957, insiders, institucionales, 8-K. "No survivorship bias: includes active and delisted tickers" [MARKETING]. Licencia no profesional con certificación (solo uso personal, un usuario, no vivir de finanzas). Precio solo tras login [NO VERIFICADO]; históricamente rondaba decenas de USD/mes para individuos.
- **Veredicto:** buena opción de etapa 2 para fundamentales point-in-time + deslistadas.

### 2.10 Norgate Data
- [EVIDENCIA 25,26]: Platinum (desde 1990) y Diamond (desde 1950) incluyen **deslistadas y constituyentes históricos de índices** (clave para universos tipo "S&P 500 en la fecha X"). Silver/Gold no. Requiere Windows (Kike usa Windows 11, así que no es bloqueo; sí lo es para correr en la nube Linux). Prueba de 3 semanas. Precios en calculadora, no extraíbles [NO VERIFICADO].
- **Veredicto:** el estándar de facto del retail serio para backtests diarios sin sesgo. Evaluar en etapa 2.

### 2.11 yfinance / Yahoo Finance
- [EVIDENCIA 27]: no oficial, "intended for personal use only", sin afiliación con Yahoo. Los términos de las APIs de Yahoo prohíben monetizar o compartir y Yahoo puede cortar acceso cuando quiera [EVIDENCIA 28].
- **Fragilidad** [NO VERIFICADO 29]: desde el 21-feb-2025 hay `YFRateLimitError` / HTTP 429 frecuentes; se rompe cada vez que Yahoo cambia algo.
- **Calidad:** Adj Close se recalcula hacia atrás; sin deslistadas → sesgo de supervivencia. Solo para exploración rápida, **nunca** como fuente de producción.

### 2.12 Stooq
- Bulk CSV gratis (stooq.com/db/h). Desde 2026 se reporta API key vía CAPTCHA y cuotas diarias no documentadas [NO VERIFICADO 30]. Útil como respaldo gratuito de diario, sin deslistadas.

### 2.13 FirstRate Data
- [EVIDENCIA 31]: intradía desde enero-2000, 16k+ tickers con **7,000+ deslistadas**, ajustado **y** no ajustado, horario del Este, incluye extendido; actualizaciones $59.95/mes tras un mes gratis. Precio del bundle completo no visible. Buena compra única para backtests de minuto largos sin sesgo de supervivencia.

### 2.14 Kibot
- [EVIDENCIA 32]: pedidos desde $19; 1m desde 1998; tick con NBBO desde 2009; crudo / split / full-adjusted. Deslistadas no documentadas. Útil para comprar historia de pocos símbolos (SPY/QQQ $125).

### 2.15 Twelve Data
- [EVIDENCIA 33]: la página tiene precios contradictorios ($79 vs $29 para Grow). Free con 800 créditos/día. Más orientado a multimercado; no aporta ventaja clara para backtest de EE.UU.

### 2.16 Tradier
- [EVIDENCIA 34]: historia intradía muy corta (1m: 20 días). Solo tiene sentido como bróker, no como fuente histórica.

---

## 3. Corea (KRX)

| Fuente | Costo | Qué da | Notas / riesgos |
|---|---|---|---|
| **KRX Data Marketplace (data.krx.co.kr)** | Gratis con cuenta | Diario por acción, índices, inversionistas, listados y deslistados | Los términos distinguen miembro vs no miembro y los no miembros solo usan parte de los servicios [NO VERIFICADO, visto solo en buscador]; en 2025 el portal empezó a exigir login, lo que rompió scrapers [NO VERIFICADO 40]. |
| **KRX Open API (openapi.krx.co.kr)** | Gratis con llave | Datos diarios por mercado desde ~2010, actualizados ~08:00 KST | Requiere aceptar términos y pedir llave [EVIDENCIA 37]; límite 10,000 llamadas reportado por terceros [NO VERIFICADO]. |
| **pykrx** | Gratis (MIT) | Scraping de KRX + Naver; OHLCV ajustado por defecto, `adjusted=False` para crudo | El README ya exige `KRX_ID` y `KRX_PW` para APIs que dependen de login [EVIDENCIA 35]; los derechos de los datos son de cada proveedor. |
| **FinanceDataReader** | Gratis (MIT) | KRX (desde 1995), Naver (desde 2000), Yahoo, FRED; **`StockListing('KRX-DELISTING')` y precios de deslistadas** [EVIDENCIA 36] | Depende del scraping; sin SLA. |
| **OpenDART (opendart.fss.or.kr)** | Gratis con llave | Estados financieros (`fnlttSinglAcntAll`, desde 2015), divulgaciones con `rcept_dt` | Límite reportado 20,000 peticiones/día [NO VERIFICADO 38]. Para point-in-time usa la **fecha de recepción** del reporte, no el cierre del periodo. |
| **KIS Open API (Korea Investment & Securities)** | Gratis con cuenta de corretaje | Cotizaciones domésticas/extranjeras, órdenes | Requiere cuenta KIS [NO VERIFICADO 39]; límite 20/s real, 2/s simulado [NO VERIFICADO]. **Muy probablemente inaccesible para un residente mexicano** (verificación de identidad coreana) [NO VERIFICADO]. |

**Veredicto Corea:** FinanceDataReader + pykrx (con cuenta KRX gratis) para diario incluyendo deslistadas; OpenDART para fundamentales. Intradía histórico coreano barato y legal casi no existe para un no residente; asume solo diario.

---

## 4. Hong Kong / China

| Fuente | Costo | Qué da | Notas / riesgos |
|---|---|---|---|
| **HKEX Data Marketplace** | Por licencia, precio no público | Full book histórico (tick) en CSV | El sitio viejo de datos históricos se retira después del 31-may-2026; todo migra al Data Marketplace [EVIDENCIA 41]. Orientado a instituciones. |
| **AKShare** | Gratis (MIT) | A-shares, EE.UU., futuros, macro; datos de Eastmoney, Sina, etc. | "Para investigación académica", interfaces que pueden desaparecer sin aviso [EVIDENCIA 42]. Scraping → fragilidad y licencia dudosa. |
| **Tushare Pro** | Sistema de puntos; diario gratis con puntos base; minuto ~1,000 CNY de "donación" [NO VERIFICADO 43] | A-shares, fundamentales | Reglas de permisos cambian; registro desde China suele ser más fácil. |
| **Futu / moomoo OpenAPI** | Gratis con cuenta abierta; paquetes de cotización aparte | HK LV1 gratis para clientes fuera de China continental (LV2 de pago); EE.UU. requiere paquete Nasdaq Basic; cuota de K-line histórica 100 → 300 con activos >10k HKD [EVIDENCIA 44] | Cuota de históricos baja; pensado para operar, no para bulk. |
| **Tiger OpenAPI** | Datos de API se cobran aparte del app | HK L2, US L1/L2; K-line según suscripción [EVIDENCIA 45] | Precios no publicados en lo leído. |

**Veredicto HK/China:** diario vía EODHD (cubre HK) o AKShare para prototipo; Futu si se abre cuenta. Para intradía histórico serio no hay opción barata.

---

## 5. Macro y datos alternativos (gratis)

| Fuente | Qué aporta | Límites / términos |
|---|---|---|
| **FRED / ALFRED** | Series macro; **ALFRED da vintages** (point-in-time con `realtime_start/end`) | 120 peticiones/min por llave [NO VERIFICADO 46]; algunas series tienen copyright del proveedor original. |
| **SEC EDGAR (data.sec.gov)** | Filings, XBRL companyfacts, bulk ZIP nocturno | **10 peticiones/s y User-Agent declarado** con nombre y correo [EVIDENCIA 47]. Gratis. Mejor fuente de fundamentales point-in-time (fecha de filing). |
| **FINRA Reg SHO** | Volumen diario de short sale OTC (gratis, archivos por TRF/ADF) | No es el short volume total del mercado [EVIDENCIA 48]. Short interest quincenal publicado aparte. |
| **Noticias/sentimiento** | Massive (8-K etiquetados con IA, 2026) [EVIDENCIA 2], Tiingo/Alpaca news | Valor dudoso en horizonte de días-semanas a este presupuesto; posponer. |

---

## 6. Pila recomendada por etapa

### Etapa 0 — $0/mes (prototipo)
- **Precios EE.UU. diarios:** Tiingo Free (crudo + ajustado + dividendos/splits) como fuente principal; Stooq como respaldo.
- **Minuto EE.UU.:** Alpaca Free con `feed=sip` y `adjustment=raw` (confirmar que de verdad entrega SIP histórico); Massive Basic (2 años, 5/min) para validar.
- **Exploración rápida:** yfinance, solo en notebooks; nunca en el pipeline.
- **Macro/fundamentales:** FRED/ALFRED, SEC EDGAR, FINRA Reg SHO.
- **Corea:** FinanceDataReader (incluye deslistadas) + pykrx + OpenDART.
- **Calendarios:** `exchange_calendars` (XNYS, XKRX, XHKG, XSHG; Apache-2.0 [EVIDENCIA 49]) o `pandas_market_calendars`.
- **Limitación consciente:** en etapa 0 el universo de EE.UU. tiene **sesgo de supervivencia**. Etiqueta cualquier resultado de backtest como "optimista".

### Etapa 1 — ≤ $30–50/mes
- **Opción recomendada (~$49/mes):** **Massive Starter $29** (5 años de minuto/segundo, Flat Files S3, corporate actions, tickers inactivos) + **EODHD Historian $19.99** (30+ años EOD con ~60k deslistadas de EE.UU., HK y KRX incluidos) para universo diario sin sesgo y validación cruzada.
- **Alternativa minimalista ($29–30):** solo Massive Starter, o solo EODHD Active trader $29.99 (EOD + intradía + deslistadas en un proveedor).
- Mantener Tiingo Free como tercera opinión de ajustes y FRED/EDGAR gratis.
- Construir desde el día 1 un **security master propio** (ticker ↔ CIK/FIGI ↔ rango de fechas) para mitigar la reutilización de tickers.

### Etapa 2 — si la estrategia lo justifica
- **Backtest diario serio:** Norgate Platinum (deslistadas + constituyentes históricos de índices; Windows) o Sharadar SEP+SF1 (fundamentales point-in-time).
- **Intradía largo:** Massive Developer $79 (10 años + trades) o Advanced $199 (20 años, quotes, tiempo real); o FirstRate Data (compra única desde 2000 con deslistadas + $59.95/mes).
- **Microestructura puntual:** Databento por uso con los $125 de créditos (XNAS.ITCH MBO/trades) antes de pensar en Standard $199.
- **Tiempo real para ejecución:** el feed del bróker (IBKR ~$10 exento con comisiones, o Alpaca Algo Trader Plus $99).

---

## 7. Riesgos de calidad (y cómo mitigarlos)

1. **Ajustes por splits/dividendos.** Los precios "ajustados" se recalculan hacia atrás cada que hay un evento, así que cambian con el tiempo (no son point-in-time). Guarda siempre **crudo + eventos (splits, dividendos) + factor** y ajusta tú, con versión. Alpaca y Massive han tenido splits mal registrados (spin-offs como splits) [NO VERIFICADO 5,13]. Valida contra una segunda fuente (Tiingo trae `splitFactor`/`divCash` [EVIDENCIA 18]).
2. **Deslistadas y sesgo de supervivencia.** IBKR, yfinance y Stooq no dan deslistadas. Fuentes con deslistadas: EODHD, Massive (`active=false`), Sharadar, Norgate Platinum+, FirstRate, FinanceDataReader (KRX). Además se necesitan **constituyentes históricos de índices** (Norgate, Sharadar para S&P 500) para no definir el universo con la membresía de hoy.
3. **Reutilización de tickers / cambios de símbolo.** Un ticker no es una empresa [NO VERIFICADO 5]. Llave primaria = identificador estable (CIK, FIGI, `permaticker`) + rango de fechas.
4. **Zonas horarias.** Guarda todo en UTC con la zona del exchange como metadato (America/New_York, Asia/Seoul, Asia/Hong_Kong). FirstRate usa hora del Este [EVIDENCIA 31]; otras APIs usan epoch UTC. Cuidado con DST de EE.UU. (Corea y HK no tienen horario de verano).
5. **Calendarios de mercado.** Usa `exchange_calendars` o `pandas_market_calendars` para feriados, medias jornadas y **pausa de comida en HKEX** (XHKG modela `break_start/break_end` [EVIDENCIA 49]). No rellenes barras de días sin sesión.
6. **Cambio estructural 2026: negociación 23/5 en EE.UU. desde el 6-dic-2026** [EVIDENCIA 3]. Nueva sesión nocturna 21:00–04:00 ET; el día de negociación pasa a convención tipo futuros (21:00–20:00), y operaciones entre 21:00 y medianoche **cuentan para la fecha siguiente**. El cierre oficial sigue a las 16:00 ET. Impacto: definición de barra diaria, volumen diario, calendarios (habrá que actualizar `exchange_calendars`/`pandas_market_calendars`), y filtros de sesión. Plan B si los SIP no llegan: 24X desde el 24-ene-2027.
7. **Sesiones extendidas y condiciones de trade.** Barras de minuto pueden incluir pre/post-market (FirstRate sí [EVIDENCIA 31]); trades Form T no actualizan el last sale. Decide explícitamente qué sesión usas.
8. **IEX vs SIP.** IEX es ~2–3% del volumen; barras construidas solo con IEX (Alpaca Free en vivo, Tiingo intradía) no representan el mercado consolidado.
9. **Point-in-time en fundamentales.** Usa fecha de publicación/filing (EDGAR, `rcept_dt` en OpenDART), nunca fin de periodo; usa ALFRED para macro revisado.
10. **Fragilidad de scrapers.** yfinance, pykrx, AKShare y Stooq pueden romperse sin aviso (login de KRX en 2025, rate limits de Yahoo en 2025). Cachea en Parquet local y no dependas de ellos en producción.

---

## 8. Incertidumbres abiertas

- Precio real de Norgate, Sharadar, FMP, bundle de FirstRate y datasets de referencia de Databento (detrás de calculadoras/login o 403).
- Si Alpaca Free realmente entrega SIP histórico (`feed=sip`) y si un residente mexicano puede abrir cuenta solo de datos.
- Términos individuales de Massive sobre trading automatizado y conservación de datos después de cancelar (no se pudo leer la página).
- Elegibilidad de KIS para no residentes; límites oficiales de KRX Open API y OpenDART.
- Cómo tratarán los proveedores las barras diarias tras el 23/5 (dic-2026).

---

## 9. Fuentes (consultadas 2026-10-21)

1. Massive — Pricing. https://massive.com/pricing
2. Massive — Blog ("Polygon.io is Now Massive", 30-oct-2025; posts 2026). https://massive.com/blog
3. Massive — "US Equities Move to 23/5 Trading on December 6, 2026" (26-ago-2026). https://massive.com/blog/us-equities-move-to-23-5-trading
4. Massive — Terms. https://massive.com/terms
5. Stonks Capital — "Massive Problems (Part 1)" (26-dic-2025, secundaria). https://stonkscapital.substack.com/p/massive-problems-part-1
6. Databento — Pricing. https://databento.com/pricing
7. Databento — "Introducing Databento US Equities" (13-ene-2025). https://databento.com/blog/introducing-databento-us-equities
8. Databento — Catálogo US Equities. https://databento.com/catalog/us-equities
9. Databento — Venues and datasets. https://databento.com/docs/venues-and-datasets
10. Databento — Ejemplo closing prices (EQUS.SUMMARY sin ajustar). https://databento.com/docs/examples/equities/closing-prices
11. Alpaca — About Market Data API. https://docs.alpaca.markets/docs/about-market-data-api
12. Alpaca — Market Data (planes). https://alpaca.markets/data
13. Alpaca Forum — hilos de ajustes incorrectos (secundaria). https://forum.alpaca.markets/t/adjusted-historic-bar-data-is-inaccurate/15101 ; https://forum.alpaca.markets/t/bad-data-incorrect-price-adjustment-for-cash-dividend/18614
14. IBKR — TWS API Pacing Limitations (lectura bloqueada; contenido vía buscador). https://www.interactivebrokers.com/docs/tws-api/doc/pacing-limitations/introduction
15. IBKR — Unavailable Historical Data. https://www.interactivebrokers.com/docs/tws-api/doc/market-data-historical/historical-data-limitations/unavailable-historical-data
16. IBKR — Knowledge Base market data no profesional; tabla de cuotas IE. https://ibkb.interactivebrokers.com/fr/node/2840 ; https://www.interactivebrokers.ie/en/index.php?f=37645
17. Tiingo — Pricing. https://www.tiingo.com/about/pricing
18. Tiingo — End-of-Day docs. https://www.tiingo.com/documentation/end-of-day
19. EODHD — Pricing. https://eodhd.com/pricing
20. EODHD — Delisted stock companies data. https://eodhd.com/financial-apis/delisted-stock-companies-data-2
21. FMP — How to choose the right plan (página de precios dio 403). https://site.financialmodelingprep.com/insights/platform/how-to-choose-the-right-financial-modeling-prep-plan-for-your-workflow
22. Alpha Vantage — Premium. https://www.alphavantage.co/premium/
23. QuantRocket — Sharadar pricing/licencias. https://www.quantrocket.com/pricing/data/sharadar
24. Nasdaq Data Link — Help: pricing. https://help.data.nasdaq.com/article/568-how-much-does-nasdaq-data-link-data-cost-how-do-i-find-pricing
25. Norgate Data — Prices. https://norgatedata.com/prices.php
26. Norgate Data — Inicio (Windows, prueba 3 semanas). https://norgatedata.com/
27. yfinance — README. https://github.com/ranaroussi/yfinance
28. Yahoo — API Terms of Use. https://legal.yahoo.com/us/en/yahoo/terms/product-atos/apiforydn/index.html
29. yfinance issue #2480 y QuantConnect forum (rate limit feb-2025, secundaria). https://github.com/ranaroussi/yfinance/issues/2480 ; https://www.quantconnect.com/forum/discussion/18702
30. Stooq — bulk y reportes de cuotas (secundaria). https://stooq.com/db/h/ ; https://providers.apievangelist.com/providers/stooq/ ; https://fundmanagersoftware.com/forum/viewtopic.php?p=28786
31. FirstRate Data — inicio y bundle completo de acciones. https://firstratedata.com/ ; https://firstratedata.com/b/22/stock-complete-historical-intraday
32. Kibot. https://www.kibot.com/
33. Twelve Data — Pricing. https://twelvedata.com/pricing
34. Tradier — Pricing y Time and Sales. https://tradier.com/individuals/pricing ; https://documentation.tradier.com/brokerage-api/markets/get-timesales ; https://docs.tradier.com/docs/market-data
35. pykrx — README. https://github.com/sharebook-kr/pykrx
36. FinanceDataReader — README. https://github.com/FinanceData/FinanceDataReader
37. KRX Open API — términos/servicio. https://openapi.krx.co.kr/contents/OPP/INFO/OPPINFO005.jsp
38. OpenDART y guía AlgoLab (límite 20k/día, secundaria). https://opendart.fss.or.kr/ ; https://algolab.co.kr/blog/dart-opendart-financial-statement-api-lag-2026
39. KIS Developers y AlgoLab (secundaria). https://apiportal.koreainvestment.com/ ; https://algolab.co.kr/platforms/kis
40. kospi-kosdaq-stock-server README (login KRX 2025, secundaria). https://cdn.jsdelivr.net/gh/dragon1086/kospi-kosdaq-stock-server@main/README.md
41. HKEX — Historical Data Services / Data Marketplace. https://www.hkex.com.hk/Services/Market-Data-Services/Historical-Data-Services
42. AKShare — README. https://github.com/akfamily/akshare
43. Tushare — tutorial Juejin (secundaria). https://juejin.cn/post/7646404763680407615 ; https://github.com/waditu/tushare
44. Futu OpenAPI — Authorities and Limitations. https://openapi.futunn.com/futu-api-doc/en/intro/authority.html
45. Tiger OpenAPI — Trading and Data Fees. https://docs-en.itigerup.com/docs/fee
46. FRED — rate limits (secundaria) y sitio oficial. https://apis.io/rate-limits/fred/fred-rate-limits/ ; https://fred.stlouisfed.org/docs/api/fred/
47. SEC — Accessing EDGAR Data. https://www.sec.gov/os/accessing-edgar-data
48. FINRA — ADF Regulation SHO. https://www.finra.org/filing-reporting/adf/adf-regulation-sho
49. exchange_calendars — README. https://github.com/gerrymanoim/exchange_calendars
50. pandas_market_calendars (no consultado en esta sesión). https://github.com/rsheftel/pandas_market_calendars
51. apicostcalc — "Polygon → Massive rebrand pricing" (sep-2026, secundaria). https://apicostcalc.com/blog/polygon-massive-rebrand-api-pricing.html
