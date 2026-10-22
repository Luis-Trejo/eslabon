# Diseño funcional — cómo se desarrollan los escenarios

> Actualizado 2026-10-22 por D-019 (§5 B, F8, §6.3, §6.4, §6.5 nuevo, §7; insumo: [`REVISION-INDEPENDIENTE.md`](REVISION-INDEPENDIENTE.md)).
>
> Versión 1 · 2026-10-21 · **Qué** hace el sistema y **en qué orden** lo construimos, sin tecnología. La arquitectura
> (dónde y con qué) se decide después, a partir de este documento. Si algo de `ARQUITECTURA.md` contradice esto, manda
> este documento hasta que la arquitectura se revise.
>
> Contexto: dos escenarios en paralelo ([`PLAN.md`](PLAN.md)): **A** diario/días-semanas y **B** intradía (N veces al
> día, todo cerrado al final de la sesión). Números de costos en [`FUENTES-Y-HORIZONTES.md`](FUENTES-Y-HORIZONTES.md).

## 1. El principio de orden: una sola rueda

Todo el proyecto es **una misma rueda que gira cada semana**. A, B, las fuentes de conocimiento y cualquier idea nueva
entran por la misma puerta y salen con el mismo tipo de veredicto. Así se itera rápido sin perder el control.

```
   ┌──────────────► 1. PREGUNTA (una hipótesis concreta)
   │                     │
   │                2. PRE-REGISTRO (qué espero, cómo se mide, cuándo muere)  ← antes de ver resultados
   │                     │
   │                3. DATOS (¿los tengo point-in-time? si no, se piden)
   │                     │
   │                4. VARIABLES (features / señales derivadas)
   │                     │
   │                5. BACKTEST con costos reales del escenario
   │                     │
   │                6. VALIDACIÓN (fuera de muestra, por régimen, conteo de intentos)
   │                     │
   │                7. VEREDICTO:  archivar  |  iterar  |  pasar a paper
   │                     │
   │                8. PAPER (en vivo, sin dinero) → comparación contra lo esperado
   │                     │
   └── 9. LECCIÓN (queda en el modelo de conocimiento, gane o pierda)
```

**Reglas de la rueda:**
1. Cada semana termina con un **reporte corto** (qué se probó, resultado, lección, siguiente pregunta). Una familia de
   hipótesis nueva se abre **cada 2-4 semanas**, con presupuesto de ≤ 12 familias/año (§7, D-019).
2. Nada se salta pasos: una idea brillante también se pre-registra.
3. **Archivar también es avanzar.** Cada hipótesis muerta queda con su reporte y cuenta en el conteo de intentos.
4. El paper y el dinero real son **salidas** de la rueda, nunca atajos.

## 2. Quién hace qué

| Actor | Responsabilidad |
|---|---|
| **Kike** | Elige o aprueba las preguntas de cada semana; aprueba gastos; decide paso a paper y a real; valida el reporte semanal; es el único que abre el candado de dinero real |
| **Agente (Claude)** | Construye, corre la rueda, escribe pre-registros y reportes, mantiene `docs/` y `PROGRESS.md`, propone la siguiente pregunta |
| **Sistema** | Recolecta, calcula, decide según reglas pre-registradas, ejecuta en sim/paper, registra todo |
| **Gestor de riesgo** | Tiene la última palabra antes de cualquier orden; nadie (ni el modelo ni el agente) lo puede saltar |

## 3. Capacidades funcionales

Doce capacidades. Las dos primeras columnas dicen qué es; las de A y B, qué necesita cada escenario.

| # | Capacidad | Qué hace | A (diario) | B (intradía) |
|---|---|---|---|---|
| F1 | **Recolección de mercado** | Trae precios y volúmenes, guarda lo crudo tal cual, nunca lo sobrescribe | Barras diarias, una vez al día | Barras de 1 minuto: histórico + **en vivo durante la sesión** |
| F2 | **Recolección de conocimiento** | Trae reportes regulatorios, eventos, noticias, con la hora en que se supieron | Diario (EDGAR por la noche) | Solo calendario de eventos del día (FOMC, datos macro, resultados) para no operar a ciegas |
| F3 | **Catálogo de instrumentos** | Quién es quién (ticker, emisor, SIC, régimen fiscal, lista negra, horario, calendario) | Sí | Sí |
| F4 | **Modelo de conocimiento** | Ordena todo en hechos, eventos y señales con tiempo de publicación (§6) | Sí | Sí (con hechos intradía) |
| F5 | **Laboratorio** | Hipótesis, variables, backtests con costos del escenario | Sí | Sí, con costos y reglas intradía (T+1, tramos) |
| F6 | **Validación** | Fuera de muestra, por régimen, Deflated Sharpe, probabilidad de sobreajuste, conteo de intentos | Igual | Igual |
| F7 | **Motor de decisión** | Aplica la regla aprobada y produce "posición objetivo" | 1 vez al día, después del cierre | En momentos fijos de la sesión (p. ej. 9:35 y 15:30 ET) |
| F8 | **Gestor de riesgo** | Topes por posición, **por tema** (p. ej. ≤ 60 % del capital en "cadena IA", parámetro), **por capa** y por **correlación realizada**; **interruptor de burbuja (H-IA5) activo desde el día 1**; lista blanca/negra, kill switch, datos frescos, horario (detalle en `ARQUITECTURA-NUBE.md` §7.1) | Igual | Igual + **cierre forzoso** (orden de cierre a las 15:45 ET) y tope de operaciones por día |
| F9 | **Ejecución** | Convierte posición objetivo en órdenes: simulado → paper → real | Órdenes para la apertura | Órdenes en segundos; vigilancia de llenado |
| F10 | **Seguimiento** | Bitácora de todo, paper vs esperado, deriva, alertas | Diario | Durante la sesión + cierre del día |
| F11 | **Libro fiscal** | Cada operación con tipo de cambio, régimen SIC, comisiones | Sí | Sí (muchas más filas) |
| F12 | **Tablero / HUD** | Estado, resultados, riesgo, para Kike y para JARVIS | Sí | Sí, con vista de la sesión en curso |

**Capacidades agregadas por Kike (2026-10-22):**

| # | Capacidad | Qué hace | Reglas |
|---|---|---|---|
| F13 | **Aula (tutor visual)** | Dentro del centro de mando, vistas tipo trading **de solo lectura** con un LLM que explica lo que se ve: por qué se movió algo, qué es un libro de órdenes, qué significa una señal, qué hizo el gestor de riesgo. Kike aprende viendo; el sistema aprende de lo que Kike observa | Sin botón de operar. El tutor solo usa datos del sistema y cita de dónde sale cada número; si no hay dato, lo dice. Educativo, no asesoría |
| F14 | **Bitácora de Kike** | Kike anota lo que observa ("los de enfriamiento reaccionan un día después que NVDA"). Cada nota queda con fecha y se vuelve **candidata a hipótesis** | Entra por la misma puerta que todo lo demás: pre-registro y validación. La intuición humana y la del modelo se tratan igual |
| F15 | **Consejo de revisión** | Revisiones periódicas del proceso completo por modelos distintos (hoy Opus 5.5 y Fable; después otros, incluidos de otros proveedores), cada uno con el mismo paquete: docs, resultados, registro de intentos | Cada revisor trabaja **a ciegas** de las conclusiones de los demás; los hallazgos se triagean y se registran como decisiones. Una revisión **no sustituye** la evidencia fuera de muestra. Mandar el repo a otro proveedor requiere OK de Kike y nunca incluye secretos ni datos con licencia de no redistribuir |

**Lo que comparten:** F3, F4, F5, F6, F8, F11 y F12 son **los mismos** para A y B. La diferencia está en F1, F7, F9
y F10 (el reloj y la velocidad). Por eso se construyen juntos: el segundo escenario cuesta mucho menos que el primero.

## 4. Escenario A — el día funcional

Horas en **ET** (Nueva York). CDMX va 2 horas antes con horario de verano de EE.UU. y 1 hora antes sin él.

| Hora ET | Qué pasa | Capacidad |
|---|---|---|
| 16:30 | Llegan las barras del día; se valida calidad (huecos, saltos, doble fuente) | F1, F3 |
| 17:30-22:00 | Llegan reportes de la SEC y Form 4 del día; se fechan con su hora de aceptación | F2, F4 |
| 22:30 | Se calculan variables y señales con lo que se sabía hasta ese momento | F4, F5 |
| 22:45 | Motor de decisión → posiciones objetivo para mañana | F7 |
| 22:50 | Gestor de riesgo aprueba, recorta o rechaza; se preparan órdenes límite para la apertura | F8, F9 |
| 09:30 (día sig.) | Se envían las órdenes (sim/paper) | F9 |
| 10:00 | Conciliación: lo llenado vs lo esperado; alerta si algo no cuadra | F10, F11 |
| Viernes | Reporte semanal de la rueda | F10, F12 |

**Hipótesis iniciales de A:** trend multi-activo con ETFs, overlay de volatilidad, rotación sectorial; después
insiders oportunistas y Lazy Prices.

## 5. Escenario B — la sesión funcional

| Hora ET | Qué pasa | Capacidad |
|---|---|---|
| 08:30-09:25 | Chequeo previo: datos en vivo conectados, calendario del día (¿FOMC? ¿dato de empleo?), capital disponible por tramo (regla T+1), kill switch apagado | F1, F2, F8 |
| 09:30-09:35 | Se observa la primera vela de 5 minutos | F1 |
| 09:35 | **H-ID2 (ORB):** decisión de dirección; orden con stop en el extremo opuesto | F7, F8, F9 |
| Sesión | Vigilancia: llenados, stops, desconexión, pérdida diaria; el gestor puede cerrar todo | F8, F10 |
| 15:30 | **H-ID1 (última media hora):** decisión según el retorno del día; orden de entrada | F7, F8, F9 |
| 15:45 | **Cierre forzoso:** se envía la orden de cierre (CLS, subasta de cierre) de todo lo abierto. Alpaca rechaza CLS después de las 15:50 ET, así que 15:45 deja 5 min de margen; si CLS falla, sale a mercado límite antes de las 15:55 | F8, F9 |
| 16:15 | Conciliación, resultado del día por hipótesis, libro fiscal | F10, F11 |
| Viernes | Reporte semanal | F12 |

**Reglas propias de B:**
- Con cuenta cash (menos de 2,000 USD) el capital se parte en **tramos**: un tramo por operación del día.
- **Días sin operar:** FOMC y datos macro mayores, salvo que la hipótesis diga lo contrario. Se decide en el
  pre-registro, no en el momento.
- Tope de operaciones por día y pérdida máxima diaria más estrictos que en A.
- **Solo SPY/QQQ en acciones enteras** (D-019): en Alpaca las órdenes fraccionarias no admiten CLS ni OPG, así que
  con fracciones la salida sería a mercado (spread + deslizamiento), no en la subasta que supone la evidencia (Gao).
  Capital mínimo ≈ 1 acción de SPY (≈ 800-1,000 USD) o de QQQ (≈ 600 USD).
- **Con 5-10 mil MXN, B es paper por construcción**: no alcanza para una acción entera de SPY.
- **B es condicional:** antes de construir la capa en vivo pasa un kill-test en backtest (§7, rebanada 2). Si no
  sobrevive, B se archiva y esta sección queda como diseño de referencia.

## 6. El modelo de conocimiento

Es el corazón de lo que Kike quiere pulir. Tiene **dos mitades**: lo que sabemos del **mercado** y lo que sabemos de
**nosotros mismos** (qué probamos y qué aprendimos).

### 6.1 Entidades

| Mitad | Entidad | Qué es | Ejemplo |
|---|---|---|---|
| Mercado | **Instrumento** | Algo que se opera | SPY; con su régimen fiscal y si está en el SIC |
| Mercado | **Emisor** | La empresa o el fondo detrás | Apple (CIK 320193) |
| Mercado | **Sesión** | Un día de mercado con su horario | 2026-10-21 XNYS, regular 09:30-16:00 |
| Mercado | **Barra** | Precio y volumen en un intervalo | SPY 1 min 15:31 |
| Mercado | **Documento** | Un texto de fuera, con hora de publicación | 8-K de Apple aceptado a las 16:35 |
| Mercado | **Evento** | Algo que pasó, clasificado | "cambio de CEO", "FOMC", "resultados" |
| Mercado | **Régimen** | Un periodo con comportamiento propio | pre-2020, COVID 2020-21, alza de tasas 2022, era IA 2023-2026 |
| Mercado | **Variable** | Un número calculado con lo que se sabía en ese momento | retorno 9:30-15:30; compras de insiders 30 días |
| Nosotros | **Hipótesis** | Una pregunta pre-registrada | H-ID1 |
| Nosotros | **Experimento** | Una corrida con datos, código y costos fijos | H-ID1, 2014-2026, Alpaca, 1,000 USD |
| Nosotros | **Veredicto** | Archivar / iterar / paper / real, con su porqué | "H-ID1 archivada: t=0.8 después de 2020" |
| Nosotros | **Decisión** | Lo que el sistema decidió en vivo, con su razón | "largo SPY 15:30, retorno del día +0.6 %" |
| Nosotros | **Orden / Llenado / Posición** | Lo que pasó en el mercado | — |
| Nosotros | **Lección** | Lo aprendido, ligado a la evidencia | "En días FOMC H-ID1 pierde: excluirlos" |

### 6.2 Tres reglas del modelo

1. **Todo con dos fechas:** cuándo pasó y cuándo se supo. Nada se usa antes de que se supiera.
2. **Nada se borra:** las correcciones son registros nuevos. Así se puede reconstruir "qué sabíamos el día X".
3. **Cada resultado se reporta por régimen.** Es contexto obligatorio; la prueba de la tesis de Kike es la de §6.3.

### 6.3 La tesis de Kike, convertida en algo que se puede medir

> "Los últimos años nos van a dar datos que el mercado nunca había tenido."

Se vuelve una hipótesis transversal que acompaña a todas las demás. La versión original ("2023-2026 se comporta
distinto de antes de 2020") **no era refutable**: cualquier diferencia en cualquier métrica la confirmaba y la no
estacionariedad es el estado normal del mercado (revisión independiente, hallazgos 1 y 2). D-019 la reescribe como
predicción operativa:

**H-REG (refutable):** *para una misma familia de hipótesis, el modelo entrenado (o ponderado por recencia) con datos
2023-2026 supera **fuera de muestra y neto de costos** al mismo modelo entrenado con 2010-2026 en **al menos 3 de 5
métricas fijas**, cada una significativa con corrección de Bonferroni (α = 0.05 / 5 = 0.01).*

| Elemento | Pre-registro (se fija antes de ver datos) |
|---|---|
| Las 5 métricas | (1) Sharpe neto; (2) retorno anual neto vs SPY; (3) máxima caída; (4) acierto de signo (hit rate); (5) IC de rango señal→retorno |
| Prueba | Mismo periodo de evaluación fuera de muestra para ambos modelos (walk-forward); diferencia por métrica con bootstrap por bloques e IC; prueba de quiebre estructural como apoyo, no como veredicto |
| Recencia | Es un **hiperparámetro pre-registrado** (vida media de la ponderación, p. ej. ∞ / 5 / 3 / 1.5 años), probado **en ambas direcciones** y contado como intentos dentro de la familia. Nunca es el supuesto por defecto |
| Qué la refuta | El modelo reciente gana en < 3 de 5 métricas con Bonferroni, **o** gana solo en métricas brutas y pierde neto, **o** el resultado se invierte al mover la frontera ± 1 año (2022 / 2024). Entonces **se apaga la ponderación por recencia** en todo el laboratorio: la validación vuelve a tratar todos los años igual |
| Qué no la confirma | Diferencias descriptivas en el tablero de "qué cambió" (volatilidad intradía, momentum de cierre, 0DTE, 23/5). El tablero se sigue llevando como contexto, pero **no cuenta como evidencia** |

**Consecuencias:**
- Mientras H-REG no sobreviva, la validación **no pondera los años recientes**: exige que la hipótesis funcione en el
  periodo completo **y** reporta 2023-2026 por separado (por régimen), sin darle más peso.
- Menos datos recientes = más riesgo de sobreajuste. Por eso la recencia se gana su lugar como cualquier otra variable,
  y un patrón que vive solo en 3 años pide más disciplina estadística, no menos.
- El paper trading **es dato nuevo** que nadie más tiene con nuestras reglas: cada día de paper alimenta el modelo.

### 6.4 La tesis de la "burbuja de la IA" (Kike, 2026-10-21)

> "Hay muchas rarezas por la demanda de tantos componentes: empresas que parece que van bien y de repente van mal.
> Si los titulares que cambian día a día nos permiten explicar ese comportamiento, ese pequeño diferencial nos va a
> dar valor. Tenemos que generar nuestro propio modelo."

**H-IA** (paraguas): *los eventos de la cadena de la IA (demanda de componentes, capex de hiperescaladores, guías de
resultados, restricciones de exportación) anticipan, a horizonte de días, movimientos de sus eslabones más allá de lo
que explican el mercado y el sector.*

Así enunciada **no se prueba**: es el nombre de una **familia de hipótesis hijas refutables** (D-019). H-IA se
considera viva mientras al menos una hija sobreviva; si todas mueren, H-IA se archiva. Sigue registrada como hija de
H-REG (D-006), pero su prueba no presupone que H-REG sea cierta: cada hija se evalúa en el periodo completo y por
régimen.

**Orden por poder estadístico** (revisión independiente, hallazgo 4): con ~36 eventos mensuales en 2023-2026 y un error
estándar del CAR de 1 día de ~0.4 %, solo se detectan efectos ≥ ~0.8 %; la literatura sugiere 0.1-0.3 %/día. Se
empieza por lo que tiene más eventos y cada pre-registro declara por adelantado el **efecto mínimo detectable**.

| Prioridad | Hija | Qué predice (resumen; detalle y criterio de muerte en `investigacion/10` §D.3 y `12`) | Eventos / poder | Cómo se prueba |
|---|---|---|---|---|
| **1** | **H-IA1** · Sorpresa de la venta mensual de TSMC | La aceleración de la venta (6-K con hora exacta) predice el CAR +1…+5 de TSM y de L4/L1 | **≈ 320 eventos** (mensual desde 1999) | Backtest histórico; muere si \|t\| < 2 en 2019-2026, signo opuesto en 2023-2026 vs 1999-2019, o drift +1…+5 neto ≤ 0 |
| **1** | **H-IA5** · Interruptor de burbuja ("Bubbles for Fama") | Semis/SMH con > 100 % en 2 años elevan la probabilidad de caída de −40 %; reducir exposición mejora máxima caída y Sharpe | Industrias 1926-2026 (calibración) + SMH/SOXX desde 2000 | Backtest histórico. **No es estrategia: es filtro de riesgo** y vive en el gestor desde el día 1 (F8) con parámetros de la literatura mientras se valida |
| 2 | H-IA2 · Exportaciones de chips de Corea | El corte de 10/20 días anticipa EWY/MU/SKHY | Por confirmar: depende del histórico de cortes de 10/20 días (`investigacion/10` §E) | Backtest si hay histórico confiable de cortes; si no, 12 meses hacia adelante. Debe agregar sobre H-IA1 (prueba incremental) |
| 3 | H-IA3 · Líder → seguidores chicos | El retorno de NVDA/TSM en t predice t+1…t+5 de nodos chicos con arista vigente | Muchos días, pero universo sesgado | **Solo hacia adelante** (paper) o con universo point-in-time mecánico |
| 3 | H-IA4 · Eventos de la taxonomía en nodos ligados | Eventos `CAPEX_GUIDE`/`ORDER`/`SUPPLY`/`EXPORT_CONTROL` predicen CAR +1…+5 de los nodos tocados | Taxonomía retrospectiva; LLM contaminado | **Solo hacia adelante** (≥ 6 meses de paper); taxonomía v0 congelada |
| 3 | H-IA6 · Relojes distintos | Los nodos chicos de L9-L11 reaccionan más tarde (CAR +1…+10) que L2-L8 a un evento de L1/L2 | Pocos eventos ancla | **Solo hacia adelante** o con universo point-in-time mecánico |

**Sesgo de selección del universo v0:** `universo-ia-v0.csv` (184 tickers) y las aristas semilla se armaron con lo que
se sabe en 2026 de quién resultó ser "cadena de la IA" (VRT, OKLO, IREN, CIFR, WULF, POWL… no eran "IA" en 2021). Todo
backtest histórico sobre esa lista tiene **look-ahead en la selección** aunque cada arista lleve `valid_from`. Reglas:
1. Para backtests se usa un **universo point-in-time mecánico** (membresía histórica de ETFs como SMH/SOXX/XSD/GRID/XLU/
   IGV, del archivo diario de holdings, y menciones fechadas en 8-K), nunca la lista curada.
2. La lista curada sirve **solo hacia adelante** (paper).
3. Cualquier resultado calculado sobre el CSV actual se etiqueta **"con sesgo de selección"** y no cuenta como
   evidencia para pasar de fase.
4. La taxonomía de 15 eventos también es retrospectiva (la diseñó un modelo con corte 2026): queda congelada como v0 y
   se evalúa solo hacia adelante; eventos nuevos entran como `OTHER_IA` hasta la revisión trimestral.

Implica cosas nuevas en el modelo de conocimiento:
- Un **grafo de la cadena** (quién le vende a quién: diseño de chips, memoria, foundries, equipo, energía,
  hiperescaladores), para que una noticia de un eslabón se propague a los demás.
- **Taxonomía de eventos de IA** cerrada (capex anunciado, pedido o cancelación, escasez, guía de resultados,
  restricción de exportación, lanzamiento de modelo…).
- Medir la reacción **fuera de muestra y hacia adelante**, porque los LLM que clasifican titulares ya "conocen" este
  periodo (look-ahead).

Fuentes, esquema (taxonomía de 15 eventos, ≤ 12 series de la cadena) y las hijas H-IA1 a H-IA5 en
[`investigacion/10`](investigacion/10-fuentes-tesis-ia.md) §D; H-IA6 en
[`investigacion/12`](investigacion/12-ecosistema-ia.md). El tamaño del grafo se rige por §6.5. El pre-registro formal
de cada hija se escribe (y se firma con commit) **antes** de tocar datos, en el orden de la tabla.

### 6.5 Anillos: núcleo, periferia y contexto (D-019)

El universo se organiza en tres anillos. El anillo dice **qué se le permite hacer** a un nodo, no qué tan importante
parece.

| Anillo | Qué hace el sistema | Quién entra | Tamaño |
|---|---|---|---|
| **Núcleo** | **Opera** (paper y, en su momento, real) y se usa en hipótesis | P0 + P1 de `universo-ia-v0.csv` (capas L01-L13 y ETFs benchmark) | ~112 nodos |
| **Periferia lateral** | **Observa**: guarda precios, eventos y aristas; no opera | Espacio y satélites (incl. **SPCX**, que cotiza desde 2026-06-12), robótica, defensa; **privadas** como OpenAI y Anthropic como **nodos observados** (sin precio; sus eventos llegan por comunicados oficiales y por los 8-K/6-K de sus contrapartes: AMD, AVGO, ORCL, CRWV, GOOGL, AMZN…); P2 del universo v0 | Abierto, pero solo ingesta barata |
| **Contexto** | Sirve de control y benchmark en toda prueba | SPY, tasas (FRED), VIX, y los ETFs sectoriales de control (SMH, XLU, GRID); aunque algunos figuren como P0 en el CSV, en las pruebas su papel es de control | Fijo, chico |

**Regla de promoción:** un nodo pasa de periferia a núcleo **solo** si una hipótesis pre-registrada lo necesita
(`owner_hypothesis`), con su criterio de muerte. Si la hipótesis muere, el nodo regresa a periferia. Nada entra al
núcleo por narrativa ("está de moda", "subió mucho").

**Tope del grafo: por aristas curadas, no por nodos.** Tener los ~112 nodos del núcleo es barato porque las aristas
`etf_member` (del archivo de holdings) y `competidor` (misma capa) salen automáticas. Lo caro es curar a mano: el tope
de ~40 aristas curadas (`investigacion/10` §D.2 y `12`) aplica a esas, y cada arista curada lleva fuente, fecha y la
hipótesis que la pide. Al arrancar solo se curan las aristas que usan **H-IA1 y H-IA5** (la revisión sugería ≤ 25
nodos; con esta regla el número de nodos no importa, el esfuerzo de curaduría queda acotado igual).

## 7. Orden de construcción: rebanadas verticales

En vez de construir capa por capa (primero todos los datos, luego todo el laboratorio…), se construyen **rebanadas
delgadas de punta a punta**. Cada una deja algo que **funciona completo**, aunque sea chico, y se mejora en la
siguiente vuelta. Esto refina las fases 1-2 de `PLAN.md`. Orden reajustado por D-019 según la revisión independiente
("decisiones que propongo cambiar", punto 10).

| Iteración | Rebanada | Escenario | Sale funcionando | Necesita de Kike |
|---|---|---|---|---|
| **−1** | Disco + respaldo: el histórico y el archivo de Taiwán viven en S3 (bronze versionado), no en la PC | Base | **Ya resuelto con la nube** (D-011, D-012; etapa 0 de `ARQUITECTURA-NUBE.md` §5) | — |
| **0** | Esqueleto diario: catálogo de ~40 ETFs, barras diarias de 10 años, calidad, bitácora, **benchmark SPY neto de costos e impuestos MX**, **universo point-in-time mecánico** y **archivador diario de holdings de ETFs** (SMH, SOXX, XSD, GRID, XLU, IGV…; mismo patrón que Taiwán) | Base | Datos diarios confiables y reproducibles; universo sin sesgo de selección | Llave de Tiingo |
| **1** | Gestor de riesgo (con tope por tema/capa/correlación e interruptor H-IA5) + backtest simple con costos + **trend multi-activo** | A | La primera rueda completa con reporte | — |
| **2** | **Kill-test de B en backtest** (2 semanas de trabajo): minuto de Alpaca 2016-2026 (~2,500 sesiones) de SPY/QQQ, H-ID1 con spread de **Abdi-Ranaldo** + 1 pb de deslizamiento, acciones enteras, salida CLS a las 15:45. **Sin capa en vivo.** Si no da t ≥ 3 neto, B se archiva | B | Veredicto barato sobre B antes de construir nada en vivo | Cuenta paper de Alpaca (llaves) |
| **3** | Validación completa (fuera de muestra, por régimen, conteo de intentos, DSR como filtro, holdout por familia) aplicada a 1 y 2 | A + B | Veredictos serios de las dos primeras familias | Revisar reporte |
| **4** | **Paper de A** (diario) con lo que pasó la validación | A | Dato nuevo todos los días | OK para paper |
| **5** | Conocimiento P0 (EDGAR, Form 4, 6-K de TSMC) + **H-IA1** | A | Primera hipótesis de la cadena de la IA en la rueda | Correo para el User-Agent de EDGAR (P-08) |
| **6** | **Paper de B** en la sesión, **solo si sobrevivió la rebanada 2** | B | Verificación de ejecución (no de ventaja) | OK para paper |
| **7+** | Siguientes familias: H-IA2, H-ID2 (ORB), overlay de volatilidad, rotación, insiders, Lazy Prices… | A + B | Una familia cada 2-4 semanas | Elegir prioridades; cerrar familias |

**Fuera de las primeras 6 iteraciones:** capa en vivo de B, vectores/búsqueda semántica y grafo grande.

**Cadencia y presupuesto de hipótesis (D-019):** el reporte sigue siendo semanal, pero se abre **una familia de
hipótesis cada 2-4 semanas**, no una por semana. Presupuesto: **≤ 12 familias por año**; las variantes se cuentan
dentro de su familia y todas suman al N de intentos. El pre-registro se firma con commit antes de tocar datos y **solo
Kike cierra (archiva o aprueba) una familia**.

**Por qué este orden:**
- La **iteración 0** ya trae el benchmark y el universo point-in-time: sin ellos cualquier resultado posterior nace con
  sesgo de selección o sin contra qué compararse. El archivo de holdings, como Taiwán, se pierde cada día que no se guarda.
- La **iteración 1** prueba la rueda completa con la hipótesis más simple y robusta, con el gestor de riesgo completo.
- La **iteración 2** mata o salva a B barato: la prueba primaria de B es el backtest de ~2,500 sesiones; el paper solo
  verifica ejecución (120 sesiones de paper no tienen poder para detectar 1-2 pb por operación).
- El **paper de A (iteración 4)** arranca temprano, porque el tiempo de paper es lo único que no se puede comprimir.
- El **conocimiento** entra cuando la rueda ya funciona, empezando por H-IA1 (la hija con más eventos).

## 8. Qué dejamos abierto para la arquitectura

Lo que la plática de arquitectura tiene que resolver, derivado de este documento:

1. **Dónde vive el histórico** (local, nube cifrada o ambos) y cuánto crece: diario de 10-20 años + minuto de SPY/QQQ
   desde 2016 al inicio; conocimiento después.
2. **La capa en vivo para B:** decisiones en segundos en momentos fijos (9:35, 15:30, 15:45) para pocos instrumentos.
   Qué tan "rápida" tiene que ser de verdad.
3. **Cómo se organiza el modelo de conocimiento** (§6): ¿medallion?, ¿tablas de hechos y dimensiones?, ¿versionado
   point-in-time?
4. **Dónde corre la rueda** (PC de Kike vs servidor) cuando B necesite estar presente toda la sesión.
5. **Flujos:** los dos relojes (A nocturno, B en sesión) y la rueda semanal.
