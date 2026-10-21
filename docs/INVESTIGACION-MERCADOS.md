# Investigación de mercados — Fase 0

> Versión 1 · 2026-10-21. Consolidado de siete investigaciones con fuentes oficiales fechadas. Cada sección apunta a su
> nota cruda en [`investigacion/`](investigacion/), donde están las tablas completas y **más de 230 fuentes numeradas
> con URL y fecha de consulta**.
>
> Etiquetas: **[E]** evidencia (documento oficial, texto legal o paper revisado) · **[M]** marketing · **[I]**
> interpretación · **[NV]** no verificado (terceros, memoria, o sitio que bloqueó la consulta automática). **Lo [NV] se
> confirma antes de decidir o programar contra ello.**
>
> **Limitación de método:** `interactivebrokers.com` y algunos otros sitios bloquearon la descarga automática; varias
> cifras de IBKR salen de extractos oficiales del buscador o de HTML público. Hay que revalidarlas a mano antes de
> abrir cuenta.

## 0. Respuestas cortas

| Pregunta | Respuesta |
|---|---|
| ¿Con qué broker desde México? | **Interactive Brokers (IBKR Pro)**: único con evidencia oficial de que acepta residentes de México, con API, y desde la misma cuenta da EE.UU., **KRX (desde mayo 2026)**, HKEX y Stock Connect [E]. **Alpaca** como sandbox y posible broker de dinero chico (paper gratis para cualquier país; real sin comisión y con fracciones, **México sin confirmar**) |
| ¿Qué mercados son viables? | EE.UU. **alta** · Hong Kong directo **alta** (operativa) · Corea directo vía IBKR **media-alta** · Stock Connect **media-baja** · ETFs de EE.UU. sobre Corea/China **alta** (el camino corto) |
| ¿Qué datos? | Empezar **gratis** (Tiingo, Alpaca, EDGAR, FRED). Si el laboratorio lo pide: **Massive Starter 29 USD + EODHD 19.99 USD ≈ 49 USD/mes** (con deslistadas). IBKR **no** sirve para backtest (no da deslistadas) |
| ¿Qué dice la evidencia de ML? | La mayoría de las anomalías publicadas no sobrevive replicación estricta; el alfa del ML vive en microcaps; los day traders pierden ~97 %; LLMs y modelos fundacionales no tienen evidencia limpia. **Sharpe neto realista: 0.3-0.7** |
| ¿Impuestos? | Acción de EE.UU. **listada en el SIC** → **10 % definitivo** aunque se opere con IBKR (criterio SAT 37/ISR/N) [E]. Lo que no está en el SIC (casi todo Corea/HK) → tasa progresiva y posible provisional del 20 % sobre el monto vendido [E texto / I aplicación]. **ETFs: zona gris** |
| ¿El costo fijo importa? | **Muchísimo.** Con 5-20 mil pesos, el mínimo de 0.35 USD por orden de IBKR puede costar 2-8 % anual del capital con rebalanceo mensual (§5) |

## 1. Brokers para EE.UU. desde México

Nota completa: [`investigacion/01-brokers-eeuu.md`](investigacion/01-brokers-eeuu.md) (40 fuentes).

| Broker | ¿Acepta MX? | Comisión acciones EE.UU. | Datos en tiempo real | Paper trading | API | Veredicto |
|---|---|---|---|---|---|---|
| **IBKR Pro** | **Sí** (todos los países salvo sancionados) [E]; entidad probable IB LLC [NV] | Tiered: 0.0035 USD/acción, **mín. 0.35 USD/orden** + tarifas; Fixed: 0.005 USD/acción, mín. 1 USD [E] | Gratis: Cboe One + IEX (no consolidado). Completo: ~14.50 USD/mes (4.50 si generas ≥ 30 USD/mes de comisiones) [E]; datos requieren 500 USD de capital [E] | Sí, pero **en la práctica exige abrir y fondear** la cuenta real (docs contradictorias; las cuentas trial no tienen API) [E] | TWS API (vía `ib_async` + IB Gateway): 50 msg/s; históricos 60 req/10 min. Web API para individuos requiere login manual (OAuth solo institucional) [E] | **Primario** |
| IBKR Lite | **No** para México (solo EE.UU. y lanzamientos puntuales) [E] | — | — | — | — | Descartado |
| **Alpaca** | Abre cuentas a no residentes desde oct-2025 con 1 USD de mínimo [E]; **México no aparece en ninguna lista oficial** [NV] | **0 USD** en cuentas individuales vía API [E]; fracciones | Gratis: IEX. SIP completo: 99 USD/mes [E] | **Gratis, sin fondear, cualquier país**, 100k USD simulados, datos IEX [E] | REST + WebSocket, `alpaca-py`; 200 req/min [E] | **Sandbox de fase 3** y candidato para dinero chico si acepta MX |
| moomoo/Futu | **No** acepta México [M oficial] | — | — | — | — | Descartado |
| Schwab Intl. | Sin confirmar; mínimo ~25k USD [NV]; sin paper en la API | — | — | No | Trader API | Descartado |
| Tradier, tastytrade, Saxo, Webull | Sin confirmar para MX [NV] | — | — | — | — | Investigar solo si fallan los dos primeros |
| Casas de bolsa MX (GBM, Actinver…) | Sí (CNBV) | % por operación | — | No | **Sin API pública para retail** [I] | Ventaja fiscal (constancia, 10 % seguro vía SIC), pero sin automatización |

Cambios relevantes 2025-2026:
- **FINRA eliminó la regla PDT y el mínimo de 25k USD** (Notice 26-10, vigente desde el 4-jun-2026; los brokers tienen
  hasta oct-2027 para implementarlo) [E]. No es crítico para horizontes de días-semanas.
- **IBKR Web API** limitó los históricos a 50 req/min (sep-2026) [E].
- **Massive** es el nuevo nombre de Polygon.io (30-oct-2025) [E].

## 2. Corea, Hong Kong y China

Nota completa: [`investigacion/02-corea-hongkong-china.md`](investigacion/02-corea-hongkong-china.md) (47 fuentes).

| Tema | Corea (KRX + Nextrade) | Hong Kong (HKEX) | Stock Connect (acciones A) |
|---|---|---|---|
| Acceso desde México | **IBKR desde el 7-may-2026** para "US and countries served by IB LLC" vía cuenta ómnibus con Samsung Securities; Nextrade desde el 30-jun-2026 [E] | IBKR [E] | IBKR lo ofrece [E], pero **no se confirmó que IB LLC lo habilite a personas físicas en México** [NV] |
| Registro de extranjero | IRC **abolido** desde el 14-dic-2023; con ómnibus el cliente no tramita nada [E] | No aplica | — |
| Comisión IBKR | 0.06 %, mín. KRW 4,000 [E] | 0.08 %, mín. HKD 18 [E] | 0.08 %, mín. CNH 15 [E] |
| Impuestos de transacción | **0.20 % a la venta** (KOSPI 0.05 % + 0.15 % especial agrícola; KOSDAQ 0.20 %) desde 2026 [prensa] | **Stamp duty 0.1 % por lado** [prensa] | Stamp duty a la venta |
| Costo ida y vuelta aprox. | **~0.32 % + spread** | **~0.31-0.37 % + spread** | similar + datos ~53 USD/mes |
| Reglas que estorban | Límite diario ±30 %; topes de propiedad extranjera por sector (telecom 49 %, KEPCO 40 %…); corto reanudado el 31-mar-2025 pero **no confirmado para clientes de IBKR** [NV]; ETFs coreanos quizá aún no por la ómnibus [NV] | **Lote mínimo por acción** (el bot lo lee de cada contrato); pausa de mediodía | **Sin day trading** (venta hasta T+1); ChiNext/STAR solo institucionales; ±10 %; cuota diaria |
| Horario (CDMX) | Regular 18:00-00:30; Nextrade 08:00-20:00 KST | Noche de México | Noche de México |
| Datos IBKR | L2 gratis para no residentes de Corea [E] | L1 gratis, L2 HKD 225/mes [E] | ~53 USD/mes |
| Fiscal México | Casi nada en el SIC → **acumulable** + posible provisional 20 % (art. 126) | Igual, y **HK/Caimán están en la lista de territorios**: posible informativa de febrero (art. 178) [E lista / I aplicación] | Igual |
| **Viabilidad** | **Media-alta** (el impuesto a la venta castiga la rotación) | **Alta** operativamente; fricción fiscal alta | **Media-baja** |

**Proxies:** ETFs de EE.UU. como **EWY** (Corea), **FXI / MCHI / KWEB** (China/HK): sin impuestos de transacción
locales, horario de NYSE, buena liquidez; costo anual ~0.6-0.7 % [NV] y descalce de horario con el subyacente. **Son el
camino para probar Asia en el laboratorio desde la fase 2.**

**Sanciones:** la lista NS-CMIC de OFAC prohíbe a *U.S. persons* comprar ciertas empresas chinas. A Kike no le aplica
directamente, pero IB LLC y Alpaca son entidades de EE.UU. y **pueden bloquear esas órdenes** → el gestor de riesgo
lleva lista negra [E sobre la norma / I sobre el broker].

## 3. Fuentes de datos de mercado

Nota completa: [`investigacion/03-fuentes-datos.md`](investigacion/03-fuentes-datos.md) (51 fuentes).

| Fuente | Costo/mes | Lo bueno | Lo malo |
|---|---|---|---|
| **Tiingo** | 0 / 30 | Diario 30+ años, **crudo + ajustado + `divCash` + `splitFactor`** [E] | Free: 50 req/h, 500 símbolos/mes; deslistadas no documentadas |
| **Alpaca Data** | 0 / 99 | Minuto desde 2016; corporate actions | Free: tiempo real solo IEX; errores reportados en ajustes [NV] |
| **Massive (ex-Polygon)** | 0 / **29** / 79 / 199 | Starter: 5 años de minuto, **Flat Files S3**, tickers inactivos [E] | Reutiliza tickers; fechas de deslistado poco confiables [NV] |
| **EODHD** | 0 / **19.99** / 29.99 / 99.99 | 30+ años EOD, **~60k deslistadas de EE.UU.**, KRX y HK incluidos [E] | — |
| Databento | por uso (125 USD de crédito) / 199 | Crudo + factores de ajuste aparte: el modelo correcto; tick y L3 | Caro para uso continuo |
| Norgate / Sharadar | precio tras login | Deslistadas **y constituyentes históricos de índices** | Precio no visible |
| FirstRate / Kibot | compra única | Minuto desde 2000 con deslistadas (FirstRate) | — |
| IBKR | incluido | Ejecución | **No da datos de valores deslistados** → sesgo de supervivencia garantizado [NV doc] |
| yfinance / Stooq | 0 | Exploración | No oficial, sin deslistadas, rate limits fuertes desde feb-2025 |
| Corea: FinanceDataReader, pykrx, OpenDART | 0 | FDR incluye deslistadas | pykrx ya pide login de KRX; frágiles |
| HK/China: AKShare, Tushare, Futu | 0-bajo | — | Scraping o cuotas bajas; HKEX solo licencia institucional |
| Macro: FRED/ALFRED; SEC EDGAR; FINRA | 0 | Oficiales; ALFRED da versiones point-in-time | — |

**Pila por etapa:**
- **Etapa 0 (0 USD):** Tiingo + Alpaca + EDGAR/FRED/FINRA + FinanceDataReader. Resultados etiquetados "optimista – con
  sesgo de supervivencia".
- **Etapa 1 (~49 USD/mes, con OK de Kike):** Massive Starter + EODHD Historian. Tiingo como tercera opinión.
- **Etapa 2 (si una estrategia lo justifica):** Norgate Platinum o Sharadar (constituyentes históricos), Massive
  Developer, Databento por uso.

**Riesgos de calidad que cambian el diseño:**
1. **Guardar crudo + acciones corporativas y ajustar nosotros** (los "ajustados" de los proveedores se reescriben hacia
   atrás).
2. **Security master propio**: un ticker no es una empresa.
3. **Desde el 6-dic-2026 EE.UU. pasa a 23/5** (Nasdaq aprobado por la SEC el 10-abr-2026; sujeto a que los SIP estén
   listos): las operaciones de 21:00 a medianoche ET cuentan para el día siguiente. Hay que definir explícitamente la
   sesión (usamos la **regular 09:30-16:00 ET**) y actualizar calendarios [E].
4. Todo en UTC con la zona de la bolsa como metadato; calendario de cada bolsa (`exchange_calendars`).

## 4. Estado del arte 2025-2026: evidencia vs marketing

Nota completa: [`investigacion/04-estado-del-arte-y-librerias.md`](investigacion/04-estado-del-arte-y-librerias.md)
(36 fuentes).

**Lo que dice la evidencia [E]:**
1. **Replicación:** de 452 anomalías, el 65 % falla controlando microcaps; con umbral estricto, el 82 % (Hou-Xue-Zhang
   2020). Jensen-Kelly-Pedersen (2023) replican > 80 %, pero en versión académica long-short sin costos.
2. **Decaimiento:** los predictores rinden 26 % menos fuera de muestra y **58 % menos después de publicarse**
   (McLean-Pontiff 2016).
3. **ML:** árboles y redes sí mejoran la predicción (Gu-Kelly-Xiu 2020), pero la ganancia **cae 62-80 %** al quitar
   microcaps, sin calificación o en distress (Avramov-Cheng-Metzker 2023).
4. **Day trading:** el 97 % pierde (Taiwán; Brasil con > 300 días). → **Nada intradía.**
5. **LLMs:** memorizan el pasado; el look-ahead infla resultados (Lopez-Lira-Tang-Zhu 2025; Gao-Jiang-Yan 2025); el propio
   Lopez-Lira-Tang reporta que el rendimiento **baja conforme crece la adopción**.
6. **Modelos fundacionales de series de tiempo** (Chronos, TimesFM, Moirai): contra la caminata aleatoria, mejora
   significativa en solo 2 casos (Noguer i Alonso & Franklin, jun-2026).
7. **Time-series momentum** funciona como **cartera diversificada**; activo por activo es frágil (Moskowitz-Ooi-Pedersen
   2012 vs Huang et al. 2020).
8. **PEAD** en large caps: muerto desde ~2006 según Martineau 2022; en disputa por papers de 2025.

**Marketing:** "bot con IA que gana X % al mes", "modelo fundacional que predice el S&P", "sentimiento de Twitter con
80 % de acierto".

**Expectativas realistas** (opinión informada): Sharpe neto 0.2-0.6 por estrategia; 0.5-0.9 para una cartera de 3-5
poco correlacionadas; **backtest > 1.5 en diario = sospechoso**; recorte esperado de backtest a real 30-60 %. El valor
más probable está en el **proceso** (disciplina, riesgo, diversificación, control de volatilidad), no en descubrir alfa
nuevo con ML.

**Estrategias candidatas** (hipótesis falsables en la nota 04 §5), en orden: **C1** trend multi-activo con ETFs →
**C3** overlay de volatilidad → **C2** rotación sectorial por momentum → C4 LightGBM en large caps (nula esperada) →
C6 PEAD → C5 sentimiento con LLM (solo hacia adelante). Más las señales de conocimiento: insiders oportunistas y
"Lazy Prices" ([`CONOCIMIENTO.md`](CONOCIMIENTO.md)).

**Librerías:** usar DuckDB 1.5.x, Polars 2.x, LightGBM, scikit-learn, skfolio, vectorbt OSS, MLflow 3.x, `ib_async`,
`alpaca-py`. **Evitar:** backtrader (abandonado), ib_insync (archivado), mlfinlab (ahora propietaria), pandas-ta (repo
404), `ta`, el `ibapi` de PyPI. **RTX 5080:** PyTorch desde el índice `cu130`/`cu132` (la rueda de PyPI en Windows es
solo CPU). DuckDB 2.0.0 salió el 2026-10-21: esperar 1-2 parches.

**Microestructura:** T+1 desde el 28-may-2024; 0DTE = 59 % del volumen de opciones SPX en 2025; PFOF sigue (la SEC
retiró las propuestas de la era Gensler) [fecha NV].

## 5. Costos de operar con 5-20 mil pesos (el dato que más pesa)

Supuesto ilustrativo: 20,000 MXN ≈ 1,000-1,100 USD (el tipo de cambio exacto se toma del FIX del día). Estrategia de
5 ETFs con rebalanceo mensual ≈ 10 órdenes/mes.

| Broker | Costo por orden chica | Costo mensual | % anual del capital (1,000 USD) |
|---|---|---|---|
| IBKR Tiered | mín. 0.35 USD + tarifas | ~3.5-4 USD | **~4-5 %** |
| IBKR Fixed | mín. 1 USD | ~10 USD | **~12 %** |
| Alpaca | 0 + tarifas regulatorias mínimas | ~0 | **~0 %** (si acepta MX) |
| Con 5,000 MXN (~270 USD) en IBKR Tiered | — | ~3.5 USD | **~15 %** |

Más: datos de tiempo real (no hacen falta para una estrategia diaria: las señales salen de nuestro EOD y las órdenes
son límite con el feed gratis), **transferencia internacional SWIFT y spread cambiario** al fondear [NV monto; depende
del banco], y la ganancia cambiaria del efectivo en USD, que fiscalmente se trata como interés [I].

**Conclusión:** con capital chico, **la rotación y el número de posiciones mandan**. Para la fase 4 hay tres caminos:
(a) Alpaca si acepta México (sin comisión, con fracciones); (b) IBKR con 3-5 posiciones y rebalanceo mensual o por
umbral; (c) subir el capital a 20k MXN, que es el único monto donde IBKR empieza a tener sentido. El laboratorio
modela los mínimos por orden reales desde el primer backtest.

## 6. Impuestos y regulación en México (informativo; **consultar contador**)

Nota completa: [`investigacion/05-impuestos-regulacion-mx.md`](investigacion/05-impuestos-regulacion-mx.md) (con
12 preguntas para el contador). Textos leídos directamente de diputados.gob.mx (LISR, CFF, LMV) y del SAT.

| Caso | Régimen | Fuente |
|---|---|---|
| Acción extranjera **listada en el SIC**, vendida en IBKR/Alpaca | **10 % definitivo** sobre la ganancia neta anual; tú calculas (costo promedio, INPC, TC del DOF); pérdidas solo contra el mismo régimen, 10 años | Art. 129 LISR + **criterio 37/ISR/N** del SAT ("con independencia de que su enajenación no se realice a través de un intermediario del mercado de valores mexicano") [E] |
| **ETF** listado en el SIC, vendido en broker extranjero | **Zona gris**: la fr. II pide venta en bolsa mexicana y el criterio habla de "acciones" | [I] |
| Acción **no** listada en el SIC (casi todo KRX/HKEX, muchas small caps) | **Acumulable** a tasa progresiva (hasta 35 %); pérdidas no se restan del sueldo; **posible provisional del 20 % sobre el monto vendido en 15 días** (art. 126) | Arts. 119-128 LISR [E texto / I aplicación] |
| Dividendos extranjeros | Se acumulan **y** 10 % adicional el día 17 del mes siguiente; se acredita la retención extranjera hasta la tasa del tratado (EE.UU. 10 % con W-8BEN; HK 0 %; Corea 22 % por default, ¿15 % con tratado? [NV]) | Arts. 142 fr. V, 5 LISR [E] |

- La **LISR no se reformó para 2026** (última reforma DOF 01-04-2024); cambiaron LIF, CFF y la RMF 2026 [E].
- **Legal:** abrir cuenta con un broker extranjero por iniciativa propia es legal; la LMV restringe a quien intermedia en
  México, no al inversionista (art. 9). Se pierde la protección de CNBV/CONDUSEF [E + I].
- **El SAT se entera:** FATCA (entidades de EE.UU.) o CRS (otras entidades de IBKR). Declarar todo [I].
- **HK e Islas Caimán** están en la lista de territorios: posible declaración informativa de febrero por ingresos de
  empresas como Tencent o Alibaba [E lista / I aplicación].
- **Ejemplo** (ganancia de 2,000 MXN, tramo del 30 %): **200 MXN** si está en el SIC vs **600 MXN** si no.

**Implicaciones de diseño** (ya en [`ARQUITECTURA.md`](ARQUITECTURA.md) §11): `listado_en_sic` con fecha y evidencia
por instrumento; régimen fiscal derivado; libro fiscal con TC FIX del DOF, comisiones, retenciones, costo promedio por
emisora; alerta del día 17 por dividendos; lista negra NS-CMIC; **preferir instrumentos SIC para dinero real**.

## 7. Infraestructura y costos

Nota completa: [`investigacion/06-infra-costos.md`](investigacion/06-infra-costos.md) (27 fuentes).

| Rubro | Elección | Costo |
|---|---|---|
| Respaldo del lakehouse | Cloudflare R2 (0.015 USD/GB, egress gratis) o Backblaze B2 (6.95 USD/TB) | < 3 USD/mes para 50-200 GB [E] |
| Volumen estimado | Diario 20 años todo EE.UU.: 1-2 GB; minuto 5 años: 20-40 GB (reservar 50) | [Est] |
| VPS para paper 24/7 (si hace falta) | Lightsail o DigitalOcean 2 GB en Virginia | ~12 USD/mes [E] |
| IB Gateway | Se reinicia a diario; **2FA completo cada domingo**; IBC lo automatiza (requiere Gateway offline) | [E] |
| Alpaca | REST, sin gateway ni 2FA de sesión: mucho más simple para paper 24/7 | [E] |
| Alertas | Telegram (gratis), ntfy (gratis) | 0 |
| Tablero | Streamlit sobre DuckDB | 0 |

Oracle Always Free reclama instancias ociosas (< 20 % por 7 días) y Hetzner subió precios en EE.UU. en 2026.

## 8. Capa de conocimiento

Ver [`CONOCIMIENTO.md`](CONOCIMIENTO.md) y [`investigacion/07-conocimiento-fuentes.md`](investigacion/07-conocimiento-fuentes.md).
En corto: **P0 gratis** = SEC EDGAR (con `acceptanceDateTime`), Form 4, 8-K, 10-K/Q, OpenFIGI; X cobra **0.005 USD por
post leído** (pago por uso desde 2026) y su evidencia es débil; TikTok no es elegible desde México; HKEXnews prohíbe el
acceso programático.

## 8b. Alpaca: lo que confirmó Kike en sus páginas (2026-10-21)

Fuentes: páginas de países (feb-2026), no residentes (oct-2025), guía de cuenta para no residentes (actualizada el
11-mar-2026), Market Data API, Brokerage Fee Schedule e Intraday Margin Rule.

| Tema | Lo que dice Alpaca | Implicación |
|---|---|---|
| ¿México? | **No hay lista pública**: "contact support@alpaca.markets". La alta dice "195+ países"; Canadá es ejemplo de **no** soportado | Sigue pendiente: hay que escribirles |
| Paper | Se crea al registrarse (con MFA) **antes** de pedir cuenta real | Podemos arrancar paper sin esperar respuesta |
| Requisitos de cuenta real | Tax ID del país (RFC), identificación con foto, comprobante de domicilio, selfie; W-8BEN automático | Nada raro |
| Mínimo | 1 USD | — |
| Comisión | 0 en **cuentas cash** individuales vía API; se reservan cobrar si el flujo es "non-retail" | Preguntar si aplica igual en margin y si muchas órdenes intradía cuentan como "non-retail" |
| Fondeo | Varía por país; "Local Currency Transfers" **1.5 %, tope 40 USD** por operación; retiro por wire internacional 35 USD | Con 20 mil pesos, fondear en moneda local cuesta ~1.5 % (~300 MXN) |
| PDT | Ya aplican la **Intraday Margin Rule**: sin conteo de day trades ni mínimo de 25k (su FAQ de no residentes todavía dice lo contrario: texto viejo) | Bien para el escenario B |
| Margin | Reg T: **mínimo 2,000 USD** de capital | Con 5-20 mil pesos **no hay margin** → cuenta cash con liquidación T+1 |
| Datos | Básico gratis: tiempo real **solo IEX**, histórico desde 2016 sin los últimos 15 min, 200 llamadas/min. Algo Trader Plus: 99 USD/mes | Hay que operar con el feed gratis: 99 USD/mes sería ~10 % mensual de 1,000 USD |

**Consecuencia para el escenario B (intradía):** con menos de 2,000 USD la cuenta es cash. El efectivo de una venta
liquida al día siguiente, así que N operaciones al día requieren partir el capital en N tramos (p. ej. 4 × 250 USD).
Como la comisión es 0, partir el capital **no encarece** la operación en pb: el escenario sigue viable en costos.

## 9. Pendientes que necesitan a Kike (no los puede resolver el agente)

| # | Pendiente | Por qué importa |
|---|---|---|
| 1 | Confirmar con soporte de **Alpaca** si acepta residentes de México (cuenta real y de datos) | Define el broker de dinero chico (§5) |
| 2 | Decidir si **abrir y fondear IBKR** (aunque sea con el mínimo) para tener paper con costos reales y acceso a KRX/HK | IBKR paper prácticamente exige cuenta fondeada; es una cuenta real → decisión de Kike |
| 3 | OK para gastar en **datos de pago** (~49 USD/mes) cuando la fase 2 lo pida | Quita el sesgo de supervivencia |
| 4 | Llevar las **12 preguntas** de la nota 05 §8 a un contador (sobre todo: ETFs en SIC vendidos en IBKR; provisional del art. 126) | Cambia qué instrumentos conviene operar |
| 5 | Crear las llaves gratuitas cuando toque (Tiingo, Banxico SIE, OpenFIGI, Telegram) y ponerlas como variables de entorno `RADAR_*` | El agente no crea cuentas ni maneja secretos |
| 6 | Instalar **`uv`** (instalación de usuario) si quiere el gestor moderno; si no, se usa `python -m venv` | Sin instalaciones globales por parte del agente |
| 7 | Solicitar acceso a **Reddit Data API** (no comercial) cuando llegue la fase 2 | Requiere aprobación manual |
