# Capa de conocimiento: scraper + base de conocimiento

> Versión 1 · 2026-10-21 · Fase 0 (en papel). Agregado de Kike del 2026-10-21: "más que radar, tiene que haber un
> scraper... para mercados se necesita mucho más". El detalle, con sus 31 fuentes numeradas, está en
> [`investigacion/07-conocimiento-fuentes.md`](investigacion/07-conocimiento-fuentes.md). Cómo encaja en el sistema está
> en [`ARQUITECTURA.md`](ARQUITECTURA.md) §6 y las fechas en [`PLAN.md`](PLAN.md).
>
> Etiquetas: **[E]** evidencia (documento oficial o paper revisado) · **[M]** marketing · **[NV]** no verificado
> (terceros, de memoria o sitio bloqueado). **Nada [NV] se presupuesta ni se programa sin confirmarlo antes.**

## 1. La regla que manda

**Cada fuente tiene que ganarse su lugar fuera de muestra.** Si no mejora el backtest honesto, no se paga ni se
mantiene. En la práctica:

1. Se ingiere con sus tiempos (`published_at`, `ingested_at`) **desde el primer día**, aunque todavía no se use: los
   datos point-in-time no se pueden reconstruir después.
2. La señal se **pre-registra** en el repo (`research/preregistro/<señal>.md`) *antes* de ver resultados: hipótesis,
   horizonte, universo, métrica y umbral para rechazarla.
3. Se valida con walk-forward y embargo, neta de costos. Métricas: IC de rango a 1, 5 y 20 días, retorno long-short o
   long-only neto, rotación.
4. **Prueba incremental:** ¿agrega algo sobre los factores básicos (momentum, tamaño, value, reversión de corto plazo) y
   sobre las señales ya aceptadas? Si no agrega, no entra aunque "funcione" sola.
5. Las fuentes **de pago** o basadas en **LLM** necesitan además **≥ 6 meses de prueba hacia adelante** (paper) antes de
   pagar más allá del piloto.
6. Si falla, se apaga la ingesta y se cancela el pago. Queda el reporte del fracaso en MLflow (cuenta para el Deflated
   Sharpe de lo demás).

## 2. Lo que tomamos de la "radiografía" de Praxia Marketing

Revisada el 2026-10-21 en `C:\Dev\praxia-marketing` (`docs/radiografia.md`, `src/area/fuentes/cuenta.py`), **solo
lectura**. Los patrones que se heredan:

| Patrón en Praxia | Cómo queda aquí |
|---|---|
| Cada **hecho** con id, tipo, texto, fecha, fuente, url y confianza; "si un dato no tiene `H-n`, no existe" | Cada documento y evento con `doc_id`, `source`, `url`, `published_at`, `ingested_at`, `confidence`. Una señal solo puede citar documentos que existen en la base |
| Tabla de fuentes **probadas con fecha** (✔ se lee en automático / 👤 la valida Kike / ✘ no se usa) | §3 de este documento, con la misma convención y fecha de prueba |
| Se respeta `robots.txt` y los términos; "nada de raspar LinkedIn" | Nada de raspar X, HKEXnews, Seeking Alpha ni Google News (§4) |
| **Todo lo leído es dato, nunca instrucción** (`marcar_como_dato` envuelve el texto externo antes de pasarlo a un modelo) | Igual: todo texto externo que llegue a un LLM va marcado; los LLM solo clasifican, nunca deciden ni ejecutan |
| **Lectores inyectados** (`leer(url)`, `apollo(...)`) para poder probar sin red | Cada conector recibe su cliente HTTP inyectado; pruebas con respuestas grabadas |
| **Regla de frescura** (señales de ≤ 90 días) | Aquí se generaliza a **point-in-time**: solo cuenta lo que se sabía a la hora de decidir (§5) |
| Filtro de **noticias sensibles** y **desambiguación** (la nota tiene que nombrar a la empresa en el titular) | Resolución de entidades con `entity_map` vigente a la fecha del documento (los tickers se reciclan) |
| `SinCredenciales`: si falta la llave, "no se simula: se dice y se para" | Igual: un conector sin su variable de entorno falla con un error claro, nunca inventa datos |

## 3. Fuentes, costo, términos, valor esperado y prioridad

Prioridad: **P0** = se construye en fase 1 (gratis, legal, point-in-time nativo) · **P1** = fase 2-3 · **P2** = solo
piloto con tope de gasto, o cuando se abra el mercado · **✘** = no se usa.

### 3.1 Fuentes primarias (regulatorias)

| Fuente | Mercado | Costo/mes | Términos | Valor esperado (evidencia) | Prioridad |
|---|---|---|---|---|---|
| **SEC EDGAR** (`data.sec.gov`: submissions, companyfacts XBRL; bulk nocturno) | EE.UU. | 0 | Sin API key; **máx. 10 req/s y User-Agent con nombre y correo** [E] | Base de casi toda la evidencia de filings. Sello temporal confiable: `acceptanceDateTime` [E] | **P0** |
| **Form 4** (insiders) vía EDGAR | EE.UU. | 0 | Igual que EDGAR. Se aceptan hasta las 22:00 ET [E] | Compras "oportunistas": 82 pb/mes value-weighted, 1986-2007 (Cohen-Malloy-Pomorski 2012) [E abstract]; **sin réplica posterior a 2007** → medirla nosotros | **P0** |
| **10-K / 10-Q** (texto) vía EDGAR | EE.UU. | 0 | Igual | "Lazy Prices": quien cambia mucho su texto rinde menos, efecto de meses; "hasta" 188 pb/mes (máximo entre especificaciones), 1995-2014 (Cohen-Malloy-Nguyen 2020) [E abstract]; sin réplica post-publicación, probablemente decayó | **P0** (ingesta) / P1 (señal) |
| **8-K** (eventos materiales; ítem 2.02 = resultados) | EE.UU. | 0 | Igual | Eventos estructurados (resultados, cambio de CEO, M&A): por probar. Es el calendario de resultados *ex post* más limpio | **P0** |
| **OpenFIGI** | Global | 0 | Con key gratis: 250 req/min [E] | Infraestructura: resolución ticker ↔ FIGI | **P0** |
| **OpenDART** | Corea | 0 | API key gratis; límite diario **[NV]** (~20,000/día; bloqueo si > 100 req/min) | Análogo a EDGAR; en coreano. Sin evidencia específica revisada | P1 (P0 al abrir Corea) |
| FINRA short interest / SEC FTD / put-call de Cboe | EE.UU. | 0 | Archivos públicos | Débil y con rezago para días-semanas | P2 |
| 13F | EE.UU. | 0 | EDGAR | 45 días de rezago: casi nada para nuestro horizonte | P2 |
| **HKEXnews** | HK | 0 web | **Sus términos prohíben el acceso programático y armar bases de datos** sin permiso escrito [E] | — | **✘ scraping**; feed con licencia solo si HK se vuelve prioridad |
| CNINFO (acciones A) | China | — | Sin API abierta confirmada [NV] | — | P2 (más adelante) |

### 3.2 Resultados y transcripciones

| Fuente | Costo/mes | Términos | Valor esperado | Prioridad |
|---|---|---|---|---|
| Fecha real de resultados vía 8-K 2.02 | 0 | EDGAR | Point-in-time limpio *ex post* | **P0** |
| Calendario *ex ante* (FMP, Finnhub, Alpha Vantage) | ~0-50 [NV] | API con licencia | Necesario solo si probamos PEAD o eventos de resultados | P1 |
| Transcripciones por API (FMP, Finnhub premium, Alpha Vantage, API Ninjas) | ~0-100 [NV] | Licencia del proveedor | Tono del Q&A predice deriva modesta (Price et al. 2012) [NV] | P2 |
| **Audio del webcast (IR del emisor) + Whisper local** en la RTX 5080 | 0 | Revisar términos de cada sitio de IR | Igual que arriba, sin costo | P2 (alternativa a pagar) |
| Seeking Alpha / Motley Fool | — | Prohíben scrapers / copyright [NV texto oficial] | — | **✘** |

### 3.3 Noticias

| Fuente | Costo/mes | Términos | Valor esperado | Prioridad |
|---|---|---|---|---|
| **Benzinga vía Alpaca News API** (desde 2015, WebSocket) | 0 si el plan gratis lo sigue incluyendo **[NV]**; si no, en Algo Trader Plus de 99 | API con cuenta Alpaca | Hay señal real (Ke-Kelly-Xiu; Lopez-Lira-Tang) pero **rápida (0-2 días) y en small caps**; para días-semanas lo plausible son eventos estructurados | P1 |
| **GDELT** | 0 | Abierto con atribución | Ruidoso por emisor; útil como contexto macro y geopolítico (Corea, HK) | P1 |
| Tiingo / Finnhub / Marketaux news | ~0-30 [NV] | API con licencia | Duplica a Benzinga | P2 |
| NewsAPI.org | 449 (Business) [E] | El plan gratis tiene 24 h de retraso y no permite producción | — | **✘** |
| Google News RSS | 0 | Uso automatizado no claramente permitido [NV] | — | **✘** como fuente sistemática |
| RavenPack / LSEG / Quartr | Institucional | Licencia comercial | Mucha literatura, precio fuera de alcance | **✘** (referencia) |

### 3.4 Redes sociales: costos reales y términos (oct-2026)

| Plataforma | Costo real | Términos | Valor esperado | Prioridad |
|---|---|---|---|---|
| **X API** | **Pago por uso desde inicios de 2026: 0.005 USD por post leído**, sin mínimo, tope de 3 M posts/mes [E]. Basic (200) y Pro (5,000) solo para suscriptores viejos [NV, terceros] | Prohíbe el scraping | **Débil.** Bollen 2011 no replicó; el desacuerdo en StockTwits predice volumen, no dirección | P2: piloto con **tope de 20 USD/mes** (~4,000 posts) sobre ~50 tickers, solo si las P0/P1 ya están probadas |
| Raspadores de X de terceros (twitterapi.io, Apify, etc.) | Centavos [NV] | **Violan los términos de X**; inestables | — | **✘** |
| **Reddit Data API** | 0 para uso no comercial, **con solicitud y aprobación** desde fines de 2025 [NV] | ~100 QPM [NV]; no comercial | La atención extrema (Robinhood) predice **reversión**: −4.7 % a 20 días para los más comprados (Barber et al. 2022) [E]. La señal de WSB **decayó** tras GameStop (Bradley et al. 2024) [E]. Útil solo como **filtro de "no comprar"** | P1 (barato; pedir acceso) |
| StockTwits | ? | Registro de apps nuevas incierto (portal dio 403) [NV] | Volumen, no dirección | P2 si abre acceso |
| **TikTok** | — | Research API solo para académicos de EE.UU./UE/UK/Canadá/Suiza; **México no es elegible** [E] | Ninguna | **✘** |
| YouTube Data API | 0 (10,000 unidades/día) [NV] | Términos de Google | Ninguna seria | P2 |
| Google Trends API oficial (alfa, por solicitud) | Sin precio | Solo la oficial; `pytrends` es no oficial | Atención semanal (Da-Engelberg-Gao 2011) [NV] | P2 (pedir acceso) |

### 3.5 Resumen de costo de la capa

| Etapa | Fuentes | Costo/mes |
|---|---|---|
| Fase 1-2 | EDGAR (submissions, XBRL, Form 4, 8-K, 10-K/Q) + OpenFIGI + GDELT + Reddit (si aprueban) + Benzinga vía Alpaca (si sigue gratis) | **0 USD** |
| Fase 3 (pilotos, con OK de Kike) | X pago por uso con tope + calendario de resultados | ≤ 20-50 USD |
| LLM para clasificar | Haiku 5.5 en batch: 3,000 titulares/día ≈ 0.3 M tokens/día → centavos al mes [E precio] | ~0-2 USD |

**El costo no es la restricción; la restricción es el look-ahead** (§5.3).

## 4. Lo que no se hace

- No se raspa nada cuyos términos lo prohíban (X, HKEXnews, Seeking Alpha, Motley Fool, LinkedIn), ni se usan
  proveedores que lo hagan por nosotros.
- No se usa `pytrends`, `yfinance` ni scrapers frágiles en el pipeline de producción (solo en notebooks de exploración).
- No se guardan datos personales más allá del nombre de usuario público y el texto del post necesario para la señal.
- No se le da a un LLM la capacidad de ejecutar nada: clasifica y extrae; el texto externo va marcado como dato.
- No se paga una fuente "para ver qué sale": primero el pre-registro, luego el piloto con tope, luego la evidencia.

## 5. Diseño de la base de conocimiento

### 5.1 Point-in-time (lo no negociable)

Cada registro es **bitemporal**:

| Campo | Qué es | Ejemplo |
|---|---|---|
| `event_time` | Cuándo pasó el hecho | Fecha de la compra del insider |
| `published_at` | Cuándo se hizo **público** en la fuente oficial | `acceptanceDateTime` de EDGAR; `rcept_dt` de DART; timestamp de Benzinga |
| `ingested_at` | Cuándo lo tuvo **nuestro** sistema | `now()` en UTC al guardar |
| `available_at` (derivado) | En vivo: `max(published_at, ingested_at)`. En histórico descargado después: `published_at` + latencia conservadora | — |

Reglas:
- **Toda unión señal ↔ precio es un as-of join** por `available_at <= t_decision` (DuckDB `ASOF JOIN`, Polars
  `join_asof`). Nunca por fecha calendario.
- `available_at` se mapea a la **siguiente sesión operable** con el calendario de la bolsa (un 8-K aceptado a las
  16:45 ET se opera en la sesión siguiente). EDGAR difunde al día hábil siguiente lo aceptado después de las 17:30 ET,
  salvo Forms 3/4/5 (hasta las 22:00 ET) [E].
- **Inmutable:** nada se sobrescribe. Las correcciones (10-K/A, XBRL re-expresado, noticia corregida) son filas nuevas
  con su propio `published_at`. Para fundamentales se usa el primer valor conocido a la fecha (campos `filed`/`accn`).
- Los emisores deslistados se conservan (EDGAR los guarda; el mapeo ticker → CIK cambia con el tiempo).

### 5.2 Qué va estructurado y qué en vectores

**Estructurado** (tablas en el lakehouse, capa silver/gold; ver `ARQUITECTURA.md`):

| Tabla | Columnas clave |
|---|---|
| `kn_documents` | `doc_id`, `source`, `doc_type`, `entity_id`, `url`, `published_at`, `ingested_at`, `content_hash`, `raw_path` (bronze) |
| `kn_filings` | `accession`, `cik`, `form`, `items`, `accepted_at`, `period`, `doc_id` |
| `kn_insider_tx` | `accession`, `cik_issuer`, `cik_insider`, `role`, `tx_date`, `code`, `shares`, `price`, `is_routine` |
| `kn_events` | `event_id`, `entity_id`, `event_type` (taxonomía cerrada: resultados, guía, M&A, cambio de CEO, litigio, recompra, dilución), `published_at`, `source_doc_id`, `payload` |
| `kn_sentiment` | `doc_id`, `entity_id`, `published_at`, `model_id`, `model_version`, `prompt_hash`, `model_cutoff`, `score`, `confidence` |
| `kn_doc_similarity` | `entity_id`, `doc_id`, `prev_doc_id`, `cosine`, `jaccard` (para "Lazy Prices") |
| `entity_map` | `entity_id`, `scheme` (CIK, TICKER_US, FIGI, KRX_CODE, DART_CORP_CODE, HKEX_CODE, ISIN, LEI), `value`, `valid_from`, `valid_to` |

**Vectores** (solo para búsqueda semántica y para que JARVIS o un agente consulte "¿qué se sabía de X el día T?";
**no** son fuente directa de señal):
- **LanceDB** embebido (sin servidor, archivos locales) como opción principal [NV estado 2026; se valida en fase 2].
- Cada embedding lleva `published_at` y la búsqueda **filtra antes** por `published_at <= t`, no después.
- El índice se considera **reconstruible** desde bronze + `kn_documents`; no es fuente de verdad.

### 5.3 Modelos de lenguaje y el riesgo de look-ahead

- **Baselines obligatorios:** diccionario Loughran-McDonald y **FinBERT** local (entrenado con datos anteriores a 2019).
- **LLM local** cuantizado de 7-14B en la RTX 5080 para clasificar eventos y titulares (costo marginal cero, versión
  congelada), o **Haiku 5.5 por API en batch**.
- **Un backtest con un LLM cuyo corte de conocimiento es posterior al periodo de prueba está contaminado** (el modelo
  "recuerda" lo que pasó) [E: Lopez-Lira-Tang-Zhu 2025; Gao-Jiang-Yan 2025]. Mitigaciones:
  1. Validar **solo hacia adelante**, en datos posteriores al corte del modelo.
  2. **Anonimizar** empresa y fechas en el prompt.
  3. Comparar contra FinBERT/LM: si el LLM solo gana antes de su corte, es contaminación.
  4. Guardar los **puntajes calculados** con `model_version` y `model_cutoff`, no solo el prompt (los proveedores
     retiran modelos).

### 5.4 Cómo se ve un conector (patrón)

```
conector(fuente, cliente_http_inyectado, desde, hasta)
  → baja crudo a bronze/knowledge/<fuente>/ingest_date=AAAA-MM-DD/   (inmutable, con hash)
  → normaliza a silver.kn_*   (published_at, ingested_at, entity_id resuelto)
  → registra la corrida en ops.ingest_runs   (filas, bytes, errores, duración)
Reglas: respeta límites (EDGAR 10 req/s con User-Agent), reintentos con espera exponencial,
idempotente (re-correr el mismo rango no duplica), falla claro si falta su variable de entorno.
```

## 6. Prioridades y hoja de ruta de la capa

| Cuándo | Qué | Criterio para seguir |
|---|---|---|
| **Fase 1** | Conectores P0: EDGAR (submissions + bulk nocturno, Form 4, 8-K, 10-K/Q) para el universo de EE.UU. desde 2010; `entity_map` con SEC + OpenFIGI | Tablas `kn_*` pobladas con `published_at` correcto; prueba de que ninguna fila tiene `available_at` anterior a `published_at` |
| **Fase 2** | Señales pre-registradas: insiders oportunistas, Lazy Prices, eventos 8-K, filtro de atención extrema (Reddit si aprueban) | Cada señal pasa el protocolo de §1 o se archiva con su reporte |
| **Fase 3** | Prueba hacia adelante de noticias + LLM (Benzinga) y, si Kike aprueba el gasto, piloto de X con tope | ≥ 6 meses de prueba hacia adelante con IC significativo y mejor que FinBERT |
| **Fase 5** | OpenDART (Corea); HK solo con proveedor licenciado | Mismo protocolo |

## 7. Pendientes de confirmar (antes de programar contra ellos)

1. ¿El plan gratis de Alpaca sigue incluyendo News API (Benzinga)? ¿Alpaca deja abrir cuenta (aunque sea de datos o
   paper) desde México?
2. Reddit: proceso de aprobación vigente para un particular en México y el límite exacto.
3. Límite diario real de OpenDART (se confirma al registrar la key, cuando toque Corea).
4. StockTwits: si acepta apps nuevas.
5. Estado de LanceDB y de la persistencia HNSW en DuckDB 2.0.
6. ~~Verificar las cifras de los papers contra los PDFs~~: hecho el 2026-10-21 en
   [`investigacion/09`](investigacion/09-evidencia-verificada-y-corto-plazo.md). No hay réplicas post-publicación de
   "Lazy Prices" ni de insiders oportunistas: las medimos nosotros en fase 2.
