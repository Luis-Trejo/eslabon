# 01 — Brokers con API para operar acciones/ETFs de EE.UU. desde México

- **Proyecto:** radar-mercados (trading algorítmico personal)
- **Perfil:** persona física, residente fiscal en México
- **Fecha de investigación:** 2026-10-21
- **Alcance:** brokers con API y paper trading para acciones/ETFs de EE.UU.; acceso secundario a KRX (Corea) y HKEX/Stock Connect.

> **Cómo leer las etiquetas**
> - **[EVIDENCIA]**: viene de documentación oficial del broker, docs de API o regulador.
> - **[MARKETING]**: viene de páginas comerciales del broker. Es oficial, pero promocional.
> - **[NO VERIFICADO]**: viene de terceros (blogs, reseñas, foros) o no se pudo confirmar en una fuente oficial.
>
> **Limitación de método:** los sitios `interactivebrokers.com` / `international.schwab.com` devolvieron HTTP 403 a la descarga automática. Para IBKR se usaron los extractos de páginas oficiales que regresó el buscador (mismo dominio) y las docs en `interactivebrokers.github.io`. Hay que revalidar las cifras de IBKR a mano en el navegador antes de decidir. No se crearon cuentas ni se usaron credenciales.

---

## 1. Tabla comparativa

| Broker | ¿Acepta residentes MX? | Depósito mínimo | Comisión acciones EE.UU. | Datos RT (no profesional) | Paper trading | API / lenguajes | Límites de API | Otros mercados |
|---|---|---|---|---|---|---|---|---|
| **Interactive Brokers (IBKR Pro)** | Sí (política general: todos los países salvo sancionados/alto riesgo) [EVIDENCIA]. Entidad: probablemente Interactive Brokers LLC (EE.UU.) [NO VERIFICADO] | USD 0 para abrir [NO VERIFICADO, terceros]; para suscribir datos se piden USD 500 de capital [EVIDENCIA] | Fixed: USD 0.005/acción, mín. USD 1, máx. 1% del valor. Tiered: desde USD 0.0035/acción (≤300k acc./mes), mín. USD 0.35, más tarifas de bolsa/regulatorias [EVIDENCIA] | Gratis: streaming no consolidado Cboe One + IEX. Bundle básico "US Securities Snapshot and Futures Value Bundle" USD 10/mes (se exenta con ≥ USD 30 de comisiones al mes). "US Equity and Options Add-On Streaming Bundle" (NYSE+AMEX+NASDAQ+OPRA) USD 4.50/mes [EVIDENCIA] | Sí, incluido; requiere cuenta real **fondeada** (hay docs contradictorias); comparte datos con la cuenta real [EVIDENCIA] | TWS API (Python, Java, C++, C#, VB), Client Portal / Web API (REST + WebSocket), FIX | TWS: 50 msg/s (escala con las líneas de datos). Históricos: 60 req/10 min, etc. Web API: 50 req/s global; CP Gateway 10 req/s [EVIDENCIA] | 150+ bolsas: **KRX (desde mayo 2026)**, HKEX, Stock Connect, BMV, Europa, Japón [EVIDENCIA] |
| **IBKR Lite** | **No** para México. Solo existe para residentes de EE.UU. (y lanzamientos puntuales: India, Singapur 2025) [EVIDENCIA/MARKETING] | — | USD 0 | — | — | Mismas APIs | — | — |
| **Alpaca (Trading API)** | Abre cuentas a muchos no residentes desde oct-2025 (se eliminó el mínimo de USD 30k). **México no aparece explícito en una lista oficial**: hay que confirmar con soporte [EVIDENCIA + NO VERIFICADO para MX] | USD 1 (no residentes) [EVIDENCIA] | USD 0 en cuentas individuales cash vía API; aplican tarifas regulatorias [EVIDENCIA] | Basic gratis: solo IEX (30 símbolos por WebSocket). **Algo Trader Plus USD 99/mes**: SIP completo + OPRA [EVIDENCIA] | **Sí, gratis, sin fondear y para cualquier país** (USD 100k simulados, solo datos IEX) [EVIDENCIA] | REST + WebSocket; SDKs oficiales Python/JS/Go/C# | Trading API: 200 req/min por cuenta; datos: 200/min (Basic) o 10,000/min (Plus) [EVIDENCIA] | Solo EE.UU. (acciones, ETFs, opciones, cripto) |
| **Tradier** | Dice abrir cuentas en "150+ países" pero también exige ser ciudadano o residente de EE.UU. (contradicción); México sin confirmar [NO VERIFICADO] | No confirmado | Lite: USD 0.35/orden; Pro (USD 10/mes): USD 0 [EVIDENCIA] | No confirmado | Sandbox (datos diferidos) [EVIDENCIA parcial] | REST + streaming | 120 req/min (datos y estándar), 60 req/min (trading) [EVIDENCIA] | Solo EE.UU. |
| **tastytrade** | Tiene cuentas internacionales (individual/joint). **No pude confirmar si México está en la lista** [NO VERIFICADO] | No publicado | USD 0 en acciones + USD 0.0008/acción de clearing [EVIDENCIA] | Incluidos en la plataforma (vía DXLink en la API) [NO VERIFICADO en detalle] | Sandbox de API (cert) [NO VERIFICADO en detalle] | REST/JSON + streaming; servidor MCP [EVIDENCIA] | No detallado | EE.UU. (acciones, opciones, futuros, cripto) |
| **Charles Schwab (International)** | Tiene cuentas para no residentes; **México sin confirmar** [NO VERIFICADO] | USD 25,000 (terceros) [NO VERIFICADO] | USD 0 en acciones en línea [MARKETING] | — | No hay paper trading en la API | Schwab Trader API (OAuth, requiere aprobación) | No detallado | Solo EE.UU. vía API |
| **Webull** | Opera en México vía Vifaru Casa de Bolsa (CNBV) + Webull Financial LLC (EE.UU.) [NO VERIFICADO, prensa] | No confirmado | USD 0 en acciones/ETFs de EE.UU. [NO VERIFICADO] | Se compran L1/L2 aparte | Hay entorno de prueba de OpenAPI [EVIDENCIA] | Webull OpenAPI: se pide desde una cuenta de **Webull US**. **No hay evidencia de OpenAPI para cuentas MX** [NO VERIFICADO] | No detallado | EE.UU.; HK/JP según la entidad |
| **moomoo / Futu** | **No**. Países soportados en 2026: EE.UU., Canadá, Singapur, Australia, Japón, Malasia, Nueva Zelanda [MARKETING oficial] | — | — | L1/LV3 de EE.UU. gratis "en promoción" [EVIDENCIA] | Sí, en OpenAPI (HK, EE.UU., A-shares) [EVIDENCIA] | Futu OpenAPI (Python, Java, C#, C++, JS) | Cuotas por activos (100 a 2,000 suscripciones) [EVIDENCIA] | HK, EE.UU., China A |
| **Saxo** | En jul-2024 dejó de aceptar clientes de varios países de LATAM (Brasil, Chile, Argentina, Uruguay…); **México no aparece en la lista, pero no está confirmado** [NO VERIFICADO] | Varía por entidad | Varía por entidad | Pago por bolsa | Sí, cuenta demo + entorno SIM de OpenAPI | Saxo OpenAPI (REST + streaming) | — | Muy amplio (incl. HKEX) |
| **GBM / Actinver / casas de bolsa MX** | Sí (son mexicanas, reguladas por la CNBV) | Bajo | Comisión % por operación (varía) | Por la plataforma | No | **Ninguna API pública para retail encontrada** | — | Acciones de EE.UU. vía **SIC** (BMV/BIVA) |

---

## 2. Detalle por broker

### 2.1 Interactive Brokers (IBKR)

**Elegibilidad para México**
- [EVIDENCIA] IBKR acepta cuentas de ciudadanos o residentes de todos los países, salvo los que están en listas de sanciones de la OFAC (o similares) o que considera de alto riesgo [1]. México no está sancionado.
- [NO VERIFICADO] Entidad: en los resultados no apareció un documento oficial que diga explícitamente qué entidad maneja a los residentes de México. Lo más probable es **Interactive Brokers LLC** (EE.UU.; FINRA CRD# 36418, SEC# 8-47257; cobertura SIPC de hasta USD 500k, con sublímite de USD 250k en efectivo) [2][3]. Se confirma en el formulario de apertura.
- [NO VERIFICADO] Depósito mínimo USD 0 (BrokerChooser, CompareBroker) [3]. [EVIDENCIA] Para suscribir y mantener datos en tiempo real se necesita la cuenta fondeada con **USD 500** más el costo de las suscripciones [6]. Para usar margen aplica el mínimo Reg T de USD 2,000 [9].
- [EVIDENCIA] **IBKR Lite no está disponible para México.** La página oficial en español dice que Lite es para cuentas individuales, conjuntas, IRA o trust de **residentes de EE.UU.** [4]. En agosto de 2025 se lanzó en Singapur y una página patrocinada menciona India [4b]. No hay evidencia de Lite para México, así que hay que planear con **IBKR Pro**.

**Comisiones de acciones de EE.UU. (IBKR Pro)** [EVIDENCIA] [5]
- **Fixed:** USD 0.005 por acción, mínimo USD 1.00 por orden, máximo 1% del valor de la operación. Ya incluye las tarifas de bolsa y regulatorias (salvo algunas tarifas de transacción que se trasladan, como la SEC fee en ventas y la FINRA TAF).
- **Tiered:** USD 0.0035 por acción hasta 300k acciones al mes, bajando hasta USD 0.0005 arriba de 100M. Mínimo USD 0.35 por orden y máximo 1%. **Aparte** se cobran tarifas de bolsa, clearing y regulatorias.
- Para un algo con órdenes chicas y frecuentes, **Tiered** suele salir más barato (mínimo de USD 0.35 contra USD 1.00).

**Datos de mercado en tiempo real (no profesional)** [EVIDENCIA, extractos de las páginas oficiales de precios y KB] [6][7]
- **Gratis:** streaming en tiempo real **no consolidado** (Cboe One + IEX) para acciones/ETFs de EE.UU. No es el NBBO. También incluye hasta 100 snapshots gratis al mes, 100 líneas simultáneas mínimas y datos diferidos (10-20 min) gratis.
- **US Securities Snapshot and Futures Value Bundle:** USD 10/mes, que se **exenta si generas ≥ USD 30 de comisiones al mes**. Es requisito para el siguiente bundle.
- **US Equity and Options Add-On Streaming Bundle:** **USD 4.50/mes** (no profesional; USD 125 para profesionales). Da streaming de NYSE (Network A), AMEX (Network B), NASDAQ (Network C) y OPRA, y sustituye los snapshots.
- Las redes NYSE/NASDAQ/AMEX sueltas en snapshot cuestan USD 1.50 cada una (USD 4.50 las tres).
- **Costo típico realista:** ~USD 14.50/mes (10 + 4.50), o USD 4.50/mes si llegas a USD 30 de comisiones.
- KRX y HKEX se cobran aparte, como suscripciones por bolsa. No pude extraer el precio exacto (la página dio 403).

**Paper trading** [EVIDENCIA, con contradicciones] [6][8]
- Cada cuenta real tiene una cuenta paper con su propio usuario. Permisos, datos y moneda base son espejo de la cuenta real.
- **¿Hace falta fondear?** Una página de IBKR dice que todas las cuentas reales deben estar fondeadas antes de habilitar el paper. Una respuesta de IBKR dice que con la cuenta creada pero sin fondear se puede usar el paper con **datos diferidos** (L1 e históricos, sin tick-by-tick ni L2). Además, **las cuentas de prueba (trial) no tienen acceso a ninguna API**. Conclusión práctica: hay que planear **abrir y fondear** la cuenta para tener paper con API.
- **Datos en paper:** los datos en tiempo real se comparten desde el usuario real (1 paper por usuario real). No se pueden consumir al mismo tiempo en ambas sesiones, y según el FAQ las dos sesiones deben correr en el mismo dispositivo para que el paper reciba datos en vivo.

**APIs** [EVIDENCIA] [10][11][12][13]
- **TWS API:** socket contra TWS o IB Gateway, que tiene que estar corriendo (Java). SDKs oficiales en Python, Java, C++, C# y VB; también hay `ib_async` / `ib_insync` de la comunidad. Es la API más completa.
- **Client Portal / Web API (REST + WebSocket):** para **clientes individuales**, la autenticación es con el **Client Portal Gateway** (un programa Java local) y un **login manual** con usuario, contraseña y 2FA. **OAuth 1.0a es solo institucional** y **OAuth 2.0 está en beta para organizaciones**. En agosto de 2025, IBKR dijo que el OAuth 2.0 para individuos "se está considerando" a futuro. No encontré evidencia de que ya exista en 2026.
- **Límites:**
  - TWS API: máximo **50 mensajes/s** del cliente hacia TWS, compartidos entre todos los clientes conectados. La fórmula vigente es (líneas de datos / 2) por segundo: con 100 líneas son 50/s.
  - Históricos (TWS): no repetir una solicitud idéntica en menos de 15 s; no más de 6 solicitudes del mismo contrato/bolsa/tipo en 2 s; **no más de 60 solicitudes en 10 minutos**; máximo 50 abiertas a la vez. BID_ASK cuenta doble.
  - Web API: **50 req/s global por usuario** (la doc actual; una página vieja decía 10 req/s). Con CP Gateway el tope es **10 req/s**. Por endpoint: snapshot 10 req/s, scanner 1 req/s, `/iserver/account/orders` y portafolio 1 req cada 5 s. Si te pasas recibes HTTP 429 y una posible "penalty box" de 10 min por IP.
  - **Cambio 2026-09:** el changelog de la Web API limita `/iserver/marketdata/history` a 10 req/s o 50 req/min, con 5 solicitudes concurrentes [12].
- **Fracciones:** existen para acciones/ETFs de EE.UU., Canadá y Europa (24,047 elegibles al 23-jul-2026). Según el FAQ, **por API solo vía FIX/CTCI, no por TWS API**. Esa info tiene más de un año; hay que revalidarla [14].

**Otros mercados desde la misma cuenta** [EVIDENCIA]
- **KRX (Corea):** IBKR lanzó acceso a acciones coreanas el **7 de mayo de 2026**: más de 1,800 valores, derivados, acceso por API y multimoneda. Quedan excluidos los residentes de Corea y los clientes de IBKR Japón e India. Un residente de México **sí sería elegible** según el comunicado [15]. Es un cambio relevante de 2026.
- **HKEX / Stock Connect (Northbound):** IBKR publica las tarifas de Shanghai/Shenzhen-HK Stock Connect. La prohibición de 2022 aplica solo a inversionistas de China continental; quien tenga prueba de residencia permanente fuera de China continental puede operar. No encontré confirmación 2026 específica para cuentas de IBKR LLC [16].
- También tiene la BMV.

**Cambio regulatorio relevante 2026 (aplica a todos los brokers de EE.UU.)** [EVIDENCIA] [9][17]
- FINRA Regulatory Notice 26-10 (20-abr-2026) **eliminó la regla de Pattern Day Trader y el mínimo de USD 25,000** y la sustituyó por "Intraday Margin Standards". Entró en vigor el **4-jun-2026**, con periodo de implementación hasta el **20-oct-2027**. IBKR avisa que tu cuenta puede seguir bajo PDT durante la transición. Para un algo intradía con poco capital esto importa mucho. En cuentas cash sigue aplicando la liquidación T+1 (free-riding).

### 2.2 Alpaca

- [EVIDENCIA] **Apertura a no residentes:** en oct-2025 Alpaca quitó el mínimo de USD 30,000 para no residentes (antes era beta por invitación) y ya se puede fondear desde USD 1. La KYC es internacional: Tax ID del país (RFC), un documento con foto y domicilio, y selfie [18][19]. La guía de no residentes (actualizada el 11-mar-2026) dice que da servicio a "195+ países", **excluye a Canadá** y pide contactar a soporte para confirmar el país [19].
- [NO VERIFICADO] **México:** la página oficial de países no trae lista (feb-2026) y remite a soporte [20]. La página "About" menciona México entre los países donde sus **partners** (Broker API) abrieron cuentas, por ejemplo **Bitso**, que lanzó acciones de EE.UU. en México con Alpaca en 2026 [21]. Ojo: eso es **Broker API** (B2B), no tu propia cuenta de la Trading API. Si Alpaca te acepta directamente, firmas el W-8BEN.
- **Trading API vs Broker API:** la Trading API es tu cuenta individual o de empresa con llaves de API propias; es la que aplica a Kike. La Broker API es para fintechs que abren cuentas a terceros.
- [EVIDENCIA] **Comisiones:** USD 0 en cuentas individuales cash autodirigidas que operan por API. Aplican tarifas regulatorias, y Alpaca puede cobrar si considera que el flujo "no es retail" [22]. La tabla de tarifas (BrokFeeSched, versión oct-2026) trae transferencias y wires, pero no pude leer el PDF.
- [EVIDENCIA] **Paper trading:** **gratis, sin fondear, solo con email y para cualquier país**. Da USD 100k simulados y se pueden crear varias cuentas paper. Solo recibe datos **IEX**; no simula slippage, dividendos ni comisiones de préstamo; ~10% de llenados parciales [23].
- [EVIDENCIA] **Datos de mercado** [24]:
  - **Basic (gratis):** tiempo real **solo IEX** (~2-3% del volumen), 30 símbolos por WebSocket, 200 llamadas/min; el histórico SIP tiene la restricción de los últimos 15 minutos.
  - **Algo Trader Plus: USD 99/mes**: SIP completo (CTA + UTP), WebSocket ilimitado, 10,000 llamadas/min, OPRA para opciones.
- [EVIDENCIA] **Límite de la Trading API:** 200 req/min por cuenta (paper y live se cuentan por separado) y HTTP 429 al excederlo. Elite permite hasta 1,000/min [25].
- La PDT aplicaba a no residentes; con la Notice 26-10, Alpaca ya documenta la nueva "Intraday Margin Rule" [9].
- Mercados: **solo EE.UU.** (acciones, ETFs, opciones y cripto). No tiene KRX ni HKEX.

### 2.3 Tradier
- [EVIDENCIA] Planes: Lite USD 0/mes con USD 0.35 por orden de acciones; Pro USD 10/mes con USD 0 en acciones y opciones; Pro Plus USD 35/mes. El wire internacional de salida cuesta USD 45 [26].
- [EVIDENCIA] Límites de API por token: 120 req/min en datos y estándar, 60 req/min en trading; en sandbox, 60 [27].
- [NO VERIFICADO] Elegibilidad: el centro de soporte exige ser ciudadano o residente permanente de EE.UU. y al mismo tiempo dice que abre cuentas en 150+ países. En 2021 anunció onboarding digital para 75 países, sin lista. **México sin confirmar** [28].

### 2.4 tastytrade
- [EVIDENCIA] Tiene cuentas internacionales individuales (margin/cash) y conjuntas; no acepta entidades. Se fondea con wire, ACH, cheque o stablecoins (USDC/USDT/PYUSD/RLUSD) [29].
- [EVIDENCIA] Comisiones (actualizadas el 30-jul-2026): USD 0 en acciones/ETFs más USD 0.0008/acción de clearing y tarifas regulatorias. Opciones: USD 1 por contrato al abrir (tope de USD 10 por pata) y USD 0 al cerrar [30].
- [EVIDENCIA] Open API REST/JSON con streaming, órdenes complejas (OTO/OCO/OTOCO) y servidor MCP open source [31].
- [NO VERIFICADO] **Si México es elegible:** la lista vive en el help center y no pude leerla. Pregúntalo a accounts@tastytrade.com.

### 2.5 Charles Schwab
- [NO VERIFICADO] Schwab One International abre cuentas desde international.schwab.com, con mínimo de **USD 25,000** según terceros. No pude confirmar que México esté en la lista de países (la página dio 403) [32].
- [NO VERIFICADO] La Schwab Trader API (OAuth) requiere una cuenta retail autodirigida de Schwab y aprobación del perfil de desarrollador. No hay evidencia oficial de que se habilite para cuentas internacionales ni de que tenga paper trading.
- No es buena opción para este proyecto: mínimo alto, sin paper trading y sin otros mercados.

### 2.6 Webull (México)
- [NO VERIFICADO, prensa] Webull compró Flink (nov-2023) y con ella Vifaru Casa de Bolsa (CNBV). Los pesos se custodian en Vifaru y los dólares en Webull Financial LLC [33].
- [EVIDENCIA] Webull OpenAPI existe (portales de EE.UU., HK, JP, AU y TH). En EE.UU. se pide abrir una **cuenta Webull US**, y los datos L1/L2 se compran aparte. Hay entorno de prueba con credenciales públicas [34].
- **No hay evidencia de OpenAPI para clientes de Webull México.** Si existiera, tendría la ventaja de una casa de bolsa mexicana (posible constancia fiscal). Vale la pena preguntarles directamente.

### 2.7 moomoo / Futu
- [MARKETING oficial] moomoo está disponible en 2026 en EE.UU., Canadá, Singapur, Australia, Japón, Malasia y Nueva Zelanda. **México no** [35].
- [EVIDENCIA] La Futu OpenAPI es muy buena técnicamente: SDKs en Python, Java, C#, C++ y JS; paper trading en HK, EE.UU. y A-shares; LV3 de EE.UU. gratis "en promoción"; cuotas de suscripción según activos [36]. Pero **no aplica a un residente de México**.

### 2.8 Saxo
- [NO VERIFICADO, prensa especializada] Desde el 1-jul-2024 Saxo dejó de aceptar nuevos clientes de varios países (Argentina, Brasil, Chile, Uruguay, Canadá…). **México no aparece** en las listas reproducidas, pero no está confirmado [37].
- Tiene OpenAPI (REST + streaming), un entorno SIM y una cobertura de mercados amplia. Sus comisiones y datos suelen ser más caros que IBKR. No es prioritario.

### 2.9 Casas de bolsa mexicanas y el SIC
- [NO VERIFICADO] **No encontré API pública para retail** en GBM, Actinver, Monex, Kuspit ni Bursanet. GBM usa la infraestructura de DriveWealth (2021) y tiene conexiones institucionales (Thomson Order Routing, GlobalX), pero no las expone a clientes [38]. Las conexiones FIX/DMA institucionales existen bajo contrato y no son viables para una persona física con capital chico.
- **SIC (Sistema Internacional de Cotizaciones):** permite comprar acciones/ETFs extranjeros listados en BMV/BIVA desde una casa de bolsa mexicana, pero en horario local, con liquidez menor y spreads más amplios. GBM+ opera trading de 07:30 a 13:30 h [38].
- **Fiscalidad (importa mucho):** [NO VERIFICADO, blogs fiscales; validar con contador y con el doc de impuestos del proyecto]
  - Por el art. 129 LISR, la ganancia en acciones de bolsas "reconocidas" (incluido el SIC) paga **ISR del 10% definitivo**. Las casas de bolsa mexicanas **calculan el costo promedio actualizado y emiten la constancia anual**, que el SAT ve [39].
  - Con un broker extranjero (IBKR, Alpaca, tastytrade…) **no hay constancia fiscal mexicana**. Tú calculas ganancias, inflación, tipo de cambio y dividendos (con acreditamiento de la retención de EE.UU. vía 1042-S). Hay debate sobre si aplica el 10% o la tasa progresiva para valores comprados fuera del SIC. Se menciona un criterio del SAT (37/ISR/N) a favor del 10% para emisoras listadas en el SIC aunque no se opere vía intermediario mexicano; **no lo verifiqué en la fuente** [39][40].
  - Ningún broker extranjero reporta "constancias" al SAT. EE.UU. no participa en el CRS, aunque existe intercambio bajo el acuerdo FATCA México-EE.UU. **[NO VERIFICADO en fuente oficial para este documento]** [40].

---

## 3. Recomendación

**Primaria: Interactive Brokers (IBKR Pro, comisión Tiered).**
- Es el único broker de la lista que **sí acepta residentes de México con evidencia oficial**, tiene **API madura** (TWS API con Python e IB Gateway en modo headless), paper trading de calidad con los mismos permisos y datos que la cuenta real, y **acceso a KRX (desde mayo 2026), HKEX/Stock Connect y BMV desde la misma cuenta**, lo que encaja con un "radar" multi-mercado.
- Costo bajo: USD 0.35 mínimo por orden en Tiered; datos completos de EE.UU. por ~USD 4.50-14.50 al mes; streaming Cboe One/IEX gratis para empezar.
- Desventajas a planear:
  1. Hay que **fondear** la cuenta para tener paper con API y datos en tiempo real (USD 500 mínimo para datos).
  2. La Web API para individuos requiere **login manual diario** con CP Gateway (sin OAuth), así que conviene usar la **TWS API + IB Gateway** (con IBC para reinicios, también con 2FA semanal).
  3. Hay que respetar el pacing de históricos (60 req/10 min); para backtesting masivo conviene otra fuente de datos.
  4. Sin constancia fiscal mexicana: hay que armar la contabilidad fiscal propia desde los reportes Flex Query.

**Respaldo / sandbox de desarrollo: Alpaca.**
- **Paper trading gratis, sin fondear y disponible desde México hoy**, con una API REST moderna y simple: ideal para prototipar la lógica del radar y la ejecución **antes** de fondear IBKR.
- Para operar en real: Alpaca ya abre a no residentes con USD 1 de mínimo, pero **hay que confirmar con support@alpaca.markets que México está habilitado**. Si lo está, es un buen respaldo para EE.UU. (sin comisión; datos IEX gratis o SIP a USD 99/mes). No cubre Corea ni Hong Kong.
- Ojo: el paper de Alpaca solo da datos IEX, que no son el NBBO. Los resultados de llenado son optimistas.

**Opciones a vigilar:** Webull México (si habilita OpenAPI para cuentas MX tendría la ventaja de la constancia fiscal mexicana) y tastytrade (si México es elegible: buena API y USD 0 en acciones). Descartados: moomoo (no acepta MX), Schwab (mínimo de USD 25k, sin paper en API) y las casas de bolsa MX (sin API).

**Siguientes pasos sugeridos (sin crear cuentas todavía):**
1. Confirmar a mano en ibkr.com: la entidad para México, la tabla de datos (incluidos KRX y HKEX) y si el paper requiere fondeo.
2. Escribir a Alpaca y a tastytrade preguntando por la elegibilidad de residentes de México.
3. Validar el tratamiento fiscal (10% art. 129 vs progresivo) con un contador antes de elegir entre broker extranjero y SIC.

---

## 4. Fuentes (consultadas el 2026-10-21, salvo que se indique otra fecha)

1. IBKR — Elegibilidad de cuentas (cuentas individuales; política de países). https://www.interactivebrokers.com/en/accounts/individual.php · https://www.interactivebrokers.com.sg/inv/en/main.php — [EVIDENCIA, vía extracto del buscador]
2. FINRA BrokerCheck — Interactive Brokers LLC, CRD 36418. https://brokercheck.finra.org/firm/36418 — [EVIDENCIA]
3. BrokerChooser — Interactive Brokers México (2025-2026). https://brokerchooser.com/es/broker-reviews/interactive-brokers-review/interactive-brokers-mexico ; CompareBroker https://comparebroker.io/brokers/is-interactive-brokers-legal-in-mexico — [NO VERIFICADO]
4. IBKR — ¿Por qué IBKR Lite? (ES). https://www.interactivebrokers.com/es/trading/why-ibkr-lite.php?menu=B — [EVIDENCIA, vía extracto]
   4b. Business Wire — IBKR Lite en Singapur, 12-ago-2025. https://www.businesswire.com/news/home/20250812055965/en ; Nasdaq (patrocinado) https://www.nasdaq.com/campaign/sponsored/interactive-brokers/trade-like-a-pro.html — [MARKETING]
5. IBKR — Commissions Stocks (Fixed/Tiered/Lite). https://www.interactivebrokers.com/en/pricing/commissions-stocks.php · https://portal.interactivebrokers.com/en/pricing/commissions-stocks.php ; IBKR Fact Sheet (datos al 23-jul-2026) https://www.interactivebrokers.com/en/general/about/ibkr-fact-sheet.php — [EVIDENCIA, vía extracto]
6. IBKR — Market Data Pricing y KB "Subscription considerations for U.S. market data (Non-Professionals)". https://investors.interactivebrokers.com/en/index.php?f=14193 · https://ibkb.interactivebrokers.com/fr/node/2840 · https://www.interactivebrokers.com/campus/trading-lessons/requesting-market-data/ — [EVIDENCIA, vía extracto]
7. IBKR — Market Data Sharing. https://www.interactivebrokers.com/docs/general/market-data-subscriptions/market-data-users/market-data-sharing — [EVIDENCIA]
8. IBKR — FAQ de datos en paper / Using a Paper Account (Web API) / Paper Trading Account. https://www.ibkrguides.com/kb/en-us/article-1719.htm · https://www.interactivebrokers.com/docs/web-api/authentication/paper · https://www.ibkrguides.com/clientportal/papertradingaccount.htm — [EVIDENCIA, vía extracto]
9. IBKR — Stock Margin Requirements (aviso de cambios PDT / IMD); Alpaca — The Intraday Margin Rule. https://www.interactivebrokers.com/en/trading/margin-stocks.php · https://docs.alpaca.markets/us/docs/the-intraday-margin-rule — [EVIDENCIA]
10. IBKR — TWS API: Historical Data Limitations. https://interactivebrokers.github.io/tws-api/historical_limitations.html — [EVIDENCIA, leída directo]
11. IBKR — TWS API Pacing Limitations (50 msg/s; líneas/2). https://www.interactivebrokers.com/docs/tws-api/doc/pacing-limitations/introduction · https://interactivebrokers.github.io/tws-api/introduction.html — [EVIDENCIA, vía extracto]
12. IBKR — Web API Pacing Limitations y changelog 2026-09-09. https://www.interactivebrokers.com/docs/web-api/trading/usage-and-availability/pacing-limitations · https://www.interactivebrokers.com/docs/web-api/changelog/2026/9/9 — [EVIDENCIA, vía extracto]
13. IBKR — Trading Web API (autenticación de individuos con CP Gateway; OAuth). https://www.interactivebrokers.com/campus/ibkr-api-page/web-api-trading/ · https://www.interactivebrokers.com/campus/trading-lessons/launching-and-authenticating-the-gateway/ — [EVIDENCIA, vía extracto]
14. IBKR — Fractional Trading / FAQ. https://www.interactivebrokers.com/en/trading/fractional-trading.php · https://www.ibkrguides.com/kb/en-us/fractional-share-trading.htm — [EVIDENCIA, vía extracto]
15. IBKR — "Interactive Brokers Launches Access to Korean Equities" (comunicado del 7-may-2026). https://www.interactivebrokers.com/en/general/about/mediaRelations/5-7-26.php · https://www.interactivebrokers.com.hk/en/trading/krx-exchange.php — [EVIDENCIA/MARKETING]
16. IBKR — Stock Connect Northbound Fees y China Connect KB. https://www.interactivebrokers.com/en/accounts/fees/SEHKNTL-Fees.php · https://www.ibkrguides.com/kb/en-us/article-4592.htm — [EVIDENCIA]
17. FINRA — Regulatory Notice 26-10 (publicada el 20-abr-2026). https://www.finra.org/rules-guidance/notices/26-10 — [EVIDENCIA, leída directo]
18. Alpaca — "Is Alpaca available outside the US?" (oct-2025). https://alpaca.markets/support/is-alpaca-available-outside-the-us — [EVIDENCIA, leída directo]
19. Alpaca — "How to Open a Live Trading Account as a Non-US Resident" (actualizado el 11-mar-2026). https://alpaca.markets/learn/live-trading-account-non-us — [EVIDENCIA, leída directo]
20. Alpaca — Countries Alpaca is available (feb-2026). https://alpaca.markets/support/countries-alpaca-is-available — [EVIDENCIA, sin lista]
21. Alpaca — About; resumen de Bitso + Alpaca en México (feb-2026). https://alpaca.markets/about · https://www.plushcap.com/companies/alpaca/blog/summaries/2026/02 — [MARKETING / NO VERIFICADO]
22. Alpaca — Disclosures (commission-free) y BrokFeeSched (oct-2026). https://alpaca.markets/disclosures · https://files.alpaca.markets/disclosures/library/BrokFeeSched.pdf — [EVIDENCIA]
23. Alpaca Docs — Paper Trading. https://docs.alpaca.markets/docs/paper-trading — [EVIDENCIA, leída directo]
24. Alpaca Docs — About Market Data API (planes Basic y Algo Trader Plus). https://docs.alpaca.markets/docs/about-market-data-api — [EVIDENCIA, leída directo]
25. Alpaca Support — límite de llamadas a la API; foro oficial (respuestas del staff). https://alpaca.markets/support/usage-limit-api-calls · https://forum.alpaca.markets/t/429-rate-limit-exceeded-when-creating-orders/14120 — [EVIDENCIA / NO VERIFICADO (foro)]
26. Tradier — Pricing. https://tradier.com/individuals/pricing — [EVIDENCIA, leída directo]
27. Tradier Docs — Rate Limiting. https://docs.tradier.com/docs/rate-limiting — [EVIDENCIA, leída directo]
28. Tradier — Soporte (requisitos) y comunicado de 75 países (6-jul-2021). https://support.tradier.com/are-there-any-requirements-to-open-an-account-at-tradier-brokerage · https://www.tradier.com/company/press/tradier-brokerage-announces-a-new-digital-onboarding-process-for-customers-of-75-countries-to-enhance-the-experience-for-the-global-active-trading-community-and-its-marketplace-of-platforms — [EVIDENCIA contradictoria]
29. tastytrade — International Accounts. https://tastytrade.com/learn/accounts/account-types/international-account/ · https://support.tastytrade.com/support/s/solutions/folders/43000342967 — [EVIDENCIA]
30. tastytrade — Commissions & Fees (actualizado el 30-jul-2026). https://tastytrade.com/commissions-and-fees/ · https://tastytrade.com/pricing/ — [EVIDENCIA]
31. tastytrade — Developer portal (Open API). https://developer.tastytrade.com/ — [EVIDENCIA, leída directo]
32. Brokerage-Review — Schwab para no ciudadanos; Schwab Pricing Guide (abr-2026). https://www.brokerage-review.com/investing-firm/foreigner/charles-schwab-for-non-us-citizens.aspx · https://www.schwab.com/public/schwab/nn/agreements/schwab_pricing_guide_for_individual_investors.html — [NO VERIFICADO / EVIDENCIA parcial]
33. Expansión (28-nov-2023), Finance Magnates, Rankia (2026). https://expansion.mx/mercados/2023/11/28/webull-flink-vifaru-casa-de-bolsa · https://www.financemagnates.com/forex/webull-enhances-presence-in-mexico-with-flink-acquisition/ · https://www.rankia.mx/blog/forex-mexico/5706009-analisis-webull — [NO VERIFICADO]
34. Webull Developer — About Webull OpenAPI. https://developer.webull.com/apis/docs/about-open-api · https://developer.webull.hk/apis/docs/about-open-api — [EVIDENCIA]
35. moomoo — "Moomoo Available Countries" (2026). https://www.moomoo.com/us/learn/moomoo-available-countries — [MARKETING oficial]
36. Futu OpenAPI — Introduction y Authorities/Quota. https://openapi.futunn.com/futu-api-doc/en · https://openapi.futunn.com/futu-api-doc/en/intro/authority.html — [EVIDENCIA, leída directo]
37. FX News Group — Saxo cambia su presencia por país (jun-2024). https://fxnewsgroup.com/forex-news/retail-forex/saxo-bank-informs-its-partners-about-changes-to-country-presence/ — [NO VERIFICADO]
38. Business Wire — DriveWealth + GBM (14-oct-2021); Rankia GBM. https://www.businesswire.com/news/home/20211014005323/en/ · https://www.rankia.mx/casas-de-bolsa/gbm — [MARKETING / NO VERIFICADO]
39. Rankia — "Qué impuestos pagas al vender acciones/ETFs en México"; IDC Online (3-mar-2025); Expansión (9-mar-2026). https://www.rankia.mx/blog/como-comenzar-invertir-bolsa/7335308-que-impuestos-pagas-vender-acciones-etfs-mexico · https://idconline.mx/fiscal-contable/2025/03/03/como-pagar-impuestos-de-una-inversion-en-acciones · https://expansion.mx/finanzas-personales/2026/03/09/ganancias-bolsa-de-valores-impuestos-asi-se-calcula-isr — [NO VERIFICADO]
40. Praxium Consultores — cuentas en el extranjero; Rankia — cómo declarar inversiones en el extranjero. https://praxiumconsultores.com/blog/que-pasa-si-tengo-cuenta-en-el-extranjero-y-no-la-declaro · https://www.rankia.mx/blog/como-comenzar-invertir-bolsa/3433019-como-declarar-ingresos-inversiones-extranjero — [NO VERIFICADO]
