# 10 — Fuentes y evidencia para la tesis H-IA (cadena de la IA)

> Versión 1 · 2026-10-21 · Fase 0 (en papel). Pedido de Kike: un mapa claro y ordenado de fuentes, con su costo y su
> señal, para probar **H-IA** (ver [`FUNCIONAL.md`](../FUNCIONAL.md) §6.4). No repite lo de
> [`CONOCIMIENTO.md`](../CONOCIMIENTO.md), [`07`](07-conocimiento-fuentes.md) ni [`09`](09-evidencia-verificada-y-corto-plazo.md):
> lo profundiza para la cadena de la IA.
>
> Etiquetas: **[E]** evidencia (doc oficial, respuesta de la API oficial, o cifra leída en abstract/PDF) · **[M]**
> marketing (página comercial) · **[NV]** no verificado (terceros, de memoria, inferencia o sitio que dio 403).
> Todas las fuentes se consultaron el **2026-10-21**. No se crearon cuentas, no se usaron llaves, no se raspó nada.

## 0. Resumen ejecutivo

1. **La literatura sí respalda el mecanismo, pero no donde Kike lo quiere buscar.** La información se difunde despacio
   por la cadena cliente→proveedor (Cohen-Frazzini 2008: >150 pb/mes) [93], pero el efecto **es mensual**, se cayó a la
   mitad después de 2005 (0.62 %/mes, no significativo ponderado por valor) [98] y **baja con la cobertura de analistas**
   (Menzly-Ozbas 2010) [102]. NVDA, TSM, ASML y MU están entre las acciones más cubiertas del mundo. Donde hay más
   espacio: **nombres chicos o poco cubiertos de la cadena**, **ventanas alrededor de eventos con fecha** y **datos
   estructurados que salen antes que el consenso**.
2. **Lo más valioso y barato no son los titulares, son las series de la cadena con fecha de publicación conocida:**
   ventas mensuales de TSMC (6-K en EDGAR con hora exacta) [58], exportaciones de chips de Corea a los 10 y 20 días [68],
   guía preliminar de Samsung [54], reglas BIS en el Federal Register [83] y capex de hiperescaladores en XBRL [78-82].
   Todo cuesta **0 USD**.
3. **Titulares con histórico 2019-2026:** la única opción documentada a 0 USD es **Benzinga vía Alpaca** (desde 2015,
   con `created_at` y `updated_at`) [1][3]. Que el plan gratis la incluya se **infiere** de la doc (15 min de retraso sin
   tiempo real), pero no lo dice ninguna página de precios: hay que confirmarlo con una llamada. El plan B serio es
   **Massive Developer (79 USD/mes, noticias desde jun-2016 con sentiment por ticker)** [9][10], o su add-on Benzinga
   (99 USD/mes, desde 2009) [11].
4. **Descartadas para histórico:** Tiingo (3 meses en planes individuales) [13], Finnhub gratis (1 año) [15], Alpha
   Vantage `NEWS_SENTIMENT` (ya es premium y no dice desde cuándo) [24], Marketaux (no documenta su histórico) [22].
5. **GDELT no tiene temas de semiconductores ni de IA** en su taxonomía de 59,315 temas [27]. Sirve solo si se filtra
   por organización (Nvidia, TSMC, SK hynix…) y con mucho cuidado con el costo de BigQuery [29][30].
6. **El hueco académico es real:** no hay estudios serios de eventos sobre las reglas BIS de 2022-2023, el capex de
   hiperescaladores o DeepSeek. H-IA se tiene que probar con datos propios; eso también es una oportunidad.
7. **"Bubbles for Fama" aplica directo:** una industria que sube >100 % en 2 años (neto de mercado) tiene **53 %** de
   probabilidad de caer 40 % en los 2 años siguientes; pero en promedio el pico llega **6 meses después y +30 %** más
   arriba [108]. Es un filtro de riesgo, no una señal de días.

---

## A. Fuentes de titulares y noticias (con histórico y timestamp)

Lo que importa para H-REG/H-IA: **(a)** profundidad 2019-2026 para comparar regímenes, **(b)** un timestamp de
publicación confiable (point-in-time), **(c)** tickers etiquetados, **(d)** costo y términos para uso personal.

### A.1 Tabla comparativa de APIs de noticias

| Fuente | Costo/mes más barato con histórico | Histórico | Timestamps | Tickers | Sentiment | Límites | Etiqueta |
|---|---|---|---|---|---|---|---|
| **Benzinga vía Alpaca** `/v1beta1/news` | **0** (Basic, inferido) / 99 (Algo Trader Plus) | **2015+**, solo Benzinga, ~130 notas/día | `created_at`, `updated_at` (RFC-3339) | `symbols[]` | No | 200 req/min (Basic), 50 notas por página | [E] doc [1][3][5]; [NV] que Basic incluya news |
| **Massive (ex-Polygon)** `/v2/reference/news` | 29 Starter (5 años) / **79 Developer** (10 años) | Desde **2016-06-22**; varios publishers | `published_utc` | `tickers[]` | **Sí**: `insights[]` con `sentiment` y `sentiment_reasoning` por ticker | Basic gratis: 5 req/min, 2 años; se actualiza cada hora | [E] [9][10] |
| **Massive add-on Benzinga** `/benzinga/v2/news` | **99** por dataset | Desde **2009-04-27**, tiempo real | `published`, `last_updated` | `tickers[]`, `channels[]` | No | — | [E] [11]; [NV] si exige plan base |
| **EODHD** `/api/news` | **19.99** (Historian) | Gratis: 1 año; pago: "full history" sin año | `date` | `symbols[]` | **Sí** por nota (`polarity`, `pos/neg/neu`) y diario (`/api/sentiments`) | Gratis 20 llamadas/día; cada request cuesta 5+5 por ticker | [E] [17][18]; [NV] año de inicio |
| **FMP** news | 29 Starter (5 años) / 69 Premium (30 años) | [NV] profundidad real de noticias | `publishedDate` [NV] | Sí | No | [NV] | [NV] (sitio dio 403) [19][20] |
| **Tiingo** News | 30 (Power) | **Solo 3 meses** (Enterprise: 1995+) | `publishedDate` + **`crawlDate`** | Sí (algorítmico) | No | 10k/hora | [E] [12][13][14] |
| **Finnhub** `/company-news` | Gratis | **1 año** (solo Norteamérica) | `datetime` (unix) | `related` | No | ~60/min [NV] | [E] [15]; precios [NV] [16] |
| **Marketaux** | 29 | **No documentado** | `published_at` | `entities[]` | Sí, por entidad | Gratis: 100 req/día × 3 notas | [E] [21][22][23] |
| **Alpha Vantage** `NEWS_SENTIMENT` | 49.99 | "Histórico" sin fecha de inicio; ejemplo usa 2022 | `time_published` | Sí | Sí | **Ya es premium** | [E] [24][25] |

**Lectura:**
- **Alpaca/Benzinga es la base** si se confirma gratis. Prueba de una sola llamada con la llave paper que Kike ya tiene:
  `symbols=NVDA&start=2019-01-01&end=2019-01-31`. Si devuelve 403, el plan gratis no incluye news.
- **Ojo point-in-time en Alpaca:** el `sort` es por `updated_at` y el `content` que se baja hoy es la **última versión**
  de la nota. Para histórico se usa `created_at` como "cuándo se supo" y **solo el titular** (el cuerpo pudo editarse).
  Desde el día que se encienda el conector en vivo se guarda cada versión. El feed en vivo **no trae comunicados de
  prensa**, solo notas de la redacción de Benzinga [8] [NV, foro].
- **El sentiment de proveedores (Massive, EODHD) no es point-in-time:** lo más probable es que se haya calculado
  después sobre notas viejas [NV, inferencia]. Se guarda como etiqueta "calculada hoy" y se compara contra nuestro
  FinBERT/LLM, nunca como verdad histórica.
- **Tiingo `crawlDate`** es un buen diseño (detecta notas rellenadas después), pero sin histórico no sirve para H-REG.

### A.2 GDELT 2.0 (gratis, global)

- **Cobertura:** Events, Mentions y GKG 2.0 desde el **19-feb-2015**, actualización cada 15 min, 65 idiomas
  traducidos [26] [E]. Índice de archivos: `data.gdeltproject.org/gdeltv2/masterfilelist.txt` [26] [E].
- **Temas:** la tabla oficial de temas del GKG (59,315 renglones) **no tiene semiconductores, chips, IA ni machine
  learning** [27] [E]. Lo más cercano: `WB_133_INFORMATION_AND_COMMUNICATION_TECHNOLOGIES`, `WB_676_CLOUD_COMPUTING`,
  `TECH_AUTOMATION`, `TECH_BIGDATA`, `TECH_SUPERCOMPUTING`, `SOC_TECHNOLOGYSECTOR`, `ECON_STOCKMARKET`,
  `ECON_TRADE_DISPUTE` [27][28] [E].
- **Cómo filtrar para H-IA:** por `V2Organizations` / `AllNames` (Nvidia, Taiwan Semiconductor, SK Hynix, Samsung
  Electronics, ASML, Micron…) combinado con `ECON_TRADE_DISPUTE` o `TECH_*`. Los temas solos no sirven.
- **Acceso:**
  - **DOC 2.0 API:** gratis, 3 meses por defecto, con fechas explícitas llega hasta **1-ene-2017**, máx. 250
    resultados por consulta [31] [E]. Útil para conteos diarios de atención ("timeline") por palabra clave.
  - **BigQuery:** tablas `_partitioned` por día; filtrar **siempre** por `_PARTITIONTIME` [29] [E]. El sandbox da
    **1 TiB/mes de consultas sin tarjeta** y las tablas propias caducan a los 60 días [30] [E]. Una consulta sin filtro de
    fecha al GKG se acaba el TiB de golpe (el blog de GDELT reporta 6.4 TB en una consulta) [29]. Precio por TiB
    adicional [NV].
- **Términos:** uso "unlimited and unrestricted", incluso comercial, **citando a GDELT con enlace** [32] [E].
- **Evidencia:** predicción de retornos **de mercado** con tono de GDELT (Freire et al., 520 M notas, 14 países [33];
  BBVA Research para China [34]) [NV, solo resúmenes]. Para acciones individuales es débil y ruidosa.
- **Problemas:** duplicados por sindicación (cada mención cuenta), errores de entidades ("Apple" la fruta), tono de
  léxico genérico.
- **Veredicto:** **P1** como **índice de atención** a la cadena (conteo diario de notas por organización/tema, en todo el
  mundo, incluida Asia), no como señal de dirección.

### A.3 Comunicados de prensa oficiales

| Fuente | Qué ofrece | Términos | Veredicto |
|---|---|---|---|
| **EDGAR 8-K** (emisores de EE.UU.) | Resultados = ítem **2.02 + EX-99.1** (NVDA lo hace así: 8-K del 2024-05-22 con 2.02, 8.01, 9.01 y `q1fy25pr.htm`) [40] [E]. Comunicados "materiales" en 7.01 (Reg FD) u 8.01; ejemplo: MU 8-K 8.01 sobre HBM (2025-06-12) [41] [E]. La mayoría de los comunicados de producto **no** llegan a 8-K | Gratis; 10 req/s con User-Agent [38] [E] | **P0** |
| **EDGAR 6-K** (emisores extranjeros) | **TSM, ASML y ahora SK hynix (SKHY)** presentan 6-K y 20-F, no 8-K [42][43][44] [E]. SK hynix sacó F-1 el 2026-06-24 y 8-A12B el 2026-07-09 [44] [E]. El 6-K da `acceptanceDateTime` exacto | Igual | **P0** |
| **EDGAR full-text search** (`efts.sec.gov/LATEST/search-index`) | Todo desde **2001**, incluidos anexos. "HBM" en 8-K 2023-2026: 127 resultados [39][41] [E] | Igual; no crawlers masivos | **P0** (exploración y para construir la taxonomía) |
| **PR Newswire** RSS | Feeds por industria (Business Technology, etc.), no por empresa [35] [E] | "Personal, noncommercial use"; **prohíbe robots/spiders, minar contenido y entrenar ML/IA** [36] [E] | **P2**: leer en lector personal sí; procesarlo en automático es zona gris → no |
| **GlobeNewswire** | Feeds por industria y tema [37] [NV, tercero] | No se pudieron leer (403) | **P2** pendiente de términos |
| **Business Wire** | Sin RSS público confirmado [NV] | No se pudieron leer (403) | ✘ por ahora |

**Conclusión:** la fuente gratis y point-in-time de comunicados **es EDGAR** (8-K y 6-K). Para comunicados no
materiales (lanzamientos, alianzas) queda Benzinga/Massive, que los recoge como nota.

### A.4 Proxies de "ola de IA" (opcional)

- **Hacker News:** API de Firebase sin límite de llamadas, licencia MIT, sin búsqueda [45] [E]; **Algolia HN Search**
  con filtro por fecha (`numericFilters=created_at_i`), 10,000 req/hora [46] [E]. Conteo diario de historias con
  "LLM"/"GPU"/"Nvidia" es directo.
- **arXiv:** 1 request cada 3 s, metadatos CC0 [47] [E]; para conteos diarios de cs.AI/cs.LG conviene OAI-PMH o el
  dump masivo [48] [E].
- **Veredicto:** P2. Sirven como variable de **régimen/atención** (¿está "caliente" la narrativa?), no para días.

### A.5 Corea (Samsung, SK hynix)

| Fuente | Qué ofrece | Términos | Etiqueta |
|---|---|---|---|
| **OpenDART** | Reportes originales en XML, financieros masivos; campo `rcept_dt` (fecha de recepción) para point-in-time | Gratis; tope de llamadas publicado; copyright del FSS; ~20,000/día [NV] | [E] [49][50] |
| **DART English** | Divulgaciones en inglés **voluntarias y sin efecto legal**; sin RSS | — | [E] [51] |
| **Samsung guía preliminar** | Sale ~1 semana después del cierre del trimestre. 3T26: publicada 8-oct-2026, ventas ~195 billones de wones, utilidad operativa ~107.4 billones (K-IFRS, sin auditar) | Divulgación pública | [E] [54] |
| **SK hynix** | **No** publica guía preliminar separada; 6-K del 14-oct-2026 anuncia la llamada del 3T26 para el 28-oct-2026, 9:00 de Seúl | — | [E] [55] |
| **Yonhap inglés** RSS | `en.yna.co.kr/RSS/news.xml` | Términos no encontrados | [NV] [52] |
| **Korea Herald** RSS | `koreaherald.com/rss/kh_Business`, etc. | "All Rights Reserved"; términos no leídos | [E] feeds / [NV] términos [53] |

**Veredicto:** la guía preliminar de Samsung es un **evento P0** (fecha limpia, gran sorpresa potencial para memoria).
Los RSS coreanos quedan en P2 hasta leer sus términos. Para SK hynix, ahora que cotiza en EE.UU., EDGAR 6-K es la vía
más limpia.

---

## B. Datos estructurados de la cadena de IA (no son titulares, pero explican la demanda)

### B.1 Tabla de series

| Serie | Fuente oficial | Costo | Publicación (para point-in-time) | Histórico | Etiqueta |
|---|---|---|---|---|---|
| **Ventas mensuales TSMC** | investor.tsmc.com (Excel) + **6-K en EDGAR** | 0 | Antes del día 10 del mes siguiente; sep-2026 salió el **8-oct** y su 6-K quedó **aceptado 2026-10-08 06:12:39 ET** (antes de la apertura de EE.UU.) | **1999-2026** en el Excel | [E] [56][57][58] |
| **Ventas mensuales de listadas en Taiwán** (UMC, ASE, Hon Hai, Quanta, Wiwynn, Accton, Delta…) | TWSE OpenAPI `t187ap05_L` (listadas; sin llave) y TPEx `mopsfin_t187ap05_O` (OTC). *Corrección 2026-10-21: `t187ap05_P` es de públicas NO listadas; ver `scripts/archivar/README.md`* | 0 | Regla: antes del día 10 (si es inhábil, siguiente hábil) | **Solo la foto actual**: el histórico hay que guardarlo a diario o sacarlo del IR de cada empresa | [E] API [59][60][61]; regla [E indirecta] [62]; por empresa [NV] |
| **Exportaciones de Corea, cortes de 10 y 20 días** | Korea Customs Service (comunicado) | 0 | ~día 11 y ~día 21. Ej.: 1-20 sep-2026 publicado el 21-sep: exportaciones +78.3 %, semis +259.4 %, 47.8 % del total | Comunicados; **no hay API** para estos cortes [NV] | [E indirecta] [68][70] |
| **Exportaciones de Corea, mes** | MOTIR (antes MOTIE); data.go.kr (KCS, XML, sin restricción de uso) | 0 | **Día 1** del mes siguiente (sep-2026: 1-oct, 120.9 mil millones USD, chips 60.3 mil millones); la API mensual se revisa ~día 15 | Varios años (API) | [E] API [65][66]; fechas [E indirecta] [69][71] |
| **Ventas globales de semis** | SIA (comunicado mensual, compila WSTS) | 0 | ~día 5 del mes M+2 (agosto-2026 salió el 5-oct): rezago ~35 días | WSTS Historical Billings gratis, 40 años, con meses de retraso | [E parcial] [72][73][74] |
| **DRAM/NAND spot** | DRAMeXchange (TrendForce) | Ver gratis; **reutilizar prohibido** | Diario ~18:10 GMT+8 | Solo de pago | [E] [75][76] |
| **Capex de hiperescaladores** | `data.sec.gov/api/xbrl/companyconcept` | 0 | Con el 10-Q/10-K (campo `filed`), **después** del 8-K de resultados | 2008+ | [E] [77-82] |
| **Reglas BIS** | Federal Register API (sin llave) | 0 | `publication_date` suele ser **posterior** a `effective_on` | 1994+ | [E] [83] |
| **Clientes >10 %** | XBRL `ConcentrationRiskPercentage1` + texto del 10-K | 0 | Con el 10-K | Variable | [E norma] [86] |
| **Consenso y revisiones** | Alpha Vantage `EARNINGS_ESTIMATES`, FMP, Finnhub, EODHD | 0-70 | Diario | Dudoso que sea point-in-time | [E] AV [24]; resto [M]/[NV] [91][92] |

### B.2 Notas por serie

**TSMC mensual.** Es la mejor serie de la lista: 27 años de historia, fecha exacta vía 6-K y es el termómetro directo
de la demanda de cómputo (CoWoS, nodos avanzados). Último dato: sep-2026, 511,857 millones de NT$, +54.6 % anual [56]
[E]. Hora de publicación en Taiwán [NV]; se usa el `acceptanceDateTime` del 6-K como cota de "disponible a más tardar".
**Quiebre de serie conocido:** Wiwynn excluye desde abr-2026 la memoria que compra como agente [64] [E] → toda serie de
la cadena necesita una columna de "nota de quiebre".

**Corea.** Muy citada como "canario" de la memoria en prensa, pero **no encontré paper ni documento de banco central**
que lo pruebe [NV]. Hay que ajustar por días hábiles (Chuseok, Año Nuevo lunar): usar promedio por día hábil.
Los cortes de 10/20 días salen en comunicado (sin API): se capturan a mano o desde la página del comunicado cada día
11 y 21, y se guarda la fecha. El ministerio ahora firma como **MOTIR** [71].

**WSTS/SIA.** Rezago de ~35 días: para el horizonte de días es contexto, no señal. Suscripción WSTS: miles de USD/año
[73] → ✘.

**DRAM/NAND.** Los términos de TrendForce prohíben crawlers y redistribución; el uso permitido es personal y no
comercial [76] [E]. **No se raspa.** Alternativas: lo que citan Micron/Samsung en resultados, o lectura manual
ocasional. Queda fuera del pipeline.

**Capex XBRL.** Etiquetas confirmadas llamando a la API [E]:

| Empresa | CIK | Tag |
|---|---|---|
| MSFT | 0000789019 | `PaymentsToAcquirePropertyPlantAndEquipment` |
| GOOGL | 0001652044 | `PaymentsToAcquirePropertyPlantAndEquipment` |
| META | 0001326801 | `PaymentsToAcquirePropertyPlantAndEquipment` |
| AMZN | 0001018724 | **`PaymentsToAcquireProductiveAssets`** |
| ORCL | 0001341439 | `PaymentsToAcquirePropertyPlantAndEquipment` |

Reglas: quedarse con la **primera** `accn` por periodo (las siguientes pueden re-expresar); los 10-Q del Q2/Q3 vienen
**acumulados del año** → restar para sacar el trimestre. **El mercado reacciona antes, con la guía de capex en la
llamada/8-K**; el XBRL sirve para el nivel y para validar, no para el evento. La **guía** de capex (cifra dicha en la
llamada) es un evento de la taxonomía que se extrae del EX-99.1 o de la nota de Benzinga.

**Reglas BIS** (consultadas en la API del Federal Register) [83] [E]:

| Efecto | Publicada en FR | Doc | Regla |
|---|---|---|---|
| 2022-10-07 | 2022-10-13 | 2022-21658 | Advanced Computing and Semiconductor Manufacturing Items |
| 2023-10-17 / 2023-11-17 | 2023-10-19 / 2023-10-25 | 2023-23048, -23049, -23055 | Paquete de octubre 2023 |
| 2024-12-02 | 2024-12-05 | 2024-28270, 2024-28267 | FDPR, Entity List, HBM |
| 2025-01-13 | 2025-01-15 | 2025-00636 | Framework for AI Diffusion |
| 2025-01-16 | 2025-01-16 | 2025-00711 | Due diligence de chips avanzados |
| 2026-01-15 | 2026-01-15 | 2026-00789 | Revisión de política de licencias para cómputo avanzado |
| 2026-07-10 | 2026-07-14 | 2026-14132 | Trato favorable a Emiratos Árabes Unidos |

Lección para el modelo: **el evento de mercado es el anuncio de BIS** (comunicado, a veces días antes de la
publicación en FR), no `publication_date`. Y eventos clave **nunca pasan por el FR**: la carta de H20 a NVIDIA
(abr-2025, cargo de ~5.5 mil millones USD en su 8-K) [85] y la rescisión de AI Diffusion (anunciada 12-13 may-2025) [84]
[NV fechas exactas]. Esos se capturan desde el 8-K del afectado o la nota de Benzinga.

**Grafo cliente-proveedor.** ASC 280 exige revelar clientes ≥10 % de ingresos **sin nombre obligatorio** [86] [E];
Reg S-K pide nombre si perderlo sería materialmente adverso [NV]. Las bases buenas son caras: Compustat Segments (WRDS,
académico) [87], FactSet Revere (~144,000 relaciones, precio no público) [88], Bloomberg SPLC [NV]. Wikidata cubre
proveedores en solo ~24 % de empresas [89] [E]. **Grafo barato propuesto** (ver D.2): XBRL
`ConcentrationRiskPercentage1` con ejes `MajorCustomersAxis` + extracción con LLM del texto "Customers"/"Risk Factors"
del 10-K + **lista curada a mano** para ~40 nodos, cada arista con su documento de evidencia y vigencia.

**Revisiones de consenso.** Alpha Vantage `EARNINGS_ESTIMATES` existe y no está marcado premium (incluye "revision
history") [24] [E], pero 25 req/día y probablemente es foto del momento [NV]. FMP/Finnhub/EODHD: plan exacto [NV].
**Ninguna opción barata garantiza histórico point-in-time de revisiones** → si se quiere, se guarda una foto diaria
propia desde ya (P2). Evidencia: las revisiones predicen retornos pero decayeron (C.6).

---

## C. Evidencia académica relevante a H-IA

| Paper | Muestra | Hallazgo (cifra) | Horizonte | Réplica / decaimiento | Para H-IA | Etiqueta |
|---|---|---|---|---|---|---|
| **Cohen & Frazzini (2008)**, *JF* 63(4) "Economic Links and Predictable Returns" | EE.UU. 1980-2004; clientes >10 % de Compustat Segments | Long-short por retorno del cliente: **>150 pb/mes** (1.58 %, t=3.79) | 1 mes | HXZ (2020): **0.79 %/mes** (t=3.74) a 1 mes, ~0.17 % a 6-12 meses [96]. Pinchuk: **post-2005 0.62 %/mes, VW t=1.54 (no signif.)** [98] | Sustenta el mecanismo; matiza la magnitud y el horizonte | [E] [93][95][96][98] |
| **Menzly & Ozbas (2010)**, *JF* 65(4) | 1986-2005; tablas input-output del BEA | Industrias proveedoras y clientes se predicen entre sí (t ≈ 4-5); **la predictibilidad baja con cobertura de analistas e institucionales** | 1 mes | — | **Contradice** buscarlo en mega caps; sustenta en nombres poco cubiertos | [E] [95][102] |
| **Hou (2007)**, *RFS* 20(4) | EE.UU. | Las grandes adelantan a las chicas **dentro de la industria**, sobre todo con malas noticias | Semanas | — | Sustenta líder (NVDA/TSM) → seguidores chicos | [E abstract] [113] |
| **Ali & Hirshleifer (2020)**, *JFE* 136(3) | EE.UU. | Momentum de pares con **cobertura compartida de analistas**: 1.68 %/mes (t=9.67); VW alfa 5F 1.19 %/mes. **Subsume** el momentum de cliente/proveedor e industria | 1 mes (acumula 3.21 % a 12 meses) | — | Matiza: el mejor mapa no es la lista de clientes sino la red de cobertura | [E] [114] |
| **Madsen (2017)**, *JAR* 55(3) | EE.UU. | El retorno del cliente predice al proveedor **justo antes del reporte del proveedor** | Ventana pre-resultados | — | Matiza: la ventana útil es alrededor de eventos con fecha | [E abstract] [101] |
| **Pandit, Wasley & Zach (2011)**, *CAR* 28(4) | EE.UU. | La reacción del proveedor al anuncio del cliente crece con la sorpresa y la fuerza del vínculo | Días (ventana de anuncio) | — | Sustenta reacción **contemporánea**, no predicción posterior | [E abstract vía espejo] [112] |
| **McLean & Pontiff (2016)**, *JF* 71(1) | 97 predictores | Retorno cae **26 % fuera de muestra y 58 % post-publicación** | — | Chen-Lopez-Lira-Zimmermann: ~50 % sobrevive [99] | Expectativa base: la mitad de lo publicado | [E] [99][100] |
| **Eisfeldt, Schubert & Zhang**, NBER w31222 "Generative AI and Firm Values" | EE.UU., ChatGPT (30-nov-2022) | Portafolio expuesto +5 % en 2 semanas; quintil alto − bajo **44 pb/día** VW; sin reversión | 2 semanas | Rev. ene-2026 | Sustenta que la revaloración por un evento IA **tarda días**; pero exposición laboral, no cadena de semis | [E] [103] |
| **Babina, Fedyk, He & Hodson (2024)**, *JFE* 151 | EE.UU. | Inversión en IA → más crecimiento y concentración | Años | — | Contexto | [E abstract] [104] |
| **Basele, Phillips & Shi (2025)**, Cowles DP 2430 / *JTSA* | Nasdaq y Mag-7, 2017-2025 | Burbujas (test PSY) en Nasdaq y Mag-7; dic-2022 a ene-2025 persisten en 6 de 7; NVDA la más explosiva | — | — | Sustenta "régimen de burbuja" (H-REG) | [E abstract] [105] |
| **Borri, Liu & Tsyvinski**, arXiv 2606.30583 | Global | Factor de exposición IA con 380 billones de tokens; long-short positivo en desarrollados | — | Preprint | Sustenta, con pinzas | [E abstract] [106] |
| **Greenwood, Shleifer & You (2019)**, *JFE* 131(1) "Bubbles for Fama" | Industrias EE.UU. 1926-2014 + internacional | Subida >100 % en 2 años: retorno posterior **no** anormal en promedio; prob. de crash (−40 % en 2 años): **20 %** si +50 % neto, **53 %** si +100 %, **80 %** si +150 %. Los que crashean pican **6 meses** después y **+30 %** más arriba. Suben la prob.: volatilidad, emisión, **aceleración**, P/E de mercado, firmas nuevas > viejas. Estrategias condicionadas ganan ≥10 pp en 2 años | 2 años | Cifras de la versión NBER 2017 | **Filtro de riesgo** para SMH/semis, no timing de días | [E] [107][108] |
| **Shiller (2017)**, *AER* 107(4) "Narrative Economics" | — | Narrativas virales como motor; sin experimento que lo pruebe | — | — | Marco conceptual | [E abstract] [109] |
| **Bybee, Kelly, Manela & Xiu (2024)**, *JF* 79(5) "Business News and Business Cycles" | ~800k notas WSJ 1984-2017 | La atención por tema sigue la economía y **predice el retorno agregado** | Mensual, macro | — | A nivel mercado, no corte transversal de semis | [E abstract vía perfil] [110] |
| **Bybee, Kelly & Su (2023)**, *RFS* 36(12) "Narrative Asset Pricing" | WSJ | Factores narrativos con buen Sharpe fuera de muestra | — | — | Idea para "factor narrativa IA" | [NV] [111] |
| **Chan, Jegadeesh & Lakonishok (1996)**, *JF* 51(5) | 1977-1992 | Revisiones de analistas predicen drift (t=4.07) | 6-12 meses | HXZ: **0.54 %/mes** a 6 meses, no signif. a 12 [96] | Canal real, mucho menor hoy | [E] [95][115] |
| **Tsai & Wang (2025)**, IISES | Semis de Taiwán | Retornos anormales **negativos** alrededor de anuncios de restricciones de EE.UU.; más en diseño | Días (evento) | Conferencia, revisión débil | Sustenta reacción al anuncio | [E abstract] [116] |
| **Qian, Peng & Li (2025/26)**, *POM* | Proveedores de empresas que anuncian GenAI | +0.27 % anormal el día del anuncio | Día 0 | — | Sustentaría | [NV] (403) [117] |
| **Yelghi (2026)**, arXiv 2606.29290 | 255 firmas S&P 500, 2011-2025 | Señal textual propagada por la red de proveedores: alfa FF5 7.27 %/año (t=2.30) | Anual | Preprint de un autor | Sustenta débil | [E abstract] [118] |

**Síntesis honesta para Kike:**
- **A favor de H-IA:** la información de un eslabón llega tarde a otros (Cohen-Frazzini, Hou, Ali-Hirshleifer), los
  eventos de IA se absorben en días y no en minutos (Eisfeldt et al.), y hay reacción medible a export controls
  (Tsai-Wang). El régimen 2023-2026 es estadísticamente "burbuja" (Basele et al.), o sea distinto: H-REG tiene base.
- **En contra:** todo lo robusto es **mensual**, decayó ~50 % después de publicarse y es más débil justo en las acciones
  más cubiertas. En NVDA/TSM/ASML a 1-5 días, el precio probablemente ya refleja el titular antes de que lo leamos.
- **Dónde apostar:** (1) **eventos con fecha conocida** (TSMC mensual, Corea 10/20 días, Samsung preliminar, resultados
  de clientes) y su propagación a **nombres más chicos** de la cadena; (2) **seguidores poco cubiertos** de un líder;
  (3) **filtro de riesgo** tipo "Bubbles for Fama" para no estar cargado en el peor momento.
- **Hueco:** no hay estudios académicos de eventos sobre BIS 2022-2023, capex de hiperescaladores ni DeepSeek
  (27-ene-2025). Lo medimos nosotros.

---

## D. Diseño

### D.1 Lista priorizada de fuentes para H-IA

| Prio | Fuente | Costo/mes | Términos | Histórico | Latencia | Para qué |
|---|---|---|---|---|---|---|
| **P0** | EDGAR 8-K (2.02, 7.01, 8.01) y **6-K** (TSM, ASML, SKHY) + full-text search | 0 | 10 req/s + User-Agent | 2001+ | Minutos (`acceptanceDateTime`) | Resultados, guías, comunicados materiales de la cadena |
| **P0** | **TSMC mensual** (Excel IR + 6-K) | 0 | Público | 1999+ | ~día 8-10, antes de la apertura de EE.UU. | Serie estrella de demanda |
| **P0** | **TWSE OpenAPI `t187ap05_L`** + TPEx `mopsfin_t187ap05_O` (foto diaria) | 0 | Datos abiertos (data.gov.tw) | Solo desde que se guarde → **archivándose desde 2026-10-21** (`scripts/archivar/`) | Día 1-10 | Ventas mensuales de ODM/OSAT/redes de Taiwán |
| **P0** | **Exportaciones de Corea** (comunicados 10/20 días + data.go.kr mensual) | 0 | Sin restricción (API) | Mensual varios años; cortes de 10/20 días: desde que se capturen (+ prensa para atrás) | Días 1, 11, 21 | Memoria/HBM → EWY, MU, SKHY |
| **P0** | **Samsung guía preliminar** (Samsung IR / DART) | 0 | Público | Años | ~1 semana tras cierre de trimestre | Evento de memoria |
| **P0** | **Federal Register API** (BIS) + fecha de anuncio de BIS | 0 | Público | 1994+ | Día del anuncio | Export controls |
| **P0** | **XBRL capex** (5 hiperescaladores) y `ConcentrationRiskPercentage1` | 0 | EDGAR | 2008+ | Con el 10-Q/10-K | Nivel de capex; aristas del grafo |
| **P0/P1** | **Benzinga vía Alpaca** | 0 (por confirmar) / 99 | Cuenta Alpaca | 2015+ | 15 min (gratis) | Titulares 2019-2026 para la taxonomía de eventos |
| **P1** | **GDELT** (DOC API + BigQuery sandbox con partición) | 0 | Atribución | 2015+ (DOC: 2017+) | 15 min | Índice de atención a la cadena, incl. Asia |
| **P1** | OpenDART | 0 | Llave gratis | Años | Minutos (`rcept_dt`) | Divulgaciones de Samsung/SK hynix en Corea |
| **P1** | SIA mensual (lectura manual) | 0 | Público | Años | ~35 días | Contexto de ciclo |
| **P1** | Precios: biblioteca de industrias de Ken French (para "Bubbles for Fama") | 0 | Académico [NV] | 1926+ | Mensual | H-IA5 |
| **P2** | **Massive Developer** (news + sentiment desde 2016) **o** add-on Benzinga (2009+) | 79 / 99 | Uso individual | 2016+ / 2009+ | Hora / tiempo real | Solo si Alpaca no incluye news; piloto de 1 mes con tope |
| **P2** | EODHD Historian (news + sentiment) | 19.99 | Uso personal | "Full" [NV] | — | Piloto de 1 mes para validar profundidad y comparar sentiment |
| **P2** | Consenso (AV `EARNINGS_ESTIMATES` 25/día, foto diaria propia) | 0 | Licencia AV | Desde que se guarde | Diario | Revisiones (evidencia débil hoy) |
| **P2** | HN/arXiv conteos; RSS Korea Herald/Yonhap; PR Newswire (lectura personal) | 0 | Revisar términos | Variable | — | Atención/narrativa |
| **✘** | Tiingo, Finnhub gratis, Alpha Vantage `NEWS_SENTIMENT`, Marketaux | — | — | Insuficiente o sin documentar | — | No dan 2019-2026 barato |
| **✘** | FactSet Revere, Compustat Segments, WSTS suscripción | Institucional | — | — | — | Fuera de presupuesto |
| **✘** | Raspar DRAMeXchange/TrendForce, GlobeNewswire, Business Wire | — | Prohibido o sin términos | — | — | Términos |

**Costo total P0+P1: 0 USD/mes.** Los P2 de pago solo con pre-registro y tope (regla de `CONOCIMIENTO.md` §1).

### D.2 Esquema para no crecer sin control

**Regla de crecimiento:** una fuente, serie, nodo o tipo de evento **solo entra si una hipótesis pre-registrada lo
usa**. Cada uno tiene `owner_hypothesis` y se revisa cada trimestre: si ninguna hipótesis viva lo usa, se apaga.
Topes iniciales: **≤ 40 nodos** en el grafo, **≤ 12 series**, **≤ 15 tipos de evento**.

**1) Taxonomía cerrada de eventos de IA** (`ia_event_type`; todo evento lleva `direction` ∈ {+, −, 0} y `scope` ∈
{firma, eslabón, cadena}):

| Código | Qué es | Fuente típica |
|---|---|---|
| `CAPEX_GUIDE` | Guía de capex de un hiperescalador o neocloud (sube/baja vs anterior) | 8-K 2.02 EX-99.1, llamada, Benzinga |
| `EARNINGS_GUIDE` | Guía de ingresos/margen de un nodo de la cadena | 8-K/6-K, Benzinga |
| `MONTHLY_SALES` | Venta mensual (TSMC, Taiwán) | 6-K, TWSE |
| `TRADE_DATA` | Exportaciones de Corea (10/20 días, mes) | KCS/MOTIR |
| `PRELIM_RESULTS` | Guía preliminar (Samsung) | Samsung IR/DART |
| `ORDER` | Pedido, contrato multi-año de cómputo, cancelación | 8-K 8.01/1.01, Benzinga |
| `SUPPLY` | Escasez/exceso, tiempos de entrega, capacidad (CoWoS, HBM) | Benzinga, llamadas |
| `PRICE` | Precio de memoria/chips (contrato o spot) citado públicamente | Resultados, Benzinga |
| `EXPORT_CONTROL` | Regla, licencia, carta o rescisión de BIS / medida de China | FR, BIS, 8-K del afectado |
| `TARIFF` | Aranceles o investigaciones 232 sobre semis | FR, Benzinga |
| `PRODUCT` | Lanzamiento/retraso de chip o sistema | Benzinga |
| `MODEL_RELEASE` | Lanzamiento de modelo que cambia la demanda esperada (ej. DeepSeek) | Benzinga, GDELT |
| `FINANCING` | Deuda o financiamiento de data centers | 8-K, Benzinga |
| `POWER` | Contratos de energía para data centers | Benzinga, 8-K |
| `OTHER_IA` | Lo que no cabe (se revisa trimestral para decidir si merece código) | — |

**2) Grafo de la cadena con vigencia** (todo con dos fechas, nada se borra):

```
chain_node(node_id, entity_id → entity_map, layer, country, is_etf)
  layer ∈ {L0_hiperescalador, L1_diseño, L2_memoria, L3_foundry_osat, L4_equipo,
           L5_servidor_odm, L6_redes_optica, L7_energia_dc, ETF}
  ejemplo inicial (~40): MSFT GOOGL AMZN META ORCL | NVDA AMD AVGO MRVL | MU 005930 SKHY |
                         TSM UMC ASE INTC | ASML AMAT LRCX KLAC | SMCI DELL HonHai Quanta Wiwynn |
                         ANET COHR CRDO | VRT ETN CEG | SMH SOXX EWY EWT

chain_edge(edge_id, src_node, dst_node,
           rel_type ∈ {supplies, customer_of, competes, shares_coverage, etf_member},
           weight (p.ej. % de ingresos si se revela), evidence_doc_id → kn_documents,
           source ∈ {xbrl_concentration, 10k_text_llm, manual}, confidence,
           valid_from, valid_to, published_at, ingested_at)
```
- `valid_from` = primera evidencia pública; `valid_to` = cuando una fuente posterior lo contradice (fila nueva, no se
  edita la vieja).
- Las aristas `manual` exigen `evidence_doc_id` (un 10-K, una llamada, una nota). Sin documento, no hay arista.
- `shares_coverage` se agrega en P2 si hay fuente de cobertura de analistas (Ali-Hirshleifer).

**3) Series de la cadena** (vintages: cada publicación y cada revisión es una fila):

```
chain_series_def(series_id, name, source, unit, freq, tz,
                 publication_rule ("antes del día 10", "días 1/11/21"), break_notes)
chain_series_obs(series_id, period, value, published_at, ingested_at,
                 doc_id, vintage_no, is_revision)
```
Series iniciales (≤ 12): `TSMC_REV_M`, `TW_REV_M_<empresa>` (UMC, ASE, HonHai, Quanta, Wiwynn), `KR_EXP_SEMI_10D`,
`KR_EXP_SEMI_20D`, `KR_EXP_SEMI_M`, `SAMSUNG_PRELIM_OP`, `HYPERSCALER_CAPEX_Q` (5 empresas, derivado de XBRL),
`SIA_SALES_3MMA`.

**4) Eventos** (`ia_events`): `event_id, event_type, node_ids[], direction, magnitude, published_at, source_doc_id,
classifier ∈ {regla, finbert, llm}, model_version, model_cutoff`. La propagación (qué nodos "toca" un evento) se
calcula con el grafo **vigente en `published_at`**, nunca con el de hoy.

### D.3 Hipótesis falsables derivadas de H-IA

Reglas comunes: retornos **anormales** contra SPY y contra SMH (o EWY para Corea); costos netos según `09` §3;
resultado reportado **por régimen** (pre-2020, 2020-2022, 2023-2026); umbral |t| ≥ 2 con errores agrupados por fecha;
cada una se agrega al conteo del Deflated Sharpe. **Advertencia de poder estadístico:** 2023-2026 tiene ~36 eventos
mensuales; con una volatilidad diaria de ~2.5 %, el error estándar del CAR de 1 día es ~0.4 %, así que solo se pueden
detectar efectos ≥ ~0.8 %. Por eso se usan también los años viejos como contraste y el paper hacia adelante.

**H-IA1 — Sorpresa en la venta mensual de TSMC.**
- *Señal:* aceleración de la venta (YoY del mes menos el promedio YoY de los 3 meses previos), disponible al
  `acceptanceDateTime` del 6-K.
- *Universo:* TSM (día 0, porque el 6-K sale antes de la apertura) y propagación a L4 (ASML, AMAT, LRCX, KLAC) y L1
  (NVDA, AMD, AVGO).
- *Horizonte:* CAR días 0 y +1…+5.
- *Métrica:* pendiente de CAR sobre la sorpresa; IC de rango entre eventos.
- *Muerte:* pendiente con |t| < 2 en 2019-2026 **o** signo opuesto en 2023-2026 vs. 1999-2019 **o** el drift +1…+5 neto
  de costos ≤ 0 (si solo hay reacción el día 0, no es operable para nosotros y se archiva como "eficiente").

**H-IA2 — Exportaciones de chips de Corea → EWY/MU/SKHY.**
- *Señal:* cambio en el YoY de exportaciones de semis por día hábil en el corte de 10 o 20 días vs. el corte anterior.
- *Universo:* EWY, MU, SKHY (desde jul-2026), 005930/000660 cuando se abra Corea; benchmark SMH.
- *Horizonte:* CAR días 0…+5 desde la sesión de EE.UU. siguiente a la publicación (sale de madrugada en México).
- *Métrica:* pendiente; hit rate de signo.
- *Muerte:* |t| < 2 en 2019-2026, **o** la señal no agrega nada sobre la venta de TSMC del mismo mes (prueba
  incremental), **o** no hay histórico confiable de los cortes de 10/20 días antes de 2023 (entonces se prueba solo
  hacia adelante 12 meses y se decide).

**H-IA3 — Líder → seguidores chicos de la cadena (lead-lag).**
- *Señal:* retorno de los líderes (NVDA, TSM, y el día de resultados de NVDA/hiperescaladores) en t.
- *Universo:* nodos más chicos y menos cubiertos del grafo (p.ej. SMCI, CRDO, COHR, VRT y otros de L4-L7 con
  capitalización < 50 mil millones USD), conectados por arista vigente.
- *Horizonte:* retorno de t+1 a t+5.
- *Métrica:* coeficiente de regresión del seguidor sobre el líder rezagado, controlando por su propio rezago, SMH
  rezagado y mercado; long-short entre seguidores de "líder subió" vs. "líder bajó".
- *Muerte:* coeficiente |t| < 2 en 2023-2026, **o** desaparece al controlar por SMH rezagado (sería momentum de sector,
  no de cadena), **o** neto de costos ≤ 0.

**H-IA4 — Eventos de la taxonomía (titulares + filings) en nodos ligados.**
- *Señal:* eventos `CAPEX_GUIDE`, `ORDER`, `SUPPLY`, `EXPORT_CONTROL` con su dirección, clasificados por **reglas y
  diccionario + FinBERT** sobre titulares de Benzinga (2019-2026) y 8-K/6-K.
- *Universo:* los nodos tocados por el evento vía el grafo vigente (no la empresa que lo anuncia).
- *Horizonte:* CAR días +1…+5 (se excluye el día 0 para medir anticipación, no reacción).
- *Métrica:* CAR promedio por tipo y dirección; IC.
- *Muerte:* ningún tipo de evento con |t| ≥ 2 en 2023-2026 tras corregir por número de tipos probados, **o** el LLM solo
  gana a FinBERT antes de su corte de conocimiento (contaminación, `CONOCIMIENTO.md` §5.3). La versión con LLM **solo
  se valida hacia adelante** (≥ 6 meses de paper).

**H-IA5 — "Bubbles for Fama" aplicado a semis/SMH (filtro de riesgo).**
- *Señal:* retorno de 2 años de la industria de semis (Ken French) y de SMH > 100 % bruto y neto de mercado; más
  aceleración, volatilidad y emisión neta.
- *Universo:* industrias de EE.UU. 1926-2026 (para calibrar) y SMH/SOXX desde 2000.
- *Horizonte:* 6, 12 y 24 meses.
- *Métrica:* probabilidad de caída de −40 % condicionada vs. incondicional; mejora de la máxima caída y del Sharpe de
  una regla que reduce exposición a la cadena cuando se activa.
- *Muerte:* en los episodios posteriores a 2014 (fuera de la muestra de GSY) las señales condicionales no elevan la
  probabilidad de crash sobre la base, **o** la regla de reducción cuesta más retorno del que ahorra en caída. Si
  sobrevive, **no es una estrategia**: es un interruptor de riesgo para H-IA1-4.

---

## E. Incertidumbres abiertas (confirmar antes de programar)

1. **Alpaca News en el plan Basic:** se infiere de la doc, no de la página de precios. Una llamada de prueba lo resuelve.
2. Massive: ¿el add-on Benzinga (99) requiere un plan Stocks base? ¿Starter cubre "todo el histórico" (doc) o 5 años
   (precios)? Se contradicen.
3. EODHD: año de inicio real del "full history" de noticias. FMP: todo [NV] (403).
4. Hora de publicación de TSMC en Taiwán. *(Resuelto 2026-10-21: TSMC 2330, UMC 2303, ASE 3711, Hon Hai 2317,
   Quanta 2382, Wiwynn 6669, Accton 2345, Delta 2308 y Wistron 3231 aparecen en `t187ap05_L`, no en `_P`.)*
5. Cortes de 10/20 días de Corea: no hay API; ¿hay archivo de comunicados viejos en customs.go.kr para reconstruir
   2019-2023?
6. Fechas exactas (anuncio vs. FR) de la rescisión de AI Diffusion y de la carta H20; licencias de jul-ago 2025 [NV].
7. Términos de GlobeNewswire, Business Wire, Yonhap y Korea JoongAng Daily (403).
8. Las cifras de 2026 citadas (TSMC +54.6 %, Corea +78.3 % / semis +259.4 %, Samsung ~107 billones de wones de
   utilidad, listado de SK hynix como SKHY) se tomaron de páginas oficiales o prensa leídas hoy; conviene que Kike las
   revise a ojo porque son extraordinarias.
9. HXZ y "Bubbles for Fama": cifras de las versiones NBER de 2017, no de las publicadas. Bybee-Kelly-Su y Qian-Peng-Li
   sin verificar contra el original.
10. Biblioteca de Ken French: términos y vigencia no revisados hoy [NV].

---

## F. Fuentes numeradas (todas consultadas el 2026-10-21)

### A — APIs de noticias
1. Alpaca — Historical News Data. https://docs.alpaca.markets/docs/historical-news-data [E]
2. Alpaca — Market Data (precios). https://alpaca.markets/data [E, no menciona news]
3. Alpaca — News API reference. https://docs.alpaca.markets/reference/news-3 [E]
4. Alpaca — Streaming real-time news. https://docs.alpaca.markets/docs/streaming-real-time-news [E]
5. Alpaca — About Market Data API. https://docs.alpaca.markets/docs/about-market-data-api [E]
6. Alpaca — Introducing News API (2022). https://alpaca.markets/blog/introducing-news-api-for-real-time-fiancial-news/ [NV, viejo]
7. Foro Alpaca — hueco 2016. https://forum.alpaca.markets/t/historical-news-data-missing-for-2016/13576 [NV]
8. Foro Alpaca — sin press releases. https://forum.alpaca.markets/t/real-time-news-source-not-pulling-press-releases/9281 [NV]
9. Massive — Stocks news. https://massive.com/docs/rest/stocks/news [E]
10. Massive — Pricing. https://massive.com/pricing [E]
11. Massive — Benzinga news (partners). https://massive.com/docs/rest/partners/benzinga/news [E]
12. Tiingo — Pricing. https://www.tiingo.com/about/pricing [E]
13. Tiingo — News API. https://www.tiingo.com/products/news-api [E/M]
14. Tiingo — News documentation. https://www.tiingo.com/documentation/news [E]
15. Finnhub — swagger oficial. https://finnhub.io/static/swagger.json [E]
16. Finnhub — Pricing. https://api.finnhub.io/pricing [NV, no cargó]
17. EODHD — News API. https://eodhd.com/financial-apis/stock-market-financial-news-api [E]
18. EODHD — Pricing. https://eodhd.com/pricing [E]
19. apis.io — FMP plans. https://apis.io/plans/financial-modeling-prep/financial-modeling-prep-plans-pricing/ [NV]
20. FMP — Pricing. https://site.financialmodelingprep.com/pricing-plans [NV, 403]
21. Marketaux — Pricing. https://www.marketaux.com/pricing [E]
22. Marketaux — Documentation. https://www.marketaux.com/documentation [E]
23. Marketaux — FAQ. https://www.marketaux.com/faq [E]
24. Alpha Vantage — Documentation (News & Sentiment; Earnings Estimates). https://www.alphavantage.co/documentation/ [E]
25. Alpha Vantage — Premium. https://www.alphavantage.co/premium/ [E]

### A — GDELT, comunicados, EDGAR, proxies, Corea
26. GDELT 2.0. https://blog.gdeltproject.org/gdelt-2-0-our-global-world-in-realtime/ [E]
27. GDELT — tabla de temas GKG. https://data.gdeltproject.org/api/v2/guides/LOOKUP-GKGTHEMES.TXT [E]
28. GDELT — taxonomía World Bank. https://blog.gdeltproject.org/world-bank-group-topical-taxonomy-now-in-gkg/ [E]
29. GDELT — tablas particionadas en BigQuery. https://blog.gdeltproject.org/announcing-partitioned-gdelt-bigquery-tables/ [E]
30. Google — BigQuery sandbox. https://docs.cloud.google.com/bigquery/docs/sandbox [E]
31. GDELT — DOC 2.0 API. https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/ [E]
32. GDELT — About / Data. https://www.gdeltproject.org/about.html ; https://www.gdeltproject.org/data.html [E]
33. Erasmus — noticias globales y mercados (Freire et al.). https://www.eur.nl/en/ese/news/local-global-how-global-news-predicts-stock-market-movements [NV]
34. BBVA Research — sentimiento de medios y acciones chinas. https://www.bbvaresearch.com/en/publicaciones/measuring-news-media-sentiment-using-big-data-for-chinese-stock-markets [NV]
35. PR Newswire — RSS. https://www.prnewswire.com/rss/ [E]
36. PR Newswire — Terms of use. https://prnewswire.com/terms-of-use/ [E]
37. GlobeNewswire feed vía tercero. https://feeder.co/discover/04da15b498/globenewswire-com-en-atomfeed-subjectcode-27-mergers-20and-20acquisitions-feedtitle-globenewswire-20-20mergers-20and-20acquisitions [NV]
38. SEC — Accessing EDGAR data. https://www.sec.gov/os/accessing-edgar-data [E]
39. SEC — EDGAR full-text search FAQ. https://www.sec.gov/edgar/search/efts-faq.html [E]
40. EFTS — 8-K de NVIDIA (may-jun 2024). https://efts.sec.gov/LATEST/search-index?q=%22press%20release%22&forms=8-K&entityName=NVIDIA&dateRange=custom&startdt=2024-05-01&enddt=2024-06-30 [E]
41. EFTS — "HBM" en 8-K 2023-2026. https://efts.sec.gov/LATEST/search-index?q=%22HBM%22&forms=8-K&dateRange=custom&startdt=2023-01-01&enddt=2026-10-20 [E]
42. EDGAR — TSM (CIK 1046179). https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001046179&type=20-F [E]
43. EDGAR — ASML (CIK 937966). https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000937966 [E]
44. EDGAR — SK hynix (CIK 2120882). https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0002120882 [E]
45. Hacker News API. https://github.com/HackerNews/API [E]
46. Algolia HN Search API. https://hn.algolia.com/api [E]
47. arXiv API Terms of Use. https://info.arxiv.org/help/api/tou.html [E]
48. arXiv bulk data. https://info.arxiv.org/help/bulk_data.html [E]
49. OpenDART. https://opendart.fss.or.kr/intro/main.do [E]
50. OpenDART — términos. https://opendart.fss.or.kr/intro/terms.do [E]
51. DART English. https://englishdart.fss.or.kr/ [E]
52. IPTC metawatch — Yonhap. https://metawatch.iptc.org/sites/yonhap/ [NV]
53. Korea Herald — RSS. https://www.koreaherald.com/rss [E]
54. Samsung IR — guía preliminar 3T26. https://www.samsung.com/global/ir/reports-disclosures/public-disclosure-view.84775/ [E]
55. SK hynix — 6-K (14-oct-2026). https://www.sec.gov/Archives/edgar/data/0002120882/000119312526420934/d413172d6k.htm [E]

### B — Datos estructurados
56. TSMC — Monthly revenue. https://investor.tsmc.com/english/monthly-revenue [E]
57. TSMC — comunicado de ventas de sep-2026. https://pr.tsmc.com/english/news/3343 [E]
58. EDGAR — 6-K de ventas TSMC (accn 0001046179-26-000680). https://www.sec.gov/Archives/edgar/data/1046179/000104617926000680/0001046179-26-000680-index.html [E]
59. TWSE OpenAPI — swagger. https://openapi.twse.com.tw/v1/swagger.json [E]
60. TWSE OpenAPI — `t187ap05_L` (listadas) https://openapi.twse.com.tw/v1/opendata/t187ap05_L ; `t187ap05_P` (públicas no listadas) https://openapi.twse.com.tw/v1/opendata/t187ap05_P [E, verificado 2026-10-21]
61. TWSE — términos de uso. https://www.twse.com.tw/zh/page/terms/use.html [E]
62. UDN — regla del día 10. https://money.udn.com/money/story/5607/9162636 [E indirecta]
63. Focus Taiwan — Hon Hai sep-2026. https://focustaiwan.tw/business/202610050019 [NV, prensa]
64. Wiwynn — resultados 2T26 (cambio de reconocimiento). https://www.wiwynn.com/news/wiwynn-reports-second-quarter-2026-financial-results [E]
65. data.go.kr — KCS 15101641. https://www.data.go.kr/catalog/15101641/openapi.json [E]
66. data.go.kr — KCS 15101607. https://www.data.go.kr/data/15101607/openapi.do [NV]
67. KITA — estadísticas. https://stat.kita.net/stat/kts/sum/SumImpExpTotalList.screen [E]
68. KDI — exportaciones 1-20 sep-2026. https://eiec.kdi.re.kr/policy/materialView.do?num=287232 [E indirecta]
69. Korea Times — exportaciones sep-2026. https://www.koreatimes.co.kr/economy/20261001/koreas-monthly-exports-hit-1209-bil-in-sept-on-record-chip-sales [NV, prensa]
70. Korea Times — primeros 10 días de oct-2026. https://www.koreatimes.co.kr/economy/20261012/exports-double-in-first-10-days-of-october [NV, prensa]
71. MOTIR — comunicado mayo 2026 (PDF republicado). https://www.interest.co.nz/sites/default/files/2026-07/Press%20Release_MOTIR_May%202026%20Exports%20Reach%20Monthly%20Record%20of%20%2487.8%20Billion%20LV.pdf [E indirecta]
72. WSTS — Historical Billings Report. https://wsts.org/67/Historical-Billings-Report [E parcial]
73. WSTS — Subscription. https://www.wsts.org/61/63/Subscription-with-WSTS [E parcial]
74. AnySilicon — comunicado SIA (ago-2026). https://anysilicon.com/news/year-to-date-global-semiconductor-sales-top-1-trillion-through-august/ [NV, reproducción]
75. DRAMeXchange. https://www.dramexchange.com/ [E]
76. TrendForce — términos. https://www.trendforce.com/about/terms [E]
77. SEC — EDGAR APIs. https://www.sec.gov/search-filings/edgar-application-programming-interfaces [E]
78. XBRL MSFT capex. https://data.sec.gov/api/xbrl/companyconcept/CIK0000789019/us-gaap/PaymentsToAcquirePropertyPlantAndEquipment.json [E]
79. XBRL AMZN capex. https://data.sec.gov/api/xbrl/companyconcept/CIK0001018724/us-gaap/PaymentsToAcquireProductiveAssets.json [E]
80. XBRL GOOGL capex. https://data.sec.gov/api/xbrl/companyconcept/CIK0001652044/us-gaap/PaymentsToAcquirePropertyPlantAndEquipment.json [E]
81. XBRL META capex. https://data.sec.gov/api/xbrl/companyconcept/CIK0001326801/us-gaap/PaymentsToAcquirePropertyPlantAndEquipment.json [E]
82. XBRL ORCL capex. https://data.sec.gov/api/xbrl/companyconcept/CIK0001341439/us-gaap/PaymentsToAcquirePropertyPlantAndEquipment.json [E]
83. Federal Register API — BIS. https://www.federalregister.gov/api/v1/documents.json?conditions[agencies][]=industry-and-security-bureau [E]
84. Wiley — BIS rescinde AI Diffusion. https://www.wiley.law/alert-BIS-Rescinds-AI-Diffusion-Rule [NV, despacho]
85. TechCrunch — H20. https://techcrunch.com/2025/05/28/nvidia-expects-to-lose-billions-in-revenue-due-to-h20-chip-licensing-requirements [NV, prensa]
86. Deloitte DART — ASC 280 major customers. https://dart.deloitte.com/USDART/home/codification/presentation/asc280-10/roadmap-segment-reporting/chapter-5-entity-wide-disclosures/5-7-information-about-major-customers [E]
87. U. Alberta — Compustat Historical Segments. https://guides.library.ualberta.ca/az/compustat-historical-segments-wrds [E]
88. Aalto datahub — FactSet Supply Chain. https://datahub.aalto.fi/en/data-sources/factset-supply-chain-relationships [E/M]
89. arXiv 2409.08104 — Wikidata y proveedores. https://arxiv.org/pdf/2409.08104 [E]
90. (reservado)
91. Finnhub — Fundamental data pricing. https://www.finnhub.io/pricing-fundamental-data [M]
92. FMP — Analyst estimates. https://site.financialmodelingprep.com/datasets/analyst-estimates-targets [M/NV]

### C — Académicas
93. Cohen & Frazzini (2008), JF 63(4). https://ideas.repec.org/a/bla/jfinan/v63y2008i4p1977-2011.html ; https://www.aqr.com/Insights/Research/Journal-Article/Economic-Links-and-Predictable-Returns [E]
94. (reservado)
95. Open Source Asset Pricing — SignalDoc. https://raw.githubusercontent.com/OpenSourceAP/CrossSection/master/SignalDoc.csv [E]
96. Hou, Xue & Zhang, "Replicating Anomalies", NBER w23394. https://www.nber.org/papers/w23394.pdf [E]
97. HXZ en RFS 33(5). https://ideas.repec.org/a/oup/rfinst/v33y2020i5p2019-2133..html [E]
98. Pinchuk, "Customer Momentum", arXiv 2301.11394. https://arxiv.org/abs/2301.11394 [E]
99. Chen, Lopez-Lira & Zimmermann, arXiv 2212.10317. https://arxiv.org/abs/2212.10317 [E]
100. McLean & Pontiff (2016). https://ivey.uwo.ca/media/3775549/pontiff.pdf [E]
101. Madsen (2017), JAR 55(3). https://ideas.repec.org/a/bla/joares/v55y2017i3p709-741.html [E]
102. Menzly & Ozbas (2010), JF 65(4). https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1555-1580.html [E]
103. Eisfeldt, Schubert & Zhang, NBER w31222. https://www.nber.org/papers/w31222 [E]
104. Babina et al. (2024), JFE 151. https://ideas.repec.org/a/eee/jfinec/v151y2024ics0304405x2300185x.html [E]
105. Basele, Phillips & Shi, Cowles DP 2430. https://ideas.repec.org/p/cwl/cwldpp/2430.html [E]
106. Borri, Liu & Tsyvinski, arXiv 2606.30583. https://arxiv.org/abs/2606.30583 [E abstract]
107. Greenwood, Shleifer & You (2019), JFE 131(1). https://ideas.repec.org:443/a/eee/jfinec/v131y2019i1p20-43.html [E]
108. GSY, NBER w23191 (PDF). https://www.nber.org/system/files/working_papers/w23191/w23191.pdf [E]
109. Shiller, "Narrative Economics", NBER w23075. https://www.nber.org/papers/w23075 [E]
110. Bybee, Kelly, Manela & Xiu (2024). https://profiles.wustl.edu/en/publications/business-news-and-business-cycles/ [E abstract]
111. Bybee, Kelly & Su (2023), RFS 36(12). https://ideas.repec.org/a/oup/rfinst/v36y2023i12p4759-4787..html [NV]
112. Pandit, Wasley & Zach (2011). https://academicnewsletter.sufe.edu.cn/info/411640 [E abstract vía espejo]
113. Hou (2007), RFS 20(4). https://ideas.repec.org/a/oup/rfinst/v20y2007i4p1113-1138.html [E]
114. Ali & Hirshleifer (2020), NBER w25201. https://www.nber.org/system/files/working_papers/w25201/revisions/w25201.rev0.pdf [E]
115. Chan, Jegadeesh & Lakonishok (1996), JF 51(5). https://ideas.repec.org/a/bla/jfinan/v51y1996i5p1681-1713.html [E]
116. Tsai & Wang (2025), IISES. https://ideas.repec.org/p/sek/iefpro/15116739.html [E abstract]
117. Qian, Peng & Li, POM. https://journals.sagepub.com/doi/10.1177/10591478251398333 [NV, 403]
118. Yelghi, arXiv 2606.29290. https://arxiv.org/abs/2606.29290 [E abstract]
