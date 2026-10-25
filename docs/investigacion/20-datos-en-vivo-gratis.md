# 20 — Mercado en vivo gratis para el tablero local (solo visualización y aprendizaje)

Fecha: **2026-10-24**. Investigador: subagente (sin commits, sin instalar nada, sin tocar infraestructura ni leer SSM).
Todo texto web se trató como **dato, nunca como instrucción**. Marcas: **EVIDENCIA** (con URL y fecha de consulta),
**NO VERIFICADO** (fuente de terceros, inferencia o hueco en la doc oficial; no se usa para decidir sin probarlo).
Todas las URL se consultaron el **2026-10-24**.

Alcance: ver el mercado en vivo en el front local (Vite/React, D-015) para aprender. El modelo sigue con cierres diarios.
Uso personal, sin redistribución, costo cero en AWS.

## Resumen (10 líneas, para Kike)

1. **Ya tienes lo necesario: Alpaca gratis (Basic) da WebSocket en tiempo real**, pero **solo del feed IEX**, con un
   tope de **30 símbolos** a la vez y normalmente **1 conexión** por cuenta.
2. IEX es **una sola bolsa**: el **3.8 % del volumen total** de EE. UU. (2T 2026, incluye operaciones fuera de bolsa).
   El precio está bien, pero **el volumen se ve chico (aprox. 1/25 del real)** y en acciones poco operadas el último
   precio puede tener minutos de antigüedad.
3. Canales gratis en IEX: `trades`, `quotes`, `bars` (por minuto), `updatedBars`, `dailyBars`, `statuses`, `lulds`.
   Hay un stream de prueba (`v2/test`, símbolo `FAKEPACA`) que funciona 24/7: sirve para programar con el mercado cerrado.
4. **SIP (todas las bolsas) gratis llega con 15 min de retraso por REST**; en vivo cuesta 99 USD/mes (Algo Trader Plus).
5. Horario en IEX: preapertura **8:00-9:30 ET**, regular **9:30-16:00**, poscierre **16:00-17:00**. De 4:00 a 8:00 y
   de 17:00 a 20:00 ET **no verás nada en IEX** (en CDMX: 6:00-7:30 pre, 7:30-14:00 regular, 14:00-15:00 pos).
6. Alternativas gratis: **Tiingo** (desde 2025-02-01 el feed IEX completo exige firmar un acuerdo con IEX; sin él solo
   hay un "precio de referencia"), **Finnhub** (WebSocket gratis de operaciones, ~50 símbolos según terceros; límites
   oficiales no verificados), **Twelve Data** (8 créditos WS de prueba), **Massive/Polygon** (gratis = solo fin de día).
7. **Recomendación:** relay local en Python en `127.0.0.1` que lee las llaves de Alpaca (las mismas de SSM o variables
   de entorno), abre **una** conexión a `v2/iex` y reenvía al front por WebSocket o SSE. Las llaves nunca tocan el
   navegador. Costo AWS: 0 (las lecturas de SSM estándar no se cobran; KMS cae en la capa gratis).
8. Riesgo de seguridad principal: **cualquier página web abierta en tu navegador puede conectarse a un WebSocket en
   localhost** (los WebSocket no tienen CORS). El relay debe validar el `Origin` y un token por sesión, y escuchar solo
   en `127.0.0.1`.
9. Lista a vigilar: el universo tiene **72 tickers** y el límite es 30 → 30 en vivo por WebSocket (`bars` + `trades`) y
   el resto con un snapshot REST cada minuto (una llamada para todos; límite 200/min).
10. Términos: Alpaca solo publica los acuerdos estándar de NYSE/Nasdaq (uso personal no profesional, no redistribuir);
    no encontré una cláusula propia de "display". Una pantalla personal encaja; **no** compartir la pantalla en vivo
    ni publicar el tablero.

## Recomendación concreta

**Fuente:** Alpaca Basic, feed `iex`, WebSocket `wss://stream.data.alpaca.markets/v2/iex`. No hace falta otra cuenta.
Tiingo queda como respaldo solo si Kike firma el acuerdo de IEX (no lo recomiendo por ahora). Finnhub como plan B si
algún día se quieren más de 30 símbolos en vivo (verificar sus límites oficiales antes).

**Arquitectura (costo AWS 0):**

```
Alpaca wss v2/iex ──(1 conexión, llaves en el relay)──> relay Python 127.0.0.1:<puerto>
                                                         ├─ WS/SSE al front Vite (localhost:5173)
                                                         └─ REST snapshot cada 60 s para los otros ~42 tickers
```

1. **Relay** (`scripts/relay_vivo.py` provisional, después `src/eslabon/vivo/`): usa la clase `Credencial` que ya existe
   en `src/eslabon/conectores/comun/credenciales.py` (variables `ESLABON_ALPACA_KEY_ID`/`APCA_API_KEY_ID`, o SSM con
   `ESLABON_SSM_PREFIJO=/eslabon/lab`). La librería `websockets` 17.3 **ya está en el `.venv`** (verificado hoy), así
   que no hay que instalar nada para la versión mínima.
2. **Autenticación con Alpaca** por cabeceras en el handshake (`APCA-API-KEY-ID`, `APCA-API-SECRET-KEY`) o mensaje
   `auth`; nunca imprimir las llaves ni el mensaje de auth en logs (regla dura 2).
3. **Seguridad local:**
   - `bind` solo a `127.0.0.1` (nunca `0.0.0.0`).
   - Rechazar conexiones cuyo `Origin` no sea `http://localhost:5173` / `http://127.0.0.1:5173` (defensa contra páginas
     maliciosas y DNS rebinding); validar también la cabecera `Host`.
   - Token aleatorio por arranque (lo imprime el relay una vez en consola o lo deja en una variable de Vite
     `VITE_*` local); el front lo manda en el primer mensaje.
   - El relay **solo reenvía datos**: no acepta comandos más allá de "suscribir/desuscribir de la lista permitida"
     (nada de órdenes; regla dura 1).
4. **Reconexión:** backoff exponencial con jitter (1, 2, 4… hasta 60 s); al reconectar, re-suscribir la lista. Manejar
   los códigos de Alpaca: **406** `connection limit exceeded` (otra sesión abierta: no reintentar en bucle; avisar),
   **405** `symbol limit exceeded` (las suscripciones previas se conservan; recortar la lista), **407** `slow client`
   (el relay no está leyendo rápido: desacoplar con una cola y descartar `quotes` viejas), **402** auth fallida (parar).
   Fuera de horario (17:00-8:00 ET) no esperes mensajes: no es un error; usar `statuses` y el reloj de mercado.
5. **Lista a vigilar (30 símbolos en vivo)**, sugerencia para aprender cómo se mueve la cadena:
   SPY, QQQ, SMH, SOXX, XLK, IWM, TLT, UUP, GLD (contexto: 9) + NVDA, TSM, AVGO, AMD, MU, ASML, AMAT, LRCX, KLAC,
   MRVL, ANET, MSFT, GOOGL, AMZN, META, ORCL (demanda y chips: 16) + VRT, GEV, CEG, VST, ETN (energía y equipo: 5).
   Los otros 42 del `universo_etapa1.json`, por snapshot REST multi-símbolo cada 60 s. Prioriza tickers muy operados:
   en IEX los poco operados (p. ej. ETFs temáticos chicos) casi no tendrán operaciones.
6. **Canales:** para aprender basta `bars` (minuto) + `trades` de esos 30; `quotes` genera mucho tráfico y sirve
   poco en IEX (es el mejor bid/ask **de IEX**, no el NBBO del mercado).
7. **Etiquetar en pantalla** "IEX en vivo (≈4 % del volumen)" y no comparar el volumen intradía con los cierres diarios
   de Tiingo/Alpaca SIP: van a diferir por diseño. Si se quiere cuadrar (NORTE): al día siguiente comparar el último
   precio IEX de las 16:00 contra el cierre oficial SIP (diferencia esperada pequeña en los tickers muy operados).

**Antes de construir, 3 pruebas cortas (las hace el implementador con OK de Kike):** (a) conectarse a `v2/test` con
`FAKEPACA`; (b) en horario, suscribir 31 símbolos y confirmar el 405; (c) confirmar que el snapshot REST con
`feed=iex` devuelve datos del momento en el plan gratis (no encontré texto oficial explícito; ver tabla).

## 1. Alpaca Market Data, plan Basic (gratis)

| Afirmación | Marca | Fuente |
|---|---|---|
| Basic es gratis y el plan por defecto en cuentas paper y live; tiempo real de acciones **solo IEX** | EVIDENCIA | https://docs.alpaca.markets/docs/about-market-data-api |
| WebSocket Basic: **30 símbolos** de acciones, 200 cotizaciones de opciones (feed "indicative") | EVIDENCIA | misma URL; también https://alpaca.markets/data ("Limited to 30 symbols") |
| Histórico Basic: restringidos los **últimos 15 min**; 200 llamadas/min | EVIDENCIA | misma URL; https://alpaca.markets/data ("15 minute delay via API", "200 API calls/min") |
| Algo Trader Plus: 99 USD/mes, todas las bolsas, símbolos ilimitados, 10,000 llamadas/min | EVIDENCIA | misma URL |
| Personal de Alpaca (2025-08-14): "The only thing a free Basic account restricts is the most recent 15 minutes of data"; IEX es correcto pero incompleto, no para decidir operaciones | EVIDENCIA (foro oficial, personal de Alpaca) | https://forum.alpaca.markets/t/iex-or-sip-with-a-free-account/17141 |
| Conexiones simultáneas: "in many subscriptions (or without one) this limit is 1" | EVIDENCIA | https://docs.alpaca.markets/docs/streaming-market-data |
| Códigos de error 400-410 (405 símbolos, 406 conexiones, 407 cliente lento, 409 suscripción insuficiente) | EVIDENCIA | misma URL |
| Stream de prueba 24/7 `wss://stream.data.alpaca.markets/v2/test`, símbolo `FAKEPACA` | EVIDENCIA | misma URL |
| Comodín `*` para suscribir todo; auth por cabeceras en el handshake; JSON o msgpack | EVIDENCIA | misma URL |
| Si el comodín `*` cuenta contra los 30 símbolos en Basic | NO VERIFICADO | — (suponer que no se puede) |
| URLs: `v2/iex`, `v2/sip`, `v2/delayed_sip` (SIP con 15 min), `v1beta1/boats`, `v1beta1/overnight` | EVIDENCIA | https://docs.alpaca.markets/docs/real-time-stock-pricing-data |
| Canales: `trades`, `quotes`, `bars`, `dailyBars`, `updatedBars`, `statuses`, `lulds`, `imbalances`; `corrections` y `cancelErrors` llegan con `trades` | EVIDENCIA | misma URL |
| Pedir un feed fuera de tu plan falla en la autenticación | EVIDENCIA | misma URL |
| Las barras por minuto incluyen operaciones de pre y poscierre | EVIDENCIA | misma URL |
| `v2/delayed_sip` por WebSocket disponible en Basic | NO VERIFICADO (la doc lo lista pero no dice qué plan; terceros dicen que el SIP retrasado gratis es solo REST) | — |
| Snapshot/último precio REST con `feed=iex` en tiempo real en Basic | NO VERIFICADO (consistente con "solo restringe los últimos 15 min" que aplica a SIP; probar) | — |
| Crypto WebSocket `wss://stream.data.alpaca.markets/v1beta3/crypto/{us,us-1,eu-1}`; canales trades, quotes, orderbooks, bars | EVIDENCIA | https://docs.alpaca.markets/docs/real-time-crypto-pricing-data |
| Crypto histórico no requiere autenticación | EVIDENCIA | https://docs.alpaca.markets/docs/about-market-data-api |
| Crypto en vivo gratis y sin tope de símbolos | NO VERIFICADO (la página de planes muestra palomita en ambos planes sin detalle) | https://alpaca.markets/data |
| Noticias WebSocket `wss://stream.data.alpaca.markets/v1beta1/news`, fuente ejemplo Benzinga | EVIDENCIA | https://docs.alpaca.markets/docs/streaming-real-time-news |
| Noticias en vivo incluidas en Basic | NO VERIFICADO (blog antiguo de beta lo sugiere; la doc actual no lo dice) | https://alpaca.markets/blog/introducing-news-api-for-real-time-fiancial-news/ |
| Nocturno (20:00-4:00 ET): Free Plan con `feed=overnight` → cotizaciones "real-time indicative", operaciones con 15 min de retraso (REST) | EVIDENCIA | https://docs.alpaca.markets/us/docs/245-trading-for-trading-api |

**Términos / "display".** Alpaca enlaza en su página de divulgaciones el *NYSE Market Data Display Services Agreement*
y el *NASDAQ OMX Global Subscriber Agreement* (EVIDENCIA, https://alpaca.markets/disclosures). No pude extraer el texto
del PDF de Alpaca (no hay lector de PDF instalado y no instalé nada). La plantilla estándar de NYSE dice que el
suscriptor no profesional recibe los datos "solely for his or her personal, non-business use" y "shall not furnish
Market Data to any other person" (EVIDENCIA de la plantilla pública, https://www.nyse.com/publicdocs/nyse/data/Exhibit_B_Nonprofessional_and_Metered_Usage_Addendum_Hard_Copy.pdf;
que la copia de Alpaca diga exactamente eso: NO VERIFICADO). Conclusión práctica: pantalla personal en tu PC sí;
no transmitir, no publicar el tablero, no compartir pantalla en vivo con terceros, no guardar el stream para venderlo.
Además, Kike debe seguir calificando como **no profesional** (no es asesor ni opera para un negocio).

**Qué % es IEX.** "Overall IEX Market Share is 3.8% as of Q2 2026 (Including off-exchange trading)"; intradía total
4.7 %; intradía solo bolsas 9.5 % (EVIDENCIA, https://www.iex.io/news). Implicaciones para el aprendiz:
- El **precio** de IEX en acciones líquidas está pegado al del mercado (IEX no puede operar fuera del NBBO por regla
  611; inferencia general, NO VERIFICADO aquí con números propios).
- El **volumen** intradía es ~4 % del total: no sirve para leer "volumen alto/bajo" contra el promedio diario SIP.
- Las barras de minuto de IEX pueden **faltar** en minutos sin operaciones en IEX, sobre todo en tickers chicos.
- El bid/ask es el de IEX, no el mejor del mercado (NBBO): el spread se verá más ancho de lo real.
- Apertura y cierre oficiales (subastas de NYSE/Nasdaq) no ocurren en IEX: el "cierre" bueno es el de SIP/Tiingo.

## 2. Alternativas gratuitas (tabla comparativa)

| Proveedor | ¿Tiempo real gratis? | Límites gratis | Términos uso personal | Autenticación | Marca / fuente |
|---|---|---|---|---|---|
| **Alpaca Basic** | Sí, **solo IEX** por WebSocket; SIP con 15 min | 30 símbolos WS, ~1 conexión, 200 llamadas/min REST | Acuerdos NYSE/Nasdaq de no profesional (ver §1) | key + secret (cabeceras o mensaje `auth`) | EVIDENCIA: docs.alpaca.markets (§1) |
| **Tiingo Starter** | El "firehose" IEX está en el plan Free, **pero** desde 2025-02-01 los niveles 0 y 5 (top-of-book y última operación) exigen **acuerdo firmado con IEX**; sin él solo nivel 6 ("reference price") | 50 req/h, 1,000 req/día, 500 símbolos/mes, 1 GB/mes (REST); límite de símbolos WS no publicado | "Internal use only… only for your own personal use" | token (`wss://api.tiingo.com/iex`) | EVIDENCIA: https://www.tiingo.com/documentation/websockets/iex ; https://www.tiingo.com/about/pricing |
| **Finnhub Free** | Sí, operaciones de acciones de EE. UU. por WebSocket (según terceros) | ~60 llamadas/min y ~50 símbolos WS (terceros; uno reporta 30) — **oficial no verificado**, la página es JS | "strictly for personal use"; no redistribuir "data or derived results" sin permiso; tope extra 30 llamadas/s | token (según terceros, en la URL del WS: solo en el relay, nunca en el navegador) | Términos EVIDENCIA: https://finnhub.io/terms-of-service ; límites NO VERIFICADO: https://nexusfi.com/d/data-providers/finnhub/ |
| **Massive (antes Polygon) Basic** | **No**: solo fin de día; sin WebSocket | 5 llamadas/min, 2 años de historia | — ; el más barato con WS es Starter 29 USD/mes con **15 min de retraso** ("Individual use") | API key | EVIDENCIA: https://massive.com/pricing |
| **Twelve Data Basic** | Dice "Real-time US equities and ETFs"; WS solo "8 trial WS" créditos (~8 símbolos a 1 crédito, inferencia) | 8 créditos/min, 800/día | Planes individuales "personal, internal, and non-commercial"; Basic lista "Internal non-display usage" (¡ojo: *non-display*!) | API key | EVIDENCIA: https://twelvedata.com/pricing ; equivalencia créditos→símbolos NO VERIFICADO |
| Yahoo/yfinance | No oficial | — | API no oficial, términos no lo permiten | — | No recomendado (regla dura 7); sin consultar hoy |

Lectura: para tiempo real gratis y legítimo, **Alpaca IEX es la mejor opción y ya está contratada**. Tiingo sería
equivalente (también es IEX) pero exige papeleo con IEX. Finnhub es el único que podría dar más símbolos gratis, con
límites oficiales sin confirmar. Twelve Data marca su plan gratis como "non-display", lo que choca con usarlo en una
pantalla. Massive no tiene tiempo real gratis.

## 3. Arquitectura con costo cero y llaves fuera del navegador

Ver "Recomendación concreta". Puntos clave y riesgos:

| Riesgo | Mitigación |
|---|---|
| Llaves en el navegador (bundle de Vite, `localStorage`, devtools) | Las llaves solo viven en el proceso del relay (variables de entorno o SSM vía `credenciales.py`). El front no conoce ni la URL de Alpaca. |
| Otra página web se conecta a `ws://127.0.0.1` (los WS no aplican CORS) o DNS rebinding | Validar `Origin` y `Host` con lista blanca; token aleatorio por arranque; bind a `127.0.0.1`. |
| Exposición a la red local | Nunca `0.0.0.0`; el firewall de Windows no debe abrir el puerto. |
| 406 por segunda conexión (otro script, segunda pestaña del relay) | Un solo relay, que hace fan-out a N pestañas del front; candado de proceso (archivo de lock en `%TEMP%`). Los conectores Lambda usan REST, no chocan. |
| 405 por pasar de 30 | Lista fija de 30 en config, validada al arrancar; el resto por snapshot REST. |
| 407 cliente lento / navegador lento | Cola acotada; para el front, agregar por símbolo cada 250-1000 ms (último precio + barra de minuto) en vez de reenviar cada tick. |
| Caídas de red / reconexión | Backoff exponencial con jitter; re-suscribir; marcar en pantalla "desconectado desde HH:MM". |
| Llaves en logs | No loguear mensajes de control salientes; enmascarar cabeceras. |
| Costo AWS | Las llamadas `GetParameters` a parámetros estándar de SSM no se cobran y el descifrado KMS con la llave `aws/ssm` entra en la capa gratis de KMS (NO VERIFICADO hoy contra la página de precios; ver `13-precios-nube.md`). Alternativa 100 % sin AWS: variables de entorno en la sesión. |

WebSocket vs SSE hacia el front: SSE (`EventSource`) es más simple y basta porque el flujo es solo servidor→front;
WebSocket conviene si el front va a cambiar suscripciones. Ambos sirven en local.

## 4. Horario disponible en el plan gratis

| Sesión | Horario ET | CDMX (UTC-6) | ¿Se ve en Alpaca Basic? | Marca / fuente |
|---|---|---|---|---|
| Preapertura temprana | 4:00-8:00 | 2:00-6:00 | **No en IEX** (IEX abre a las 8:00); solo SIP retrasado 15 min por REST | EVIDENCIA horario IEX: https://www.iex.io/resources/trading/trading-hours-holidays |
| Preapertura IEX | 8:00-9:30 | 6:00-7:30 | Sí, en vivo (IEX) | misma |
| Regular | 9:30-16:00 | 7:30-14:00 | Sí, en vivo (IEX) | misma |
| Poscierre IEX | 16:00-17:00 | 14:00-15:00 | Sí, en vivo (IEX) | misma |
| Poscierre tardío | 17:00-20:00 | 15:00-18:00 | **No en IEX**; SIP retrasado 15 min por REST | misma |
| Nocturno (24/5) | 20:00-4:00 | 18:00-2:00 | Cotizaciones "indicative" en vivo y operaciones retrasadas 15 min, por REST `feed=overnight` | EVIDENCIA: https://docs.alpaca.markets/us/docs/245-trading-for-trading-api |

Que las barras de minuto incluyen operaciones de pre y poscierre: EVIDENCIA (https://docs.alpaca.markets/docs/real-time-stock-pricing-data).
Días festivos y cierres tempranos (13:00 ET): ver la página de horarios de IEX.

## Huecos que quedan (para la prueba del implementador)

1. ¿`v2/delayed_sip` por WebSocket funciona con Basic? (si sí, permitiría ver el mercado completo con 15 min de retraso).
2. ¿Snapshot REST `feed=iex` en vivo en Basic? (supuesto de la recomendación).
3. ¿Crypto y noticias en vivo incluidos en Basic y con qué límites?
4. Límites oficiales de Finnhub Free (la página es JS; solo hay fuentes de terceros).
5. Texto exacto del acuerdo NYSE que firma Alpaca (PDF no legible sin instalar un lector).
