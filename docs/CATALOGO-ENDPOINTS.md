# Catálogo de endpoints y datasets de Eslabón

> Versión 1 · 2026-10-22 · Junta en un solo lugar lo investigado en `investigacion/01, 02, 03, 07, 09, 10, 12, 13`,
> `CONOCIMIENTO.md`, `FUENTES-Y-HORIZONTES.md`, `ARQUITECTURA-NUBE.md`, `universo-ia-v0.csv` y `scripts/archivar/`,
> y agrega lo que faltaba: holdings de ETFs, N-PORT, FINRA, Banxico, calendarios y sandboxes de brokers.
> Esta pasada se verificó contra documentación pública. No se crearon cuentas, no se usaron credenciales y no se raspó
> nada; solo se bajó una vez el archivo público de holdings de cada emisor, como prueba.
>
> **Regla que manda (CONOCIMIENTO §1):** un endpoint en este catálogo **no** quiere decir que tenga señal. P0 quiere
> decir "gratis, legal, point-in-time y lo pide una rebanada de FUNCIONAL §7 o una hipótesis pre-registrada". Nada
> marcado NV se programa sin confirmarlo antes.

## 0. Cómo leer las tablas

| Columna | Valores |
|---|---|
| **Capa** | `precio` · `conoc` (conocimiento: filings, noticias) · `cadena` (cadena IA: series, holdings, energía) · `macro` · `ref` (referencia/identidad: tickers, FIGI, calendarios, SIC) · `broker` |
| **Costo** | `0` o el monto en USD/mes |
| **Auth** | `ninguna` · `llave` (llave gratis) · `cuenta` (cuenta de broker o de proveedor) |
| **PIT** | Sello point-in-time: `sí: <campo>` / `parcial` / `no` (en ese caso el sello es nuestro `ingested_at`) |
| **Términos** | ¿Permite uso automatizado personal? `sí` / `gris` / `no`. Si dice `no-redist.`, prohíbe redistribuir (esto importa para F15: no se manda a otros proveedores) |
| **Prio** | `P0` se construye ya · `P1` fase 2-3 o cuando lo pida una hipótesis · `P2` piloto con tope o más adelante · `✘` descartado |
| **Verif.** | `V21` verificado en fuente oficial el 2026-10-21 (notas previas) · `V22` verificado en esta pasada (2026-10-22) · `NV` no verificado |
| **Flujo** | `ID` ingesta diaria · `CI` captura intradía · `CO` conocimiento · `LAB` laboratorio · `CM` centro de mando |
| **Doc** | `[dN]` remite a la lista de documentación oficial del §5 |

---

## 1. Tabla maestra (una fila por endpoint o dataset)

### 1.1 Precio

| id | Proveedor | Endpoint / URL base | Qué trae | Mercado | Capa | Costo | Auth | Límites | Histórico | Latencia / frecuencia | PIT | Términos | Prio | Verif. | Flujo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALP-BARS | Alpaca | `https://data.alpaca.markets/v2/stocks/bars` (`timeframe=1Day/1Min`, `feed=iex\|sip`, `adjustment=raw`) [d1] | OHLCV diario y de minuto, multi-símbolo | EE.UU. | precio | 0 (Basic) | cuenta (llaves paper sirven) | 200 req/min | Desde 2016 | `feed=sip`: no deja pedir los últimos 15 min; `feed=iex`: tiempo real, pero IEX es ~2-3 % del volumen | no (guardar crudo con `ingested_at`; ajustar nosotros) | sí, personal; no-redist. | **P0** | V22 | ID, LAB |
| ALP-SNAP | Alpaca | `/v2/stocks/snapshots`, `/v2/stocks/{s}/bars/latest`, `/quotes/latest` [d1] | Última barra, quote y trade por símbolo | EE.UU. | precio | 0 | cuenta | 200 req/min (compartido con ALP-BARS) | — | Tiempo real IEX | no | sí; no-redist. | **P0** | V22 | CI, CM |
| ALP-WS | Alpaca | `wss://stream.data.alpaca.markets/v2/iex` [d1] | Barras de minuto, trades y quotes en streaming | EE.UU. | precio | 0 (99 SIP) | cuenta | **30 símbolos** en Basic | — | Tiempo real (IEX) | no | sí; no-redist. | P1 (solo si B pasa su kill-test) | V22 | CI, CM |
| ALP-CA | Alpaca | `/v1/corporate-actions` [d1] | Splits, dividendos, spin-offs, cambios de símbolo | EE.UU. | precio/ref | 0 | cuenta | 200 req/min | NV | Diario | parcial (fechas de anuncio/ex) | sí; no-redist. | **P0** | V22 | ID |
| ALP-OPT | Alpaca | `/v1beta1/options/bars\|trades\|snapshots\|chain` [d1] | Opciones; en Basic solo el feed "indicative" | EE.UU. | precio | 0 (OPRA: 99) | cuenta | 200 req/min; WS 200 quotes | Desde feb-2024 | Trades con 15 min de retraso | no | sí; no-redist. | P2 | V22 | LAB |
| TII-EOD | Tiingo | `https://api.tiingo.com/tiingo/daily/{t}/prices` [d2] | EOD crudo + ajustado (CRSP) + `divCash` + `splitFactor` | EE.UU. | precio | 0 (Power 30) | llave | 50/h, 1,000/día, **500 símbolos únicos/mes** | 30+ años | D+0 noche | no | sí, "internal use only"; no-redist. | **P0** (segunda fuente de ajustes) | V22 | ID |
| TII-META | Tiingo | `supported_tickers.zip` [d2] | Lista de tickers con `startDate`/`endDate` | EE.UU. | ref | 0 | ninguna | — | — | Diario | parcial | ídem | P1 | V21 | ID |
| MAS-BASIC | Massive (ex-Polygon) | `https://api.massive.com` (api.polygon.io sigue vivo) [d3] | Agregados EOD y minuto, referencia, tickers inactivos | EE.UU. | precio | 0 (Starter 29) | llave | **5 req/min** | 2 años (Basic) | EOD | no | uso individual; no-redist. | P2 | V21 | LAB |
| EODHD | EODHD | `https://eodhd.com/api/eod/{t}` [d4] | EOD 30+ años con **~60k deslistadas** de EE.UU. (pago) | Global | precio | 0 (20 llamadas/día) / 19.99 | llave | Pago: 100k/día | 30+ años | D+0 | no | personal; no-redist. | P2 (opción de pago para sesgo de supervivencia) | V21 | LAB |
| DBN | Databento | `EQUS.SUMMARY`, `XNAS.ITCH` vía API/flat files [d5] | EOD consolidado crudo; MBO/trades por venue | EE.UU. | precio | Por uso (+125 de crédito) | cuenta | — | XNAS.ITCH desde 2018 (NV) | — | no | personal (ambiguo) | P2 (microestructura puntual) | V21 | LAB |
| AV-TS | Alpha Vantage | `TIME_SERIES_DAILY` [d6] | EOD; `full` y `DAILY_ADJUSTED` son premium | EE.UU. | precio | 0 | llave | **25/día** | 100 puntos (gratis) | D+0 | no | licencia AV | ✘ | V22 | — |
| YF | yfinance (Yahoo) | No oficial | EOD/minuto (30 días) | Global | precio | 0 | ninguna | 429 frecuentes | Largo, sin deslistadas | — | no | **no**: los ToS de Yahoo prohíben "robots, spiders, scrapers" | ✘ (solo notebooks) | V22 | — |
| STOOQ | Stooq | `stooq.com/db/h` | Bulk CSV EOD | Global | precio | 0 | ¿captcha/llave? | NV | Largo | — | no | sin términos claros | ✘ | NV | — |

### 1.2 Conocimiento (filings, noticias, atención)

| id | Proveedor | Endpoint / URL base | Qué trae | Mercado | Capa | Costo | Auth | Límites | Histórico | Latencia / frecuencia | PIT | Términos | Prio | Verif. | Flujo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SEC-SUB | SEC EDGAR | `https://data.sec.gov/submissions/CIK##########.json` [d7] | Historia de filings, tickers, bolsas y nombres anteriores | EE.UU. | conoc/ref | 0 | ninguna (**User-Agent con correo**) | **10 req/s** | 1993-2001+ | < 1 s | **no confiable: `acceptanceDateTime` cambió de valor (L-029); usar `<ACCEPTANCE-DATETIME>` de SEC-DOCS** | sí | **P0** | V22 | ID, CO |
| SEC-XBRL | SEC EDGAR | `/api/xbrl/companyfacts/…`, `/companyconcept/…`, `/frames/{tax}/{tag}/{u}/CY2025Q3I.json` [d7] | Hechos XBRL (capex, concentración de clientes, etc.) | EE.UU. | conoc/cadena | 0 | ninguna (UA) | 10 req/s | ~2009+ | ~1 min | sí: `filed` + `accn` (usar la primera; conector en investigacion/21) | sí | **P0** | V22 | ID, CO |
| SEC-BULK | SEC EDGAR | `companyfacts.zip`, `submissions.zip` [d7] | Todo lo anterior en bulk | EE.UU. | conoc | 0 | ninguna (UA) | — | Completo | Nocturno ~03:00 ET | sí (mismos campos) | sí | **P0** | V22 | ID |
| SEC-IDX | SEC EDGAR | `/Archives/edgar/daily-index/`, Atom `cgi-bin/browse-edgar?action=getcurrent` [d8] | Índice diario y "latest filings" | EE.UU. | conoc | 0 | ninguna (UA) | 10 req/s | Desde 1993 | Índice ~22:00 ET; RSS casi en tiempo real | sí | sí | **P0** | V21 | ID, CO |
| SEC-DOCS | SEC EDGAR | `/Archives/edgar/data/{cik}/{accn}/…` [d8] | Documentos: Form 4 XML, 8-K (2.02, 1.01, 7.01, 8.01) + EX-99.1, 6-K, 10-K/Q | EE.UU. | conoc | 0 | ninguna (UA) | 10 req/s | 2001+ (Form 4 XML 2003+) | Minutos; Form 3/4/5 hasta las 22:00 ET | sí: `<ACCEPTANCE-DATETIME>` | sí | **P0** | V21 | CO |
| SEC-6K-TSM | SEC EDGAR | 6-K de TSMC, CIK 1046179 (también ASE 1122411 y UMC) [d8] | Ventas mensuales con hora exacta | TW/EE.UU. | cadena | 0 | ninguna (UA) | 10 req/s | Años (6-K) | ~día 8-10, antes de la apertura de EE.UU. | **sí: `acceptanceDateTime`** (p. ej. 2026-10-08 06:12:39 ET) | sí | **P0** (H-IA1) | V21 | ID, CO, LAB |
| SEC-EFTS | SEC EDGAR | `https://efts.sec.gov/LATEST/search-index?q=…&forms=…` [d9] | Búsqueda de texto completo, anexos incluidos | EE.UU. | conoc | 0 | ninguna (UA) | 10 req/s; nada de crawling masivo | 2001+ | Tiempo real | sí (vía filing) | gris (no está documentado como API) | P1 | V22 (FAQ) | CO, LAB |
| FEDREG | Federal Register | `https://www.federalregister.gov/api/v1/documents.json` [d10] | Reglas BIS (export controls), aranceles | EE.UU. | cadena | 0 | ninguna | NV | 1994+ | Diario | sí: `publication_date` (el evento real es el anuncio de BIS, que llega antes) | sí (público) | **P0** | V21 | CO |
| ALP-NEWS | Alpaca (Benzinga) | `https://data.alpaca.markets/v1beta1/news`; WS `…/v1beta1/news` [d1] | Titulares con `symbols[]`, ~130/día | EE.UU. | conoc | 0 si Basic lo incluye (NV) / 99 | cuenta | 200 req/min; 50 por página | **2015+** | 15 min (gratis) / tiempo real | sí: `created_at` (usar solo el titular; `updated_at` reescribe) | sí; no-redist. | P1 | Doc V22; inclusión en Basic **NV** | CO, CM |
| GDELT-DOC | GDELT | `https://api.gdeltproject.org/api/v2/doc/doc` [d11] | Conteos y timelines por palabra/organización | Global | conoc | 0 | ninguna | 250 resultados por consulta | 2017+ | 15 min | sí: fecha de la nota | sí, con atribución | P1 | V21 | CO |
| GDELT-BQ | GDELT/Google | BigQuery `gdelt-bq.gdeltv2.*_partitioned` [d11] | GKG/Events completos | Global | conoc | 0 (sandbox 1 TiB/mes) | cuenta Google | Filtrar siempre por `_PARTITIONTIME` | 2015+ | 15 min | sí | sí, con atribución | P2 | V21 | LAB |
| DART | OpenDART (FSS) | `https://opendart.fss.or.kr/api/…` [d12] | Divulgaciones y estados financieros de Corea | KR | conoc | 0 | llave | ~20,000/día (NV) | 1999+ / financieros 2015+ | Minutos | sí: `rcept_dt` | sí (copyright FSS) | P1 (P0 al abrir Corea) | V21 (límite NV) | CO |
| REDDIT | Reddit Data API | `oauth.reddit.com` | Posts de r/wallstreetbets como filtro de "no comprar" | Global | conoc | 0 (no comercial) | cuenta + aprobación | ~100 QPM (NV) | Solo lo que exponga la API | Tiempo real | parcial: `created_utc` | gris (no comercial, con aprobación) | P2 (antes P1; la revisión pide recortar alcance) | NV | CO |
| X-API | X | `api.x.com/2/…` pago por uso [d13] | Posts | Global | conoc | 0.005 USD/post | cuenta | Tope 3 M posts/mes | Según tier | Tiempo real | sí: `created_at` | sí (API); raspar está prohibido | P2 (piloto ≤ 20 USD) | V21 | CO |
| HN-ALG | Algolia HN | `https://hn.algolia.com/api/v1/search_by_date` [d14] | Conteo de historias sobre "GPU/LLM" | Global | conoc | 0 | ninguna | 10,000/h | 2007+ | Minutos | sí: `created_at_i` | sí | P2 | V21 | LAB |
| MAS-NEWS | Massive | `/v2/reference/news` [d3] | Noticias multi-publisher con sentiment | EE.UU. | conoc | 79 (Developer) | llave | — | 2016-06+ | Horaria | parcial (el sentiment se calculó después) | individual; no-redist. | P2 (solo si ALP-NEWS no es gratis) | V21 | CO |
| GTRENDS | Google Trends API (alfa) | Por solicitud [d15] | Atención relativa | Global | conoc | 0 | solicitud | NV | 1,800 días | D+1 | no | sí (oficial) | P2 | V21 | LAB |
| PRN-RSS | PR Newswire | RSS por industria | Comunicados | Global | conoc | 0 | ninguna | — | — | Tiempo real | sí | **no**: prohíbe robots y entrenar ML | ✘ | V21 | — |
| HKEXN | HKEXnews | — | Divulgaciones de HK | HK | conoc | 0 | — | — | — | — | — | **no**: prohíbe acceso programático | ✘ | V21 | — |
| NEWSAPI | NewsAPI.org | — | Noticias | Global | conoc | 449 | llave | Gratis con 24 h de retraso y solo desarrollo | — | — | — | no en producción (plan gratis) | ✘ | V21 | — |
| TII-NEWS / FH-NEWS / AV-NS / MKTX | Tiingo / Finnhub / Alpha Vantage / Marketaux | — | Noticias | EE.UU. | conoc | 0-50 | llave | — | 3 meses / 1 año / NV | — | parcial | licencias | ✘ (no dan 2019-2026 barato) | V21 | — |
| SA / FOOL / GNEWS / TIKTOK | Seeking Alpha, Motley Fool, Google News RSS, TikTok Research | — | — | — | conoc | — | — | — | — | — | — | no / no elegible desde MX | ✘ | V21 | — |
| STWITS | StockTwits | `api.stocktwits.com` | Mensajes | EE.UU. | conoc | ? | ? | — | — | — | — | portal da 403 | P2 (si abre registro) | NV | — |

### 1.3 Cadena de la IA (series, holdings, energía)

| id | Proveedor | Endpoint / URL base | Qué trae | Mercado | Capa | Costo | Auth | Límites | Histórico | Latencia / frecuencia | PIT | Términos | Prio | Verif. | Flujo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TSMC-XLS | TSMC IR | `https://investor.tsmc.com/english/monthly-revenue` (`Historical_Monthly_Revenue <Mes>.xlsx`) [d16] | Ventas mensuales consolidadas | TW | cadena | 0 | ninguna | Descarga única mensual | **1999-2026** (consolidado desde 2006-04) | ~día 8-10 | no (corregida; fechar con SEC-6K-TSM) | personal, no comercial; no-redist. | **P0** (H-IA1) | V21 | LAB |
| TWSE-L | TWSE OpenAPI | `https://openapi.twse.com.tw/v1/opendata/t187ap05_L` [d17] | Ventas mensuales de las ~1,088 listadas (TSMC, UMC, ASE, Hon Hai…) | TW | cadena | 0 | ninguna | Bajo (4 peticiones por corrida) | **Solo la foto vigente** (archivo propio desde 2026-10-21) | Días 1-10 del mes | sí: nuestro `ingested_at` + `出表日期` | sí: vía consentida, licencia data.gov.tw (citar) | **P0** (ya se archiva) | V22 | ID |
| TPEX-O | TPEx OpenAPI | `https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O` [d18] | Ídem, OTC (Phison, WIN Semi, GlobalWafers…) | TW | cadena | 0 | ninguna | Bajo | Foto vigente | Días 1-10 | ídem | sí | **P0** (ya se archiva) | V21 | ID |
| TWSE-P / TPEX-R | TWSE / TPEx | `…/t187ap05_P`, `…/t187ap05_R` | Públicas no listadas / emergentes | TW | cadena | 0 | ninguna | Bajo | Foto vigente | Mensual | ídem | sí | P2 (se archivan porque es barato) | V21 | ID |
| MOPS-HIST | TWSE MOPS | `mops.twse.com.tw/nas/t21/…`, `mopsov.twse.com.tw` | Historia mensual 2013+ | TW | cadena | 0 | — | — | 2013+ | — | no | **no**: robots `Disallow: /` y términos | ✘ (salvo permiso escrito) | V21 | — |
| IR-TW | IR de 8 empresas TW | Ver `scripts/archivar/README.md` | Historia mensual (MediaTek y Delta, con fecha de publicación) | TW | cadena | 0 | ninguna | Puntual, 1 petición cada 7 s | 2006-2023+ según empresa | Mensual | parcial (MediaTek 2021+, Delta) | personal; varía por sitio | **P0** (hecho; actualización mensual) | V21 | LAB |
| KR-EXP-M | Korea Customs (data.go.kr) | `data.go.kr` catálogo 15101641 [d19] | Exportaciones mensuales por partida (semis) | KR | cadena | 0 | llave (data.go.kr) | NV | Varios años | Día 1 (comunicado); la API se revisa ~día 15 | parcial (guardar vintages) | sí (sin restricción) | P1 (H-IA2) | V21 | ID |
| KR-EXP-10D | KCS / MOTIR | Comunicados de los días 11 y 21 | Cortes de 10 y 20 días | KR | cadena | 0 | — | Manual | Desde que se capture | Días 11 y 21 | sí: fecha del comunicado | público | P1 (manual) | V21 | CO |
| SAMSUNG-PRE | Samsung IR / DART | `samsung.com/global/ir` [d20] | Guía preliminar trimestral | KR | cadena | 0 | — | Manual | Años | ~1 semana después del cierre del trimestre | sí: fecha de divulgación | público | P1 (evento) | V21 | CO |
| SIA | SIA / WSTS | Comunicado mensual | Ventas globales de semis | Global | cadena | 0 | — | Manual | 40 años (WSTS) | ~35 días de rezago | sí: fecha del comunicado | público | P2 | V21 | LAB |
| DRAMX | TrendForce | — | DRAM/NAND spot | Global | cadena | — | — | — | — | — | — | **no**: prohíbe crawlers | ✘ | V21 | — |
| ETF-ISH | iShares (BlackRock) | `https://www.ishares.com/us/products/239705/ishares-semiconductor-etf/latest-holdings.csv` (IGV: `/239771/…`) [d21] | Holdings diarios de SOXX e IGV: ticker, peso, cantidad (**sin CUSIP/ISIN**) | EE.UU. | cadena/ref | 0 | ninguna | 1 vez al día | **Solo el día** (el `.ajax?asOfDate=` ya no funciona) | Diario, D-1 | sí: "as of" en el archivo + `ingested_at` | **gris**: permite descargar "for your personal use", pero prohíbe "robot, spider… to monitor or copy"; no-redist. | **P0** (archivar diario; pedir permiso o aceptar zona gris: decide Kike) | V22 | ID |
| ETF-SSGA | SSGA (SPDR) | `https://www.ssga.com/library-content/products/fund-data/etfs/us/holdings-daily-us-en-{xsd,xlk,xlu}.xlsx` [d22] | Holdings con CUSIP, SEDOL, peso y acciones | EE.UU. | cadena/ref | 0 | ninguna | 1 vez al día | Solo el día | Diario | sí: "As of" | gris: copia "for your own personal use"; no-redist.; robots no bloquea `fund-data` | **P0** | V22 | ID |
| ETF-VE | VanEck | `https://www.vaneck.com/us/en/etf/equity/smh/holdings/download/xlsx/` (pide cookies) [d23] | Holdings de SMH con FIGI | EE.UU. | cadena/ref | 0 | ninguna | **`Crawl-delay: 25`** | Solo el día | Diario | sí: "Daily Holdings … 10/20/2026" | sí, personal ("electronically store copies… for your own personal use"); no-redist. | **P0** | V22 | ID |
| ETF-GX | Global X | `https://assets.globalxetfs.com/funds/holdings/{aiq,dtcr}_full-holdings_YYYYMMDD.csv` [d24] | Holdings con SEDOL; **la URL con fecha da histórico** | EE.UU. | cadena/ref | 0 | ninguna | Bajo | **Ventana de ≥ ~4 meses** (20260630 sí; 20240628 da 404) | Diario | sí: fecha en la URL y en el archivo | NV (no hay página de términos) | P1 (**rellenar la ventana ya**, antes de que se borre) | V22 | ID |
| ETF-FT | First Trust | `https://www.ftportfolios.com/Retail/Etf/EtfHoldings.aspx?Ticker=GRID` (HTML) [d25] | Holdings de GRID con CUSIP | EE.UU. | cadena/ref | 0 | ninguna | — | Solo el día | Diario | sí: "as of" | gris: "may not reproduce… without express permission" | P1 | V22 | ID |
| ETF-INV | Invesco | `https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/QQQ/holdings/fund?idType=ticker&productType=ETF` [d26] | Holdings de QQQ con CUSIP | EE.UU. | cadena/ref | 0 | ninguna | — | Solo el día | Diario | sí: `effectiveDate` | **no**: §10 prohíbe "robots… data gathering" y "repeated automated access" | ✘ automatizado (QQQ = Nasdaq-100; ver huecos) | V22 | — |
| NPORT-DERA | SEC DERA | `https://www.sec.gov/files/dera/data/form-n-port-data-sets/{AAAA}q{N}_nport.zip` [d27] | Holdings de todos los fondos registrados (ETFs de iShares, SSGA, VanEck, FT y GX) | EE.UU. | cadena/ref | 0 | ninguna (UA) | 10 req/s; ZIP de ~440 MB | **2019q4-2026q3** | Trimestral; el público es el 3.er mes del trimestre, ~60 días después | sí: fecha de filing (nombres de campo NV: leer `nport_readme.pdf`) | sí | **P0** (universo PIT histórico) | V22 | LAB |
| NPORT-EDGAR | SEC EDGAR | NPORT-P por fondo, p. ej. SOXX: `/Archives/edgar/data/1100663/000207169126019781/primary_doc.xml` [d27] | Holdings de un fondo con ISIN/CUSIP (sin ticker) | EE.UU. | cadena/ref | 0 | ninguna (UA) | 10 req/s | 2019+ | Igual | sí: `acceptanceDateTime` | sí | P1 | V22 | LAB |
| KFRENCH | Ken French Data Library | `mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html` | Retornos de industrias 1926+ (H-IA5) | EE.UU. | cadena/macro | 0 | ninguna | Descarga única | 1926+ | Mensual | no (se revisa) | académico (NV) | P1 (H-IA5) | NV | LAB |
| EIA-930 | EIA API v2 | `https://api.eia.gov/v2/electricity/rto/region-data` [d28] | Demanda horaria por región (PJM, ERCOT) | EE.UU. | cadena | 0 | llave | NV | API 2019+ | ~1 h | parcial (guardar vintages) | sí (dominio público) | P1 | V21 | ID |
| EIA-OTROS | EIA | `retail-sales`, STEO, EIA-860M, `natural-gas/pri` [d28] | Ventas eléctricas, pronósticos, generadores planeados, Henry Hub | EE.UU. | cadena/macro | 0 | llave | NV | 1997-2015+ | Mensual / diario | sí: calendario de publicación | sí | P2 | V21 | ID |
| CENSUS-C30 | Census | API de construcción, serie "Data center" [d29] | Gasto mensual en construcción de data centers | EE.UU. | cadena | 0 | llave opcional | NV | 2014-01+ | 1.er día hábil, 10:00 ET | sí: calendario + vintages | sí | P1 | V21 | ID |
| CENSUS-HS | Census | International Trade API (HS 847150, 854231, 851762…) [d29] | Importaciones de servidores, GPU y equipo de red | EE.UU. | cadena | 0 | llave opcional | NV | 2010+ | ~35 días (FT-900, 8:30 ET) | sí: calendario | sí | P1 | V21 | ID |
| PJM-BRA | PJM | Reportes PDF/XLS de la subasta de capacidad [d30] | Precio de capacidad (evento anual) | EE.UU. | cadena | 0 | ninguna | Manual | 2007+ | Anual (29/30: ~15-dic-2026) | sí: fecha del reporte | público | P2 (evento) | V21 | CO |
| PJM-DM2 | PJM Data Miner 2 | API [d30] | Carga y LMP horarios | EE.UU. | cadena | 0 | cuenta | NV | Años | Casi en tiempo real | parcial | no-redist. | P2 | V21 | — |
| ERCOT-API | ERCOT | Public API [d31] | Carga y precios cada 5 min | EE.UU. | cadena | 0 | cuenta | NV | 2023-12+ | 5 min | parcial | sí (puede bloquear fuera de EE.UU., NV) | P2 | V21 | — |
| BLS / USASP | BLS, USAspending | `api.bls.gov`, `api.usaspending.gov` | Empleo en construcción; contratos federales | EE.UU. | cadena/macro | 0 | llave opcional / ninguna | NV | 1990s+ / FY2001+ | Mensual / diaria | parcial | sí | P2 | V21 | — |

### 1.4 Macro, eventos y mercado (short interest, opciones, calendarios de eventos)

| id | Proveedor | Endpoint / URL base | Qué trae | Mercado | Capa | Costo | Auth | Límites | Histórico | Latencia / frecuencia | PIT | Términos | Prio | Verif. | Flujo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BANXICO-SIE | Banxico | `https://www.banxico.org.mx/SieAPIRest/service/v1/series/SF43718/datos` (FIX) [d32] | Tipo de cambio FIX y demás series del SIE | MX | macro | 0 | llave (token) | Oportuna 80/min y 40,000/día; histórica 200/5 min y 10,000/día | Décadas | Diario (FIX ~12:00 CDMX) | sí: fecha de la observación (el FIX se publica en el DOF al día hábil siguiente; ver investigacion/21) | sí | **P0** (libro fiscal y benchmark neto MX) | V22 (límites); serie SF43718 verificada 2026-11-01 | ID |
| FRED | St. Louis Fed | `https://api.stlouisfed.org/fred/series/observations` [d33] | Series macro (tasas, IP de semis `IPG3344S`, cobre, PPI) | EE.UU./global | macro | 0 | llave | **120 req/min (oficial)** | Varía | Según la serie | no (usar ALFRED) | sí; **algunas series con copyright de terceros** (ICE: 3 años desde abr-2026) | P1 | **V 2026-10-23** (investigacion/17; conector `eslabon-fred-conector`) | ID |
| ALFRED | St. Louis Fed | Mismo endpoint con `realtime_start`/`realtime_end`/`vintage_dates` [d33] | Vintages (qué se sabía en la fecha T) | EE.UU. | macro | 0 | llave | Igual | Varía | — | **sí: `realtime_start`** | sí | P1 | **V 2026-10-23** (investigacion/17) | LAB |
| FINRA-SI | FINRA | `https://cdn.finra.org/equity/otcmarket/biweekly/shrtAAAAMMDD.csv` [d34] | Short interest quincenal (listadas desde jun-2021) | EE.UU. | macro/conoc | 0 | ninguna | — | 1 año en línea; archivo desde 2014 | 2 veces al mes, ~1 semana de rezago | sí: fecha de liquidación + calendario de publicación | NV (Terms genérico sin revisar) | P2 | V22 | ID |
| FINRA-RSHO | FINRA | `https://cdn.finra.org/equity/regsho/daily/CNMSshvolAAAAMMDD.txt` [d34] | Volumen diario en corto (TRF/ADF, no el total del mercado) | EE.UU. | macro | 0 | ninguna | — | CNMS desde 2018-08-01 | Mismo día, ≤ 18:00 ET | sí: fecha del archivo (a veces sale versión "Updated") | NV | P2 | V22 | ID |
| FINRA-API | FINRA Query API | `https://api.finra.org/data/group/otcMarket/name/EquityShortInterest` [d34] | Short interest por API | EE.UU. | macro | 0 (Public) | cuenta (OAuth2) | 1,200 req/min; 10 GB/mes | Ambiguo | Quincenal | sí | no comercial | P2 | V22 | — |
| CBOE-PC | Cboe | Estadísticas diarias put/call | Ratio put/call | EE.UU. | macro | 0 | ninguna | — | Años | D+0 | sí: fecha | revisar redistribución | P2 | NV | — |
| AV-EARN | Alpha Vantage | `https://www.alphavantage.co/query?function=EARNINGS_CALENDAR` (CSV) [d6] | Calendario de resultados **ex ante** | EE.UU. | conoc | 0 | llave | 25/día (basta: una llamada trae todo el calendario) | Hacia adelante (`horizon` NV) | Diario | no: guardar foto diaria propia | licencia AV | P1 | V22 (límite) / parámetros NV | ID, CI |
| FH-EARN | Finnhub | `/calendar/earnings?from&to` [d35] | Calendario de resultados | EE.UU. | conoc | 0 | llave | 60/min (terceros) | NV | Diario | no | uso personal (NV) | P2 | NV | ID |
| NASDAQ-CAL | Nasdaq | `api.nasdaq.com/api/calendar/earnings` | Calendario de resultados | EE.UU. | conoc | 0 | ninguna | — | — | — | no | **gris**: API no documentada; los términos no cargaron | ✘ | NV | — |
| FOMC-CAL | Federal Reserve | `https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm` | Fechas del FOMC (días sin operar en B) | EE.UU. | macro/ref | 0 | ninguna | Carga manual anual | Años | Anual | sí | público | P1 | NV | CI |
| BLS-CAL | BLS | `https://www.bls.gov/schedule/` | Calendario de datos macro (empleo, CPI) | EE.UU. | macro/ref | 0 | ninguna | Manual/anual | — | Anual | sí | público | P1 | NV | CI |

### 1.5 Referencia e identidad

| id | Proveedor | Endpoint / URL base | Qué trae | Mercado | Capa | Costo | Auth | Límites | Histórico | Latencia / frecuencia | PIT | Términos | Prio | Verif. | Flujo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OPENFIGI | OpenFIGI (Bloomberg) | `https://api.openfigi.com/v3/mapping` [d36] | Ticker + bolsa → FIGI / ShareClassFIGI | Global | ref | 0 | llave | Con llave: 250 req/min y 100 jobs por request (sin llave: 25 req/min) | — | — | no (guardar con `valid_from`) | sí | **P0** | V21 | ID |
| SEC-TICK | SEC | `https://www.sec.gov/files/company_tickers.json`, `company_tickers_exchange.json` [d7] | Ticker ↔ CIK actual | EE.UU. | ref | 0 | ninguna (UA) | 10 req/s | Solo la foto actual (historia: SEC-SUB) | Diario | no (archivar diario) | sí | **P0** | V21 | ID |
| SEC-TICK-MF | SEC | `company_tickers_mf.json` [d7] | Ticker ↔ serie/clase de fondos (para ligar ETF con NPORT) | EE.UU. | ref | 0 | ninguna (UA obligatoria; sin ella da 403) | 10 req/s | Foto actual | Diario | no | sí | P1 | V22 (403 sin UA) | ID |
| NDQ-SYM | Nasdaq Trader | `https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt`, `otherlisted.txt` | Directorio diario de símbolos de todas las bolsas (ETF sí/no, test issue) | EE.UU. | ref | 0 | ninguna | — | Foto diaria (archivar) | Diario | no (archivar) | NV | P1 | NV | ID |
| XCAL | exchange_calendars (librería) | `pip install exchange_calendars` [d37] | Sesiones, feriados y medias jornadas (XNYS, XMEX, XTAI, XKRX, XHKG) | Global | ref | 0 | — | — | Décadas | Por versión | sí (versionado; **23/5 desde el 6-dic-2026**: vigilar) | Apache-2.0 | **P0** | V22 | ID, CI, LAB |
| PMCAL | pandas_market_calendars | Librería [d37] | Ídem, réplica de exchange_calendars | Global | ref | 0 | — | — | — | — | sí | MIT | P2 (redundante) | V22 | — |
| NYSE-HOL | NYSE | `https://www.nyse.com/markets/hours-calendars` | Feriados oficiales (2026-2027) | EE.UU. | ref | 0 | ninguna | Manual | — | Anual | sí | público | P1 (validar XCAL) | V22 | — |
| ALP-CAL | Alpaca | `/v2/calendar`, `/v2/clock` (host paper-api) [d38] | Sesiones 1970-2029 con medias jornadas; ¿abierto ahora? | EE.UU. | ref/broker | 0 | cuenta | 200 req/min | 1970-2029 | — | sí | sí | **P0** | V22 | CI, CM |
| ALP-ASSETS | Alpaca | `/v2/assets` [d38] | Tradable, fractionable, shortable, easy-to-borrow | EE.UU. | ref/broker | 0 | cuenta | 200 req/min | Foto actual | Diario | no (archivar) | sí | **P0** | V22 | ID |
| BMV-SIC | BMV | Excel "Mercado Global" (POST) `…/Informacion_de_emisora/_rid/541/_mto/3/_mod/doDownload?idTipoMercado=CGEN_GLOB` [d39] | Emisoras listadas en el SIC | MX | ref | 0 | ninguna | Manual (1 petición) | Foto actual | Ad hoc | no (archivar) | NV | P1 (manual, mensual) | V21 | LAB |
| BIVA-SIC | BIVA | — | Ídem | MX | ref | 0 | — | — | — | — | — | — | P2 | NV (la página necesita JavaScript) | — |
| KRX-OAPI | KRX Open API | `openapi.krx.co.kr` | Diario por mercado (~2010+) | KR | precio/ref | 0 | llave | ~10,000 (NV) | ~2010+ | ~08:00 KST | no | términos KRX | P2 (fase 5) | V21 | — |

### 1.6 Brokers (resumen; el detalle está en el §2)

| id | Proveedor | Endpoint / URL base | Qué trae | Mercado | Capa | Costo | Auth | Límites | Histórico | Latencia / frecuencia | PIT | Términos | Prio | Verif. | Flujo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALP-PAPER | Alpaca | `https://paper-api.alpaca.markets/v2/{account,orders,positions,account/activities,account/portfolio/history}` [d38] | Cuenta paper de 100k USD simulados | EE.UU. | broker | 0 | cuenta (solo email, **cualquier país**) | 200 req/min (cifra de soporte; no está en la doc de referencia) | Desde que se abre | Tiempo real | sí: `submitted_at`, `filled_at` | sí | **P0** | V22 | CI, CM |
| ALP-TU | Alpaca | `wss://paper-api.alpaca.markets/stream` (`trade_updates`) [d38] | Eventos de llenado en vivo | EE.UU. | broker | 0 | cuenta | — | — | Tiempo real | sí | sí | P1 | V21 | CI, CM |
| IBKR-TWS | Interactive Brokers | TWS / IB Gateway por socket (paper: puertos 7497 / 4002) [d40] | Trading y datos; KRX, HKEX, BMV | Global | broker | 0 + datos | cuenta **live abierta y fondeada** | 50 msg/s; históricos 60 cada 10 min | Sin deslistadas | Tiempo real | sí | sí | P2 (si Kike fondea) | V22 (por fragmentos; monto mínimo NV) | CI |
| IBKR-WEB | Interactive Brokers | Client Portal Gateway / Web API [d40] | REST + WS | Global | broker | 0 | cuenta + login manual con 2FA | 10 req/s con CP Gateway; penalty box | — | — | sí | sí | P2 | V22 | — |
| TRADIER-SB | Tradier | `https://sandbox.tradier.com/v1` [d41] | Trading simulado y datos con 15 min de retraso | EE.UU. | broker | 0 | cuenta gratis | 60 req/min | Intradía corto | 15 min | sí | sí | P2 | V22 | — |
| TASTY-CERT | tastytrade | `https://api.cert.tastyworks.com` [d42] | Sandbox de órdenes (sin datos; llenados sintéticos) | EE.UU. | broker | 0 | cuenta sandbox | NV | — | — | — | sí | ✘ (no sirve para validar lógica con precios) | V22 | — |
| WEBULL-OAPI | Webull | OpenAPI con sandbox de paper (jul-2026) [d43] | Trading paper | EE.UU. | broker | 0 | cuenta Webull US | NV | — | — | — | NV | P2 (preguntar por Webull México) | V22 parcial | — |
| SCHWAB / FUTU | Schwab, moomoo/Futu | — | — | — | broker | — | cuenta | — | — | — | — | Schwab: mínimo alto, sin paper; Futu: no acepta MX | ✘ | V21 | — |

### 1.7 Conteo por prioridad

Se cuenta **una fila = un id** (las filas agrupadas cuentan como una).

| Prioridad | Filas | Cuáles |
|---|---|---|
| **P0** | **26** | ALP-BARS, ALP-SNAP, ALP-CA, TII-EOD, SEC-SUB, SEC-XBRL, SEC-BULK, SEC-IDX, SEC-DOCS, SEC-6K-TSM, FEDREG, TSMC-XLS, TWSE-L, TPEX-O, IR-TW, ETF-ISH, ETF-SSGA, ETF-VE, NPORT-DERA, BANXICO-SIE, OPENFIGI, SEC-TICK, XCAL, ALP-CAL, ALP-ASSETS, ALP-PAPER |
| **P1** | **26** | ALP-WS, ALP-TU, TII-META, SEC-EFTS, ALP-NEWS, GDELT-DOC, DART, KR-EXP-M, KR-EXP-10D, SAMSUNG-PRE, ETF-GX, ETF-FT, NPORT-EDGAR, KFRENCH, EIA-930, CENSUS-C30, CENSUS-HS, FRED, ALFRED, AV-EARN, FOMC-CAL, BLS-CAL, SEC-TICK-MF, NDQ-SYM, NYSE-HOL, BMV-SIC |
| **P2** | **30** | ALP-OPT, MAS-BASIC, EODHD, DBN, GDELT-BQ, REDDIT, X-API, HN-ALG, MAS-NEWS, GTRENDS, STWITS, TWSE-P/TPEX-R, SIA, PJM-BRA, PJM-DM2, ERCOT-API, EIA-OTROS, BLS/USASP, FINRA-SI, FINRA-RSHO, FINRA-API, CBOE-PC, FH-EARN, PMCAL, BIVA-SIC, KRX-OAPI, IBKR-TWS, IBKR-WEB, TRADIER-SB, WEBULL-OAPI |
| **✘** | **14** | AV-TS, YF, STOOQ, PRN-RSS, HKEXN, NEWSAPI, TII/FH/AV/MKTX (noticias), SA/FOOL/GNEWS/TIKTOK, MOPS-HIST, DRAMX, ETF-INV (automatizado), NASDAQ-CAL, TASTY-CERT, SCHWAB/FUTU |

**Total: 96 filas.** Costo de todo lo P0 + P1: **0 USD/mes**.

---

## 2. Brokers en modo PAPER

### 2.1 Alpaca paper (el que usamos primero)

| Tema | Dato | Verif. |
|---|---|---|
| Quién puede abrirla | **Cualquier persona del mundo, solo con email** ("Paper Only"). 100k USD simulados; se pueden tener varias cuentas paper. No hay que fondear | V22 [d38] |
| Host de trading | `https://paper-api.alpaca.markets` (live: `api.alpaca.markets`). Llaves en headers `APCA-API-KEY-ID` / `APCA-API-SECRET-KEY`; las de paper son distintas de las de live | V22 |
| Endpoints clave | `GET /v2/account` · `POST/GET/DELETE /v2/orders` (market, limit, stop, OPG/CLS, bracket/OCO/OTO) · `GET/DELETE /v2/positions` · `GET /v2/assets` · `GET /v2/clock` · `GET /v2/calendar` · `GET /v2/account/activities[/{type}]` (llenados = `FILL`, dividendos) · `GET /v2/account/portfolio/history` · `GET /v2/options/contracts` · WS `wss://paper-api.alpaca.markets/stream` (`trade_updates`) | V22 |
| Host de datos | `https://data.alpaca.markets`: `/v2/stocks/bars\|trades\|quotes\|snapshots` (+ `latest`), `/v1/corporate-actions`, `/v1beta1/news`, `/v1beta1/options/*`. WS: `wss://stream.data.alpaca.markets/v2/iex` | V22 |
| Límites | Datos en Basic: **200 llamadas/min**; Algo Trader Plus: 10,000/min. Trading: **200 req/min por cuenta** (paper y live por separado) según la página de soporte; no aparece en la referencia de la API | V22 / trading V21 |
| WebSocket | Basic: **30 símbolos**, solo IEX. Opciones: 200 quotes (indicative). Plus: ilimitado, SIP + OPRA | V22 |
| Qué es gratis | Paper completo; barras desde 2016 (`feed=sip` sin los últimos 15 min; `feed=iex` en tiempo real); corporate actions; opciones "indicative" desde feb-2024. **News en Basic: NV** (la doc no lo dice; lo resuelve una llamada de prueba con `symbols=NVDA&start=2019-01-01`) | V22 |
| De pago | Algo Trader Plus **99 USD/mes**: SIP (CTA+UTP) en tiempo real, OPRA, WS sin límite | V22 |
| Limitaciones del simulador | No simula dividendos ni comisiones regulatorias/de préstamo; ~10 % de las órdenes salen con llenado parcial aleatorio; llena contra IEX (optimista). **Las fracciones no admiten OPG/CLS; CLS se rechaza después de las 15:50 ET** (revisión, hallazgo 13) | V21-22 |
| México (cuenta real) | Alpaca abre a no residentes desde oct-2025 con 1 USD mínimo, pero **México no aparece en ninguna lista oficial**: lo contesta soporte (pendiente #1 de la revisión) | NV |

### 2.2 Interactive Brokers paper

| Tema | Dato | Verif. |
|---|---|---|
| Requisito | Paper ligado a una **cuenta live abierta**; la doc de la Web API pide cuenta "fully open and funded". Las cuentas trial no tienen API. El paper se pide en el Portal y queda listo al siguiente día hábil. Monto mínimo de fondeo para paper: **NV** (para datos en tiempo real piden 500 USD de capital) | V22 por fragmentos (las páginas de IBKR dan 403) |
| TWS API | Socket contra TWS o **IB Gateway** (Java, siempre prendido). Puertos paper: **7497** (TWS) / **4002** (Gateway); live: 7496 / 4001. SDK oficial en Python; `ib_async` de la comunidad. Para que el Gateway no se caiga: IBC (reinicio diario, 2FA semanal) | V22 |
| Web API | Para individuos: Client Portal Gateway local + login manual con 2FA (OAuth solo institucional) | V22 |
| Límites | TWS: (líneas de datos / 2) mensajes/s, o sea 50/s con 100 líneas. Históricos: nada idéntico en 15 s, ≤ 6 del mismo contrato en 2 s, ≤ 60 cada 10 min. Web API: 10 req/s con CP Gateway, 429 y "penalty box" de 10-15 min | V22 |
| Datos en paper | Comparte las suscripciones de la live (mismo equipo, no al mismo tiempo); sin compartir, recibe datos diferidos | V22 |
| México | Sí (política general: todos los países salvo sancionados) | V21 |
| En Eslabón | Adaptador `IbkrPaper`: la pieza menos serverless (Gateway en Fargate en horario o EC2 chica). Solo si Kike abre y fondea | — |

### 2.3 Otros sandboxes

| Broker | Host | Requisitos | Límites | Datos | ¿Acepta MX? (cuenta real) | Veredicto |
|---|---|---|---|---|---|---|
| **Tradier** | `https://sandbox.tradier.com/v1` (token "Sandbox" en web.tradier.com) | Cuenta gratuita | 60 req/min | 15 min de retraso; sin streaming, greeks ni time & sales | **Contradictorio**: soporte pide ciudadano o residente de EE.UU.; un comunicado de 2021 habla de 75+ países | P2: respaldo de pruebas de órdenes con precios diferidos. V22 / MX NV |
| **tastytrade** | `https://api.cert.tastyworks.com`; streamer `wss://streamer.cert.tastyworks.com` | Usuario sandbox con su herramienta (cuenta fondeada simulada); OAuth2 aparte de producción | NV | **Ninguno** (`/market-data` da 502). Llenados sintéticos (market a 1 USD; límite < 3 USD se llena, ≥ 3 USD nunca). Se resetea cada 24 h | Probable (terceros lo listan; la página oficial manda a una lista aparte) | ✘ para validar lógica; solo sirve para la forma del código de órdenes. V22 / MX NV |
| **Webull OpenAPI** | Sandbox de paper (anunciado el 21-jul-2026), aprobación automática | Cuenta Webull **US** | NV | NV | Webull México existe vía Vifaru, pero **sin evidencia de OpenAPI para cuentas MX** | P2: preguntar. V22 parcial |
| Schwab Trader API | developer.schwab.com | Cuenta Schwab + app aprobada | NV | — | Mínimo ~25k (terceros) | ✘ |
| moomoo/Futu | OpenAPI con paper | Cuenta | — | — | **No** | ✘ |

**Conclusión:** para un residente en México sin fondear nada, **Alpaca paper es la única opción completa** (órdenes + datos + calendario). Tradier sandbox queda como segundo adaptador de prueba. IBKR solo tiene sentido como camino a dinero real (KRX/HKEX/BMV), y exige fondear.

---

## 3. Huecos: lo valioso que todavía no tenemos gratis

| Hueco | Por qué importa | Mejor opción gratis (verificada) | Si no alcanza: la de pago más barata |
|---|---|---|---|
| **Holdings históricos de ETFs** (universo point-in-time mecánico, revisión §3 y §17) | Sin esto, todo backtest H-IA tiene sesgo de selección | (1) **SEC N-PORT DERA** 2019q4-2026q3, trimestral y con 60 días de rezago, para iShares, SSGA, VanEck, First Trust y Global X (V22). (2) **Archivar diario desde ya** ETF-ISH/SSGA/VE (solo dan el día). (3) **Global X da ~4 meses por URL con fecha**: rellenar hoy (V22). Pre-2019: no hay gratis | Norgate Platinum (constituyentes históricos de índices; precio NV) o Sharadar (S&P 500 desde 1957; precio tras login) |
| Membresía de **QQQ / Nasdaq-100** | QQQ es UIT: **no presenta N-PORT**; Invesco prohíbe robots | Nada limpio. Proxy: SEC-SUB + anuncios de rebalanceo de Nasdaq (manual) | Norgate / Sharadar |
| **Deslistadas** (sesgo de supervivencia) | Alpaca e IBKR no dan historia de lo que dejó de cotizar | SEC-SUB conserva emisores deslistados (identidad, no precio); Massive Basic `active=false` (2 años, 5/min) | **EODHD Historian 19.99 USD/mes** (~60k deslistadas) |
| **Calendario de resultados ex ante** | B no opera a ciegas; PEAD/eventos | **AV-EARN** (gratis, 25/día; una llamada trae el calendario completo, guardar foto diaria) + **8-K 2.02** como verdad *ex post* (`acceptanceDateTime`) | Finnhub de pago / FMP (~22-29 USD, NV) |
| **Short interest** | Filtro de riesgo (débil para días-semanas) | **FINRA-SI** (CDN, quincenal, 1 año en línea + archivo desde 2014) y **FINRA-RSHO** diario. Términos del CDN NV | — |
| **Opciones** (put/call, IV, gamma al cierre para H-ID1) | Presión de cobertura al cierre (Baltussen et al.) | Alpaca indicative (desde feb-2024, trades con 15 min de retraso); Cboe put/call diario (NV) | **ThetaData Options Value 40 USD/mes** (6 años, 1 min; V22). Alpaca Plus 99 (OPRA) |
| **SIC BMV/BIVA** | Libro fiscal (10 % art. 129) y qué se puede operar desde MX | **BMV-SIC** Excel "Mercado Global" (V21, una petición). BIVA: sin lista pública verificada (NV). No incluye la columna de estatus | — (preguntar a la casa de bolsa) |
| **Calendarios de mercado** | Sesiones, medias jornadas, **23/5 desde el 6-dic-2026** | **exchange_calendars** (Apache-2.0; XNYS, XMEX, XTAI) + **Alpaca `/v2/calendar`** (1970-2029) + página de NYSE para validar (V22) | — |
| **FX para el libro fiscal** | ISR en pesos con FIX | **Banxico SIE** (token gratis; 80/min oportuna, 200/5 min histórica; V22). Serie SF43718 (FIX): NV, confirmar con el catálogo del SIE | — |
| **FRED / ALFRED** | Macro con vintages (point-in-time) | `api.stlouisfed.org/fred` con llave gratis; `realtime_start/end` para ALFRED. **El sitio estuvo en mantenimiento el 21 y el 22-oct: límites (120/min según terceros) y términos NV** | — |
| **Calendario de eventos macro** (FOMC, empleo, CPI) | Días sin operar de B | Páginas oficiales de la Fed y del BLS (carga manual anual; NV) | — |
| **Consenso y revisiones point-in-time** | Sorpresa de resultados | Ninguna gratis con histórico PIT: foto diaria propia de AV `EARNINGS_ESTIMATES` (25/día) | FMP/Finnhub (NV); point-in-time real solo institucional |
| **Titulares 2019-2026** | Taxonomía de eventos H-IA4 | ALP-NEWS si Basic lo incluye (**1 llamada lo resuelve**) | Massive Developer 79 (2016+) o add-on Benzinga 99 (2009+) |
| **Cortes de 10/20 días de Corea, pre-2026** | H-IA2 | Comunicados de KCS (manual); sin API | — (prensa como respaldo, NV) |
| **Historia mensual de Taiwán fuera de las 8 empresas IR** | Series `TW_REV_M` | 6-K en EDGAR de UMC/ASE (falta decidir el correo del User-Agent); permiso a TWSE para MOPS | FinMind (términos sin revisar) |
| **Tiempo real consolidado (SIP)** | B con algo más que SPY/QQQ | IEX gratis (sirve para SPY/QQQ) | Alpaca Algo Trader Plus 99; IBKR ~4.50-14.50 (requiere fondear) |
| **Precios de DRAM/NAND** | Capa de memoria | Lo que citan MU/Samsung en sus resultados (EDGAR) | TrendForce (prohíbe reutilizar) |

---

## 4. Las 10 llamadas de mayor valor por costo (orden sugerido)

Todo cuesta 0 USD. El orden sigue a REVISION-INDEPENDIENTE (decisiones 2, 7, 8 y 10) y a FUNCIONAL §7: primero lo que **se pierde si no se guarda hoy**, luego la rebanada 0, después el kill-test de B y H-IA1. Ya corre (no se repite): el archivador de Taiwán (TWSE-L, TPEX-O).

| # | Llamada | Para qué / rebanada | Por qué va en este lugar |
|---|---|---|---|
| 1 | **ETF-ISH + ETF-SSGA + ETF-VE** diario (SOXX, IGV, XSD, XLK, XLU, SMH) y **una pasada de ETF-GX** con fechas hacia atrás (AIQ, DTCR) | Universo PIT mecánico (revisión §3, §17) | Cada día sin archivar se pierde para siempre; la ventana de Global X se va borrando. Mismo patrón que Taiwán. Antes: Kike decide sobre la zona gris de BlackRock/SSGA (uso personal sí, "robots" no) |
| 2 | **NPORT-DERA** `2019q4…2026q3_nport.zip` (una vez) | Membresía histórica trimestral 2019-2026 de los mismos ETFs | Cierra el sesgo de retrospección para backtests 2019+ sin pagar |
| 3 | **ALP-BARS** `timeframe=1Day&adjustment=raw` para ~40 ETFs × 10 años + **ALP-CA** + **ALP-CAL** (y 1 llamada de prueba a **ALP-NEWS**) | Rebanada 0 (esqueleto diario + benchmark SPY) | Base de todo; la llamada a news decide si Benzinga es gratis |
| 4 | **TII-EOD** de los mismos ETFs | Rebanada 0: segunda fuente, validar ajustes (`splitFactor`, `divCash`) | Alpaca tiene errores reportados en ajustes; 500 símbolos/mes alcanzan |
| 5 | **BANXICO-SIE** FIX (SF43718, confirmar) desde 2010 | Benchmark SPY **neto de impuestos MX** y libro fiscal (F11) | La revisión pide benchmark neto desde la rebanada 0 |
| 6 | **SEC-TICK + OPENFIGI** (+ SEC-TICK-MF) | Security master (`entity_map` con vigencia) | Un ticker no es una empresa; liga ETF ↔ serie N-PORT |
| 7 | **ALP-BARS** `timeframe=1Min&feed=sip` SPY y QQQ 2016-2026 (~2,500 sesiones) | Rebanada 2: **kill-test de B** en backtest, sin capa en vivo | Si no da t ≥ 3 neto, B se archiva antes de construir nada en vivo |
| 8 | **SEC-6K-TSM** (CIK 1046179) + **TSMC-XLS** | **H-IA1** (~320 eventos con hora exacta) | La hipótesis H-IA con más poder estadístico (revisión §4) |
| 9 | **KFRENCH** (industrias 1926+) + ALP-BARS de SMH/SOXX | **H-IA5** (filtro de riesgo "Bubbles for Fama") | Segunda hipótesis según la revisión; es el interruptor de riesgo por tema desde el día 1 |
| 10 | **ALP-PAPER** (`/v2/account`, `/v2/orders`, `/v2/positions`, `/v2/account/activities`) | Rebanada 4 (paper de A) y adaptador `AlpacaPaper` | El tiempo de paper es lo único que no se comprime; gratis y sin fondear |

Después (rebanada 5): SEC-SUB/SEC-DOCS para Form 4 y 8-K, y SEC-BULK.

---

## 5. Documentación oficial (referencias `[dN]`)

- [d1] Alpaca Market Data: https://docs.alpaca.markets/docs/about-market-data-api · News: https://docs.alpaca.markets/docs/historical-news-data
- [d2] Tiingo: https://www.tiingo.com/documentation/end-of-day · https://www.tiingo.com/about/pricing
- [d3] Massive: https://massive.com/pricing · https://massive.com/docs/rest/stocks/news
- [d4] EODHD: https://eodhd.com/pricing
- [d5] Databento: https://databento.com/pricing · https://databento.com/docs/venues-and-datasets
- [d6] Alpha Vantage: https://www.alphavantage.co/documentation/ · https://www.alphavantage.co/premium/
- [d7] SEC EDGAR APIs: https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- [d8] SEC Accessing EDGAR Data: https://www.sec.gov/os/accessing-edgar-data
- [d9] EFTS FAQ: https://www.sec.gov/edgar/search/efts-faq.html
- [d10] Federal Register API: https://www.federalregister.gov/developers/documentation/api/v1
- [d11] GDELT: https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/ · https://www.gdeltproject.org/about.html
- [d12] OpenDART: https://opendart.fss.or.kr/intro/main.do
- [d13] X API pricing: https://docs.x.com/x-api/getting-started/pricing
- [d14] Algolia HN: https://hn.algolia.com/api
- [d15] Google Trends API: https://developers.google.com/search/blog/2025/07/trends-api
- [d16] TSMC monthly revenue: https://investor.tsmc.com/english/monthly-revenue
- [d17] TWSE OpenAPI: https://openapi.twse.com.tw/v1/swagger.json
- [d18] TPEx OpenAPI: https://www.tpex.org.tw/openapi/
- [d19] data.go.kr KCS: https://www.data.go.kr/catalog/15101641/openapi.json
- [d20] Samsung IR: https://www.samsung.com/global/ir/
- [d21] iShares SOXX: https://www.ishares.com/us/products/239705 · términos: https://www.blackrock.com/corporate/compliance/terms-and-conditions
- [d22] SSGA XSD: https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-semiconductor-etf-xsd · términos: https://www.ssga.com/us/en/footer/terms-and-conditions
- [d23] VanEck SMH: https://www.vaneck.com/us/en/investments/semiconductor-etf-smh/ · legal: https://www.vaneck.com/us/en/legal/
- [d24] Global X AIQ: https://www.globalxetfs.com/funds/aiq/
- [d25] First Trust GRID: https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=GRID · legal: https://www.ftportfolios.com/retail/legal.aspx
- [d26] Invesco QQQ y términos: https://www.invesco.com/us/en/resources/terms-of-use.html
- [d27] SEC N-PORT data sets: https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets (archivos en `/files/dera/data/form-n-port-data-sets/`)
- [d28] EIA Open Data: https://www.eia.gov/opendata/
- [d29] Census: https://www.census.gov/construction/c30/release.html · https://www.census.gov/data/developers/data-sets/international-trade.html
- [d30] PJM RPM y Data Miner 2: https://www.pjm.com/markets-and-operations/rpm
- [d31] ERCOT Public API: https://developer.ercot.com/applications/pubapi/user-guide/registration-and-authentication
- [d32] Banxico SIE API: https://www.banxico.org.mx/SieAPIRest/service/v1/
- [d33] FRED API: https://fred.stlouisfed.org/docs/api/fred/ (en mantenimiento el 21 y el 22-oct)
- [d34] FINRA short interest / Reg SHO: https://www.finra.org/finra-data/browse-catalog/equity-short-interest · https://developer.finra.org/
- [d35] Finnhub: https://finnhub.io/docs/api
- [d36] OpenFIGI: https://www.openfigi.com/api/documentation
- [d37] exchange_calendars: https://github.com/gerrymanoim/exchange_calendars · pandas_market_calendars: https://github.com/rsheftel/pandas_market_calendars
- [d38] Alpaca paper: https://docs.alpaca.markets/docs/paper-trading · Trading API: https://docs.alpaca.markets/reference
- [d39] BMV información de emisoras: https://www.bmv.com.mx/es/emisoras/informacion-de-emisoras
- [d40] IBKR: https://www.interactivebrokers.com/docs/tws-api/doc/pacing-limitations/introduction · https://www.interactivebrokers.com/docs/web-api/trading/usage-and-availability/pacing-limitations · https://ibkb.interactivebrokers.com/article/1719
- [d41] Tradier: https://docs.tradier.com/docs/getting-started · https://docs.tradier.com/docs/rate-limiting
- [d42] tastytrade sandbox: https://developer.tastytrade.com/docs/sandbox
- [d43] Webull OpenAPI: https://developer.webull.com/apis/docs/about-open-api

## 6. Incertidumbres y avisos

1. **Términos de holdings de ETFs:** BlackRock prohíbe "any robot, spider… to monitor or copy" pero permite descargar para uso personal; SSGA y First Trust solo permiten copia personal; Invesco prohíbe robots de forma explícita (por eso queda ✘). Archivar 1 vez al día para uso personal es **zona gris**: decide Kike (alternativa: pedir permiso por correo). Nada de esto se puede mandar a otros proveedores (F15).
2. **FRED/ALFRED NV** (mantenimiento dos días seguidos); **News en Alpaca Basic NV**; **México en Alpaca/Tradier/tastytrade para cuenta real NV**; monto mínimo de fondeo de IBKR para paper NV; serie SF43718 de Banxico NV; campos point-in-time de N-PORT NV (leer `nport_readme.pdf`).
3. **N-PORT:** solo se hace público el último mes de cada trimestre, con ~60 días de rezago; hay una propuesta de la SEC (IC-35962, feb-2026) que agregaría 15 días más. QQQ (UIT) no presenta N-PORT.
4. **Prompt injection:** en esta pasada no apareció texto dirigido a una IA. El resumidor marcó la página de BOTZ (globalxetfs.com), pero era un falso positivo: eran reglas del propio resumidor. Sigue vigente el antecedente de la página de DTCR (nota 12 §F.9): todo texto web es dato.
5. **Archivos de prueba:** la verificación de holdings dejó un archivo de muestra por emisor en `C:\Temp\etfprobe\` (fuera del repo). Se pueden borrar.
6. **23/5 desde el 6-dic-2026:** calendarios y definición de barra diaria van a cambiar; revisar exchange_calendars y Alpaca antes de esa fecha.
