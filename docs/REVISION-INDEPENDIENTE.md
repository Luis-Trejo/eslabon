# Revisión independiente (red team) — radar-mercados

> 2026-10-21 · Revisor adversarial, no autor. Leí README, PROGRESS, VISION, INVESTIGACION-MERCADOS, FUENTES-Y-HORIZONTES,
> FUNCIONAL, CONOCIMIENTO, ARQUITECTURA, PLAN, `universo-ia-v0.csv`, `research/horizontes/` (script y resultados),
> las notas `investigacion/01-12` (completas las 06, 08, 09, 10, 11, 12; parciales 01-05, 07) y
> `scripts/archivar/README.md`. Verifiqué en web los precios de nube y varias afirmaciones (fuentes al final, con fecha).
> No modifiqué ningún documento ni hice commits. Lo que está bien lo digo en una línea; el espacio va a lo que está mal
> o frágil.

## Veredicto en 5 líneas

1. La investigación es seria y honesta: la mejor parte del proyecto es que **ya documentó que casi nada tiene evidencia
   vigente** y que el backtest no predice (Quantopian R² 0.02). El problema es que el plan no actúa del todo en
   consecuencia: los criterios de salida son estadísticamente inalcanzables o vacíos, y la tesis central sigue sin un
   enunciado que la pueda refutar.
2. **Con 270-1,100 USD el proyecto no puede ser rentable en dinero** ni con una ventaja real: solo la nube barata ya
   cuesta 20-50 % anual del capital; con datos de pago, 75-300 %. Hay que plantearlo como **laboratorio y aprendizaje
   con cuota fija**, con un capital de equilibrio del orden de 6-20 mil USD para que algún día tenga sentido en dinero.
3. **H-IA tiene un sesgo de retrospección estructural**: el universo de 184 tickers y el grafo se armaron con lo que se
   sabe en 2026 de quién ganó (CRWV, IREN, OKLO, VRT…). Un backtest 2019-2026 sobre ese universo tiene look-ahead en la
   selección, aunque cada arista lleve fecha.
4. **El escenario B solo es honesto como prueba de dos semanas en backtest** (Alpaca minuto 2016-2026, con el spread
   pesimista), antes de construir una sola línea de la capa en vivo. Hay además dos restricciones operativas no
   consideradas: las fracciones de Alpaca no admiten órdenes de cierre (CLS/OPG) y la orden CLS se corta a las 15:50.
5. La arquitectura local-first sigue siendo correcta en espíritu; al ir a nube cambian **dónde vive la verdad** (object
   storage), **la concurrencia** (DuckDB es de un solo escritor) y **el costo base** (ya no hay fase a 0 USD).
   Recomendación: R2 + VM chica de 2-4 GB + jobs efímeros; GPU casi no hace falta (< 5 USD al año).

---

## Tabla de hallazgos

Severidad: **Alta** = cambia una decisión o invalida un criterio · **Media** = frágil, corregir antes de construir ·
**Baja** = detalle o higiene.

| # | Tema | Sev. | Hallazgo | Evidencia / razón | Recomendación concreta |
|---|---|---|---|---|---|
| 1 | Tesis H-REG | **Alta** | H-REG ("2023-2026 se comporta distinto de pre-2020") **no es falsable como está**: cualquier diferencia en cualquier métrica del "tablero de qué cambió" la confirma, y la no estacionariedad es el estado normal de los mercados. Es trivialmente cierta y no da ventaja por sí sola | FUNCIONAL §6.3: "cada experimento reporta por régimen" + tablero abierto de métricas. Sin umbral, sin corrección por número de métricas, sin predicción prohibida | Reescribir H-REG como **predicción operativa**: "un modelo ajustado solo con 2023-2026 le gana fuera de muestra (neto) al mismo modelo ajustado con 2010-2026". Pre-registrar **5 métricas fijas**, prueba de quiebre estructural con bootstrap e IC, corrección de Bonferroni. Si no gana, **se apaga la regla de ponderar años recientes** |
| 2 | Contradicción VISION | **Alta** | Las premisas "el enemigo #1 es el sobreajuste" y "ponderar/validar con datos recientes" se contradicen sin regla de desempate: menos datos = más sobreajuste. Hoy se resuelve por intuición ("la tesis es casi segura") | VISION §3; FUNCIONAL §6.3 ("la validación pondera los años recientes"); nota 10 §D.3 reconoce ~36 eventos en 2023-2026 | Tratar la "recencia" como **un hiperparámetro pre-registrado** (vida media), probado en ambas direcciones y contado como un intento más. Nunca como supuesto por defecto |
| 3 | Sesgo de retrospección en el universo H-IA | **Alta** | `universo-ia-v0.csv` y las aristas semilla se construyeron con conocimiento de 2026 (quién resultó ser "cadena de la IA": exmineras, SMR, enfriamiento). Un backtest 2019-2026 sobre ese universo tiene **look-ahead en la selección** aunque cada arista tenga `valid_from`; la liquidez/tamaño además son "de memoria" | Nota 12 §E y §F.1; CSV: VRT, OKLO, IREN, CIFR, WULF, POWL… ninguno era "IA" en 2021 | Universo **point-in-time** por reglas mecánicas (p. ej. membresía histórica de SMH/SOXX/XSD/GRID/XLU y menciones en 8-K/Benzinga en la fecha), no lista curada. La lista curada sirve solo **hacia adelante** (paper). Marcar todo resultado sobre el CSV actual como "con sesgo de selección" |
| 4 | Poder estadístico de H-IA | **Alta** | Con ~36 eventos en 2023-2026 y EE de ~0.4 % en el CAR de 1 día (cifra de la nota 10), solo se detectan efectos ≥ 0.8 % por evento; la literatura dice que lo que queda es de 0.1-0.3 %/día. Y H-IA1…H-IA6 × nodos × horizontes son **cientos de pruebas implícitas** | Nota 10 §D.3 (advertencia de poder); §C (efectos mensuales de 0.6-0.8 %, que decaen) | Empezar por la hipótesis con **más eventos**: H-IA1 (TSMC mensual desde 1999 ≈ 320 eventos, y 6-K con hora exacta), después H-IA5 (filtro de riesgo). H-IA3/H-IA4/H-IA6 solo con universo PIT y **hacia adelante**. Declarar por adelantado el tamaño mínimo de efecto detectable de cada prueba |
| 5 | Criterio DSR > 0.95 | **Alta** | Con la rueda semanal (≈ 40-50 hipótesis/año más variantes) el número de pruebas sube a cientos. Con N = 50 pruebas y 3 años de datos diarios, el Sharpe máximo esperado por puro azar es ≈ 1.3 y para DSR > 0.95 harían falta Sharpes ≈ 2+; con 10 años y N = 50, ≈ 1.2. **Contradice** "Sharpe realista 0.3-0.7" y "backtest > 1.5 = sospechoso". Tal como está, el criterio no lo pasa ninguna estrategia honesta (aprox. con la fórmula de Bailey-López de Prado; verificar con el módulo `validacion/`) | PLAN fase 2 criterios; INVESTIGACION §4 expectativas; nota 08 A.2 | (a) **Presupuesto de pruebas** explícito: ≤ 10-12 familias pre-registradas por año, variantes contadas dentro de la familia. (b) DSR como **filtro** (> 0.5-0.8) y no como veredicto; el veredicto lo da paper + holdout. (c) Publicar en cada reporte el Sharpe mínimo que exigiría el DSR dado N y T, para que Kike vea si la meta es alcanzable |
| 6 | Holdout "de una mirada" | **Alta** | Es **un** periodo (oct-2025 a oct-2026) que verán **todas** las hipótesis de la rueda: deja de ser holdout a la segunda hipótesis. Además, un IC de Sharpe a 12 meses es ± 1-2: "el Sharpe del holdout cae dentro del IC del walk-forward" lo pasa casi cualquier cosa | PLAN fase 2; ARQUITECTURA §5 | Holdout **por familia de hipótesis** y rotatorio (nested), o reemplazarlo por paper hacia adelante como única "mirada". Sustituir el criterio de IC por uno con dientes: signo correcto del retorno neto y rotación/costos dentro de lo modelado |
| 7 | Criterios de paper (fase 3) | Media | 60 sesiones **no validan ventaja**; validan plomería. "Retorno dentro del IC" con 60 días es vacío. PLAN dice que "la confirmación fuera de muestra llega con la fase 3": sobrevendido | PLAN fase 3; nota 09 §2.2 (Gao: 1.8 pb/trade ⇒ t = 2 pide ≈ 200 sesiones si el efecto sigue entero; ≈ 800 si decayó a la mitad) | Decir explícitamente que fase 3 mide **paridad y operación** (correlación ≥ 0.9, deslizamiento ≤ 1.5×, 0 violaciones), y que la decisión de dinero real es una decisión de **presupuesto de aprendizaje**, no de evidencia de alfa |
| 8 | Criterio de muerte de H-ID1/H-ID2 | Media | "Tras ~120 sesiones t < 2 ⇒ muere" mata el efecto aunque exista (potencia ≈ 30-50 %); y si no lo mata, no sabes nada | Cálculo: σ de 30 min en SPY ≈ 12-13 pb (de 1.8 pb/min del estudio), efecto esperado 1-2 pb ⇒ SR por trade 0.07-0.14 ⇒ 200-800 sesiones | La prueba primaria de B es el **backtest 2016-2026 con minuto de Alpaca (≈ 2,500 sesiones)** con el spread de Abdi-Ranaldo y 1 pb de deslizamiento; el paper solo verifica ejecución. Si el backtest no da t ≥ 3 neto, B se archiva **antes** de construir la capa en vivo |
| 9 | Economía del capital chico | **Alta** | Costos fijos razonables en nube: 15-30 USD/mes sin datos de pago, 65-80 con Massive+EODHD. Fondeo: Alpaca "Local Currency Transfer" 1.5 % (tope 40 USD) **solo lista países de Europa/Canadá/UK**; México cae en wire internacional (banco MX 25-50 USD + spread 1-2 %). Impuestos 10 % sobre ganancia (SIC). Punto de equilibrio (ver §Economía): con 1,100 USD hay que ganar **22 %/año solo para pagar 20 USD/mes**; con 270 USD, 89 %. Con datos de pago: 76 % y 311 % | Precios verificados (R2, Lightsail, DO, Hetzner); Alpaca support page de CurrencyCloud; INVESTIGACION §5 y §8b | Reencuadrar: **5-20 mil MXN es cuota de aprendizaje, no capital de inversión**. Fijar un **tope anual de gasto total** (p. ej. 600-1,000 USD) y medir el éxito en evidencia/plataforma. El capital de equilibrio para una ventaja neta realista de 3-5 %/año es **≈ 6 mil USD (sin datos de pago) a ≈ 20 mil USD (con datos)** |
| 10 | Riesgo de régimen / concentración | **Alta** | Todo el programa H-IA apuesta a un solo tema; el propio proyecto cita que tras +100 % en 2 años la probabilidad de caer 40 % es 53 % (GSY). El gestor de riesgo topa por posición (20 %/5 %) pero **no por tema/sector ni por correlación**; un día tipo DeepSeek pega a L1-L11 a la vez | Nota 10 §C (Bubbles for Fama); nota 12 §A.15 (DeepSeek); ARQUITECTURA §7 | Agregar al gestor: **exposición máxima por tema** (p. ej. 40 % a "cadena IA"), límite por correlación realizada y H-IA5 como interruptor **desde el día 1**. Núcleo-satélite (nota 11 §C.3): el grueso en SPY, satélite chico para hipótesis. Hoy no está en PLAN |
| 11 | Estudio de horizontes: fórmula | Baja | p* = ½ + c/(2·E\|r\|) es correcta para lo que dice (ganancias y pérdidas simétricas del tamaño del movimiento medio, captura del 100 % del movimiento). Pero es un **techo optimista**: ninguna estrategia captura todo \|r\| de la ventana, usa la media (cola gorda) y no la mediana, y toma el spread del emisor, no el de Abdi-Ranaldo que el mismo script estima 2-4× mayor | `medir.py` l.146-172; `resultados.md` | Publicar las tablas también con el spread Abdi-Ranaldo y con captura del 50 % del movimiento; eso convierte "15 min-1 h factible" en "1 h-1 día factible", que es lo que de verdad sostiene la evidencia |
| 12 | Estudio de horizontes: muestra | Media | Los 28 días de minuto (sept-oct 2026) implican σ intradía de SPY ≈ 0.44 %/día (≈ 7 % anual): **régimen muy tranquilo**. Las filas diarias usan 10 años (incluye 2020 y 2022). Las dos mitades de la tabla no son comparables; faltan deslizamiento, gaps en stops, fills de subasta, y el feed gratis de Alpaca es **IEX, no SIP** | `medir.py` (yfinance 1m, 4 × 7 días); FUENTES-Y-HORIZONTES §5 advertencia 5 | Rehacer el estudio con minuto de Alpaca 2016-2026 (gratis) cuando exista el conector, por régimen (VIX terciles). Hasta entonces, etiquetar las conclusiones intradía como "régimen de baja volatilidad, mejor caso" |
| 13 | Escenario B: restricciones de Alpaca no consideradas | **Alta** | (a) **Las órdenes fraccionarias no admiten CLS ni OPG**: con 270-540 USD no compras 1 SPY (≈ 769 USD) ⇒ salida de H-ID1 a mercado antes del cierre, pagando spread + deslizamiento, no en la subasta como supone Gao. (b) **CLS se rechaza después de las 15:50 ET**: el "cierre forzoso 15:50" de FUNCIONAL llega tarde. (c) Tiempo real gratis = IEX (≈ 2-3 % del volumen): válido para SPY/QQQ, no para los P1 del universo | docs.alpaca.markets "Orders at Alpaca" (consultado hoy); FUNCIONAL §5; INVESTIGACION §8b | B solo con **SPY/QQQ en acciones enteras** (⇒ capital mínimo ≈ 800-1,000 USD, o QQQ a ≈ 600) y CLS enviada a las 15:45. Si Kike va con 5-10 mil MXN, B es paper-only por construcción |
| 14 | Escenario B: qué lo mata barato | Media | Hoy B arrastra una capa casi-tiempo-real, un reloj intradía y reglas T+1 sin haber comprobado nada | FUNCIONAL §7 iteraciones 2 y 4 | Criterio de muerte previo a cualquier construcción en vivo: backtest de 2 semanas (hallazgo 8). Segundo criterio: si Alpaca contesta que no acepta México, B muere como escenario de dinero y queda como ejercicio |
| 15 | Alpaca México | **Alta** | El pendiente #1 lleva todo el día sin acción y de él dependen B entero y el camino barato de A. Costo de resolverlo: un correo | INVESTIGACION §9 #1; PROGRESS | Escribir hoy a support@alpaca.markets (cuenta real + datos). Mientras no haya respuesta, todo backtest de B se etiqueta "sin broker viable" |
| 16 | Rueda semanal y conteo | Media | "Una hipótesis por semana" produce 40-50 familias/año; cada una con variantes razonables. El conteo de intentos lo lleva **el mismo agente que propone y corre** las hipótesis: conflicto de interés benigno pero real (tendencia a "iterar" en vez de archivar) | FUNCIONAL §1-2; ARQUITECTURA §5 | El registro de pre-registros vive en git, firmado por commit **antes** de tocar datos, y solo Kike puede cerrar una familia. Cadencia: una familia cada 2-4 semanas; la "semana" es para el reporte, no para abrir hipótesis nuevas |
| 17 | Prioridades de fuentes | Baja | P0/P1 tienen sentido. Falta una fuente barata y crítica: **membresía histórica de ETFs sectoriales/temáticos** (holdings diarios de SMH/SOXX/XSD/GRID/XLU/IGV), que resuelve el hallazgo 3 a costo 0 (los emisores publican el archivo cada día; hay que archivarlo desde ya, como Taiwán). LanceDB/vectores: sobra en 2026-2027 | CONOCIMIENTO §3; nota 12 §B | Archivador diario de holdings de ~10 ETFs (mismo patrón que Taiwán). Quitar vectores del alcance hasta que una hipótesis los pida |
| 18 | Look-ahead con LLM | Baja | Bien tratado (solo hacia adelante, FinBERT/LM como base, `model_cutoff`). Un hueco: el **propio agente que diseñó la taxonomía y el grafo** tiene corte de conocimiento 2026: la taxonomía de 15 eventos también es retrospectiva | CONOCIMIENTO §5.3; nota 10 §D.2 | Congelar la taxonomía v0 y evaluarla solo hacia adelante; cualquier evento nuevo entra como `OTHER_IA` hasta la revisión trimestral |
| 19 | Grafo de 112 nodos | Media | Para una persona con tiempo intermitente, 112 nodos + 45 aristas curadas + 20 series es un proyecto de datos en sí mismo y no lo usa ninguna hipótesis de la fase 2 | Nota 12 §E y §F.10 | Arrancar con **≤ 25 nodos** (los que usan H-IA1 y H-IA5) y las aristas `etf_member` automáticas. Crecer solo por `owner_hypothesis` (regla que ya existe en la nota 10 y la 12 rompe) |
| 20 | Prompt injection | Media | La mitigación "texto externo = dato" es necesaria, no suficiente. La superficie real hoy es **el agente de desarrollo con herramientas y acceso a la web** (ya encontró texto oculto en la página de DTCR), no el clasificador batch | Nota 12 §F.9; CONOCIMIENTO §2 | (a) Clasificadores con salida **enum/JSON validado** y sin herramientas. (b) Sesiones de investigación web del agente **sin credenciales ni permisos de escritura** sobre `src/` ni el lakehouse. (c) Nunca pasar texto externo a un agente que pueda emitir órdenes |
| 21 | Credenciales en nube | Media | El diseño asume variables de usuario de Windows. En una VM/Lambda cambia: archivo de entorno solo-root o secretos gestionados; llaves de paper y de real **nunca en la misma máquina**; el candado `RADAR_LIVE` en una VM siempre encendida pierde el "Kike la pone en su sesión" | ARQUITECTURA §8-9 | Paper en la VM; **real solo desde la PC de Kike** (o VM aparte creada para el escalón), con llaves distintas. Secretos: `systemd` credentials o AWS Secrets Manager; rotación al cambiar de fase |
| 22 | Archivador de Taiwán | Baja | Términos respetados (OpenAPI es la vía consentida; ritmo mínimo). Riesgos: sin respaldo, en un disco con 32 GB libres, y es un proceso huérfano fuera de la arquitectura | `scripts/archivar/README.md` | Hoy mismo: `rclone` a R2 (10 GB gratis) o a un disco externo. Backfill: opción (b) IR por empresa para la canasta de ~10, no pedir permiso masivo |
| 23 | PC de Kike | Media | 32.5 GB libres de 1.86 TB y 7.7 GB de RAM libre: riesgo de corrupción de git/archivos y de que la tarea programada falle por disco lleno antes de migrar | Contexto del encargo | Liberar ≥ 100 GB antes de cualquier instalación; mover `data/` fuera de C: o a la nube primero |
| 24 | DuckDB / DuckLake | Baja | DuckDB 2.0.0 LTS salió hoy (confirmado en duckdb.org/news). DuckLake 1.0 es estable desde abr-2026 (spec 1.0 con DuckDB 1.5.2): el "spike" es de menor riesgo de lo que ARQUITECTURA asume. Lo que sí es riesgo: **DuckDB es de un solo escritor** y en nube habrá 3 procesos (job A, loop B, Streamlit) | ARQUITECTURA §3; duckdb.org; ducklake.select | Parquet append-only como verdad; DuckLake con catálogo SQLite/Postgres o DuckDB solo lectura en los consumidores; `ops.*` en SQLite WAL (o Postgres chico), no en el `.duckdb` compartido. Fijar 1.5.6; 2.0 tras 1-2 parches |
| 25 | PLAN: costo "0" de fases 1-2 | Baja | Con nube ya no hay fase a 0 USD; el criterio "Costo de la fase: 0 USD" de la fase 1 queda falso | PLAN fase 1 | Cambiar por "≤ 25 USD/mes" y llevar un acumulado de gasto en PROGRESS |
| 26 | Fiscal: SIC y ETFs | Media | La estrategia de dinero real "prefiere SIC" pero 15 de los 112 P0+P1 no están y los ETFs son zona gris; además **ningún ETF temático** del grafo tiene certeza fiscal. Si el contador dice que los ETFs vía broker extranjero son acumulables, la ventaja del 10 % desaparece para la mitad del universo | INVESTIGACION §6; nota 12 §E | Llevar al contador **antes de la fase 2**, no antes de la 4: la respuesta cambia qué instrumentos vale la pena backtestear |

---

## Economía: punto de equilibrio aproximado

Supuestos (verificados hoy donde se indica): VM 2-4 GB 12-24 USD/mes (Lightsail/DO 12 USD con 2 GB; Lightsail 24 USD
con 4 GB; Hetzner CPX22 EU 19.99 EUR con 4 GB); object storage ≤ 3 USD; LLM batch ≤ 2 USD; datos de pago 49 USD
(Massive Starter + EODHD) solo si se aprueban. Fondeo único: wire internacional desde banco MX 25-50 USD + spread 1-2 %
(Alpaca no lista a México en "Local Currency Transfers"). Impuesto: 10 % sobre ganancia si es SIC.

| Escenario de costo fijo | USD/año | Capital 270 | Capital 540 | Capital 1,100 |
|---|---|---|---|---|
| Mínimo (VM 12 + R2 3 + LLM 2 ≈ 17-20 USD/mes) | ≈ 240 | **89 %/año** solo para empatar | 44 % | 22 % |
| Cómodo (VM 24 + R2 + LLM ≈ 30 USD/mes) | ≈ 360 | 133 % | 67 % | 33 % |
| Con datos de pago (≈ 70-80 USD/mes) | ≈ 840-960 | 311-356 % | 156-178 % | 76-87 % |

A eso súmale el fondeo (5-20 % del capital en el escalón de 5 mil MXN) y el 10 % de ISR sobre lo que ganes.

**Capital de equilibrio** para una ventaja neta realista de 3-5 %/año sobre SPY: ≈ **5-8 mil USD** sin datos de pago y
≈ **17-30 mil USD** con datos de pago (≈ 90-550 mil MXN). Conclusión: hasta ese capital el objetivo correcto es
**validación y aprendizaje con tope de gasto**; la "ganancia" es el conocimiento de si existe ventaja y una plataforma
reproducible. Esto no es pesimismo: es lo que ya dicen los números del propio proyecto, puestos juntos.

---

## Arquitectura recomendada (nube, ≤ 30-50 USD/mes al inicio)

### Qué sigue valiendo del borrador local-first

- Parquet zstd como formato, DuckDB como motor, bronze inmutable → silver → gold como **convención de carpetas**,
  point-in-time bitemporal, motor vectorizado propio con paridad, gestor de riesgo determinista antes del modelo,
  MLflow con conteo de intentos, Telegram/ntfy, Streamlit. Todo eso es independiente de dónde corra.
- La lección "nada gestionado de nicho" (FinSpace) sigue: formatos abiertos, S3-compatible, portable.

### Qué cambia al ir a nube

1. **La verdad vive en object storage**, no en el disco de una máquina. La VM es desechable; se reconstruye desde el
   bucket + git. Esto además resuelve el respaldo del archivo de Taiwán.
2. **Concurrencia**: un job nocturno (A), un proceso en sesión (B), un tablero y el agente de desarrollo tocarán los
   datos. DuckDB no admite dos escritores: Parquet append-only + catálogo (DuckLake sobre SQLite/Postgres) o un solo
   proceso escritor; `ops.*` en SQLite WAL.
3. **Costo base > 0 desde la fase 1** y **secretos** fuera de variables de usuario de Windows.
4. **Latencia a Alpaca**: irrelevante para A; para B (decisiones a las 9:35/15:30/15:45) cualquier región de EE.UU. o
   incluso Europa (≈ 100 ms) sobra.
5. **Cómputo pesado y GPU bajo demanda**, no permanente: el lakehouse diario (1-2 GB) y el minuto de 2 ETFs (≈ 2 M
   filas) caben en 2-4 GB de RAM con DuckDB en modo disco. La GPU solo serviría para clasificar un backfill de
   ≈ 360 k titulares (2015-2026 de Benzinga) con FinBERT: en CPU son ~2 h; en una RTX 4090 de RunPod (0.34 USD/h,
   community) son minutos. Presupuesto anual de GPU: **< 5 USD**. Haiku en batch para clasificar titulares nuevos: centavos.

### Tres opciones comparadas

| | **Opción 1 · VM chica + R2 (recomendada)** | **Opción 2 · Serverless programado** | **Opción 3 · Oracle Always Free + R2** |
|---|---|---|---|
| Almacenamiento | Cloudflare R2 Standard: 0.015 USD/GB-mes, **egress gratis**, 10 GB gratis; IA 0.01 | Igual: R2 (o S3 si todo va en AWS, 0.023 + egress) | R2 (el object storage de Oracle Free es 20 GB y se borra si expira el trial) |
| Cómputo diario (A) | Lightsail/DO 2 GB 12 USD o Lightsail 4 GB 24 USD (Virginia); Hetzner CPX22 EU 19.99 EUR/4 GB (Ashburn cuesta 32.49 EUR: no) | **GitHub Actions** (2,000 min/mes gratis en repos privados): ingesta nocturna, señales, órdenes para la apertura, reporte semanal | A1 Arm: 2 OCPU, 12 GB RAM, 200 GB disco, **0 USD** |
| Capa casi tiempo real (B) | Proceso Python en la misma VM con `systemd`, despierta a horas fijas; WebSocket IEX de Alpaca solo si hace falta | **AWS Lambda + EventBridge Scheduler** a las 9:35/15:30/15:45 ET: 1 M invocaciones y 400 k GB-s gratis/mes; REST de Alpaca para la última barra; estado en R2/DynamoDB | Igual que opción 1, en la A1 |
| Cómputo pesado | VM efímera por horas (Hetzner CPX/CCX por hora o spot de AWS) cuando toque CPCV/LightGBM; apagar al terminar | GitHub Actions runner grande o VM efímera | La A1 aguanta bastante (12 GB) |
| GPU | RunPod community 4090 ≈ 0.34 USD/h; Vast.ai 0.15-0.40 interrumpible. Datos desde R2 (egress gratis) | Igual | Igual |
| Cifrado | R2 cifra en reposo (AES-256-GCM); para `ops`, libro fiscal y estados de cuenta: **cifrado del lado del cliente** (`rclone crypt` o `age`) con llave fuera de la nube; disco de la VM con LUKS opcional | Igual; secretos en AWS Secrets Manager (0.40 USD/secreto/mes) o GitHub Encrypted Secrets | Igual |
| Respaldo | R2 como primario + copia **mensual** a Backblaze B2 (0.00695 USD/GB) o a disco externo de Kike (3-2-1 parcial) | Igual | Igual |
| Costo mensual estimado | **15-28 USD** (VM 12-24 + R2 1-3 + secretos/LLM 1-2) | **0-6 USD** | **1-5 USD** |
| Riesgos | Una sola VM = un punto de falla; hay que parchar y monitorear; 2 GB se quedan cortos si el universo crece | Cron de GitHub Actions puede retrasarse 10-15 min (no sirve para B); Lambda: arranque en frío, 15 min máx., depuración más difícil, dos nubes; disciplina de estado externo | **Oracle reclama instancias ociosas** (CPU p95, red y RAM < 20 % por 7 días) y da "out of host capacity"; un bot diario es exactamente ese perfil. Mitigar pasando la cuenta a PAYG sin usar recursos de pago. Arm: algunas ruedas de Python no vienen compiladas |
| Veredicto | **Empezar aquí.** Simple, predecible, mismo código que local | Buena **segunda etapa** para A (Actions) cuando el job sea estable; para B solo si el backtest lo justifica | Tentadora por precio y RAM; úsala como **VM de cómputo pesado gratis**, no como la que tiene que estar viva a las 15:30 |

**Recomendación concreta:** R2 como sistema de registro (bronze/silver/gold + `mlruns/` artefactos + Taiwán + holdings
de ETFs); una VM de 2 GB (12 USD) en Virginia con `systemd` timers para A y, **solo si B pasa su backtest**, el loop de
B en la misma VM; DuckDB 1.5.6 + DuckLake 1.0 con catálogo SQLite en el bucket o Parquet Hive + manifiesto; `ops.*` en
SQLite; Streamlit en la VM detrás de Cloudflare Access o túnel SSH (no abierto a internet); secretos en archivo de
entorno solo-root; llaves de real nunca en la VM. Total: **≈ 15-20 USD/mes** en fase 1-3, con margen para subir a 4 GB
(24 USD) si Polars/LightGBM lo piden. Cuando el job nocturno sea aburrido, migrar A a GitHub Actions y bajar la VM.

---

## Decisiones que propongo cambiar

1. **Reescribir H-REG y H-IA como predicciones refutables** (hallazgos 1, 2, 4) y aceptar por escrito qué resultado las
   mata. "Casi seguro de que es cierta" es la frase que el protocolo existe para desactivar.
2. **Universo point-in-time mecánico** (membresía histórica de ETFs) en vez del CSV curado para cualquier backtest
   (hallazgo 3). El CSV queda para paper hacia adelante.
3. **Presupuesto de pruebas** (≤ 10-12 familias/año) y DSR como filtro, no como veredicto; holdout por familia
   (hallazgos 5, 6, 16).
4. **Reencuadrar el objetivo**: laboratorio con tope de gasto hasta ≈ 6-20 mil USD de capital; "ganar dinero" no es
   criterio de éxito antes de eso (hallazgo 9). PLAN fase 4 se mantiene como experimento de **operación con dinero
   real chico**, no de rentabilidad.
5. **B es condicional**: correo a Alpaca hoy + backtest de 2 semanas con minuto 2016-2026 y spread pesimista antes de
   cualquier capa en vivo; solo SPY/QQQ en acciones enteras; CLS a las 15:45 (hallazgos 8, 13, 14, 15).
6. **Gestor de riesgo con límite por tema y correlación** y H-IA5 como interruptor desde el inicio; núcleo-satélite
   (hallazgo 10).
7. **Orden de hipótesis H-IA**: H-IA1 (TSMC, ≈ 320 eventos) y H-IA5 primero; H-IA3/4/6 solo hacia adelante (hallazgo 4).
8. **Grafo ≤ 25 nodos** al arrancar; sin LanceDB; archivador diario de holdings de ETFs (hallazgos 17, 19).
9. **Arquitectura**: opción 1 arriba; Parquet append-only + catálogo; `ops` en SQLite; real solo desde la PC de Kike
   (hallazgos 21, 24).
10. **Orden de rebanadas (FUNCIONAL §7)**: adelantar (−1) liberar disco + respaldo de `data/` a R2; (0) esqueleto
    diario **con benchmark SPY neto de costos e impuestos**; (1) gestor de riesgo + trend; (2) **kill-test de B en
    backtest** (sin capa en vivo); (3) validación; (4) paper de A; (5) EDGAR + H-IA1; (6) paper de B solo si (2)
    sobrevivió. Quitar de las primeras 6 iteraciones: capa en vivo de B, vectores, grafo grande.
11. **Contador antes de la fase 2**, no de la 4: la respuesta sobre ETFs en SIC decide qué se backtestea (hallazgo 26).
12. **PLAN**: sustituir "costo 0" por tope mensual y acumulado de gasto en PROGRESS (hallazgo 25).

## Lo que está bien y no tocaría

- La honestidad epistemológica de las notas 08, 09 y 11 (etiquetas [E]/[M]/[NV], correcciones a sí mismo, "ausencia de
  evidencia, no evidencia en contra").
- Reglas duras 1-5 de VISION y el candado de dinero real en tres piezas.
- Bitemporalidad (`published_at`/`ingested_at`/`available_at`), as-of joins, bronze inmutable, ajustes calculados por
  nosotros, security master propio, sesión regular explícita y el calendario 23/5.
- Gestor de riesgo antes que cualquier modelo, con pruebas de propiedades y simulacro de kill switch.
- LLM solo como extractor con salida estructurada, baselines FinBERT/LM, `model_cutoff`, validación solo hacia adelante.
- Benchmark obligatorio SPY/VOO neto de costos e impuestos MX.
- Respeto de términos de uso (TWSE/TPEx vía OpenAPI, nada de raspar X/HKEX/TrendForce) y el patrón de conectores con
  cliente HTTP inyectado.
- La idea de rebanadas verticales y de que el paper arranca temprano porque es lo único que no se comprime.
- Haber identificado series con fecha de publicación conocida (TSMC 6-K, Corea 10/20 días, Samsung preliminar, PJM,
  Census C30) como mejor materia prima que los titulares.

## Lo que nadie preguntó (puntos ciegos)

- **El revisor y el constructor son el mismo agente.** Toda la fase 0 la escribió el mismo modelo que va a proponer y
  correr las hipótesis; los documentos coinciden en que "la intuición de Kike es razonable". Pedir una revisión
  adversarial cada cierre de fase (como esta) y que Kike sea el único que archiva o aprueba familias.
- **Tiempo de Kike** es el recurso escaso, no el dinero: 112 nodos, 20 series, 2 escenarios, 6 hipótesis H-IA y una
  rueda semanal no caben en disponibilidad intermitente. El alcance debe caber en ~2-3 h/semana de Kike.
- **Sesgo de publicación propio**: el repo guardará los fracasos (bien), pero PROGRESS y los reportes tenderán a
  narrar avances. Un contador visible de "hipótesis archivadas / abiertas / en paper" en el tablero.
- **Dependencia de un broker con jurisdicción en EE.UU.** para un residente MX: cambios de política de Alpaca hacia
  no residentes (ya pasó con Canadá) pueden cerrar la cuenta; tener el camino IBKR documentado, aunque sea caro.
- **Datos personales/fiscales en la nube**: estados de cuenta y libro fiscal son datos sensibles; cifrado del lado del
  cliente y retención definida.
- **Horario 23/5 desde dic-2026 y la sesión "regular"**: las barras diarias de los proveedores gratis pueden cambiar de
  definición sin aviso; la regla de doble fuente debe incluir una prueba de **definición de sesión**, no solo de precio.
- **Ganancia cambiaria del efectivo en USD** y pagos provisionales: con capital chico el costo de cumplimiento (tiempo
  del contador) puede superar el impuesto. Preguntar el costo de la declaración, no solo el régimen.

---

## Fuentes consultadas hoy (2026-10-21)

- Cloudflare R2 pricing (actualizada 1-oct-2026): https://developers.cloudflare.com/r2/pricing/
- AWS Lightsail pricing: https://aws.amazon.com/lightsail/pricing/
- DigitalOcean Droplets pricing: https://www.digitalocean.com/pricing/droplets
- Hetzner Cloud Regular Performance (CPX; EU vs Ashburn/Hillsboro): https://www.hetzner.com/cloud/regular-performance/ ;
  Cost-Optimized marcado "currently not available": https://www.hetzner.com/cloud/
- Oracle Always Free (A1 2 OCPU/12 GB, 200 GB, regla de reclamación 7 días/20 %):
  https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- MotherDuck pricing (Lite gratis 10 GB/10 CU-h; storage 0.04 USD/GB; Pulse 0.60 USD/CU-h): https://motherduck.com/pricing/
- AWS Lambda pricing (1 M req + 400 k GB-s gratis/mes): https://aws.amazon.com/lambda/pricing/
- GitHub Actions billing (2,000 min/mes en Free privado):
  https://docs.github.com/en/billing/managing-billing-for-your-products/about-billing-for-github-actions
- RunPod (RTX 4090 community ≈ 0.34 USD/h; terceros, sept-2026): https://www.hostinger.com/tutorials/?p=158956 ;
  https://www.hivenet.com/post/runpod-pricing-complete-guide-to-gpu-cloud-costs
- Vast.ai (RTX 4090 ≈ 0.15-0.40 USD/h; terceros): https://computeprices.com/providers/vast/gpus/rtx4090 ;
  https://costbench.com/software/ai-gpu-cloud/vast-ai/
- Alpaca, órdenes OPG/CLS (CLS rechazada después de 15:50 ET; fracciones solo DAY): https://docs.alpaca.markets/docs/orders-at-alpaca
- Alpaca, Local Currency Transfer (1.5 %, tope 40 USD; países listados, México no aparece):
  https://alpaca.markets/support/currencycloud-transfer-questions
- DuckDB news (2.0.0 LTS "Cinnamon Teal" 2026-10-21; 1.5.6 2026-09-28): https://duckdb.org/news/
- DuckLake 1.0 con DuckDB 1.5.2 (abr-2026) y calendario: https://duckdb.org/2026/04/13/announcing-duckdb-152.html ;
  https://ducklake.select/release_calendar.html
- Referencias metodológicas ya citadas en el repo y usadas aquí: Bailey-López de Prado (DSR/PBO), Wiecki et al. 2016
  (Quantopian), McLean-Pontiff 2016, Greenwood-Shleifer-You 2019, Gao-Han-Li-Zhou 2018 (ver `investigacion/08`, `09`, `10`).
