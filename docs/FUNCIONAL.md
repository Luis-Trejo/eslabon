# Diseño funcional — cómo se desarrollan los escenarios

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
1. Una iteración dura **una semana** y termina con un **reporte corto** (qué se probó, resultado, lección, siguiente
   pregunta).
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
| F8 | **Gestor de riesgo** | Topes, lista blanca/negra, kill switch, datos frescos, horario | Igual | Igual + **cierre forzoso** antes del fin de sesión y tope de operaciones por día |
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
| 15:50 | **Cierre forzoso:** todo lo abierto sale (subasta de cierre o mercado límite) | F8, F9 |
| 16:15 | Conciliación, resultado del día por hipótesis, libro fiscal | F10, F11 |
| Viernes | Reporte semanal | F12 |

**Reglas propias de B:**
- Con cuenta cash (menos de 2,000 USD) el capital se parte en **tramos**: un tramo por operación del día.
- **Días sin operar:** FOMC y datos macro mayores, salvo que la hipótesis diga lo contrario. Se decide en el
  pre-registro, no en el momento.
- Tope de operaciones por día y pérdida máxima diaria más estrictos que en A.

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
3. **Cada resultado se reporta por régimen.** Es la forma de probar la tesis de Kike.

### 6.3 La tesis de Kike, convertida en algo que se puede medir

> "Los últimos años nos van a dar datos que el mercado nunca había tenido."

Se vuelve una hipótesis transversal que acompaña a todas las demás:

**H-REG:** *el comportamiento de los patrones en la era 2023-2026 es distinto del de antes de 2020.* Se mide así:
cada experimento reporta su resultado **por régimen**, y la rueda lleva un tablero de "qué cambió" (volatilidad
intradía, momentum de cierre, reacción a noticias, peso de 0DTE, horario 23/5 desde dic-2026).

**Consecuencias:**
- Si la tesis es cierta, **los periodos viejos pueden engañar.** Por eso la validación pondera los años recientes y
  exige que la hipótesis funcione en 2023-2026, no solo en el promedio.
- El costo es que hay **menos datos** recientes. Un patrón que vive solo en 3 años necesita más disciplina estadística,
  no menos. Ahí ayuda el escenario B: muchas observaciones en poco tiempo.
- El paper trading **es dato nuevo** que nadie más tiene con nuestras reglas: cada día de paper alimenta el modelo.

### 6.4 La tesis de la "burbuja de la IA" (Kike, 2026-10-21)

> "Hay muchas rarezas por la demanda de tantos componentes: empresas que parece que van bien y de repente van mal.
> Si los titulares que cambian día a día nos permiten explicar ese comportamiento, ese pequeño diferencial nos va a
> dar valor. Tenemos que generar nuestro propio modelo."

Queda como hipótesis hija de H-REG:

**H-IA:** *en la era 2023-2026, las noticias y eventos de la cadena de la IA (demanda de componentes, capex de
hiperescaladores, guías de resultados, restricciones de exportación) explican y anticipan, a horizonte de días,
movimientos de las acciones y ETFs ligados a esa cadena, más allá de lo que explican el mercado y el sector.*

Implica cosas nuevas en el modelo de conocimiento:
- Un **grafo de la cadena** (quién le vende a quién: diseño de chips, memoria, foundries, equipo, energía,
  hiperescaladores), para que una noticia de un eslabón se propague a los demás.
- **Taxonomía de eventos de IA** cerrada (capex anunciado, pedido o cancelación, escasez, guía de resultados,
  restricción de exportación, lanzamiento de modelo…).
- Medir la reacción **fuera de muestra y hacia adelante**, porque los LLM que clasifican titulares ya "conocen" este
  periodo (look-ahead).

Fuentes, esquema (taxonomía de 15 eventos, grafo de ~40 nodos, ≤ 12 series de la cadena) y cinco hipótesis hijas
(H-IA1 a H-IA5) en [`investigacion/10`](investigacion/10-fuentes-tesis-ia.md). El pre-registro formal se escribe
cuando Kike las revise.

## 7. Orden de construcción: rebanadas verticales

En vez de construir capa por capa (primero todos los datos, luego todo el laboratorio…), se construyen **rebanadas
delgadas de punta a punta**. Cada una deja algo que **funciona completo**, aunque sea chico, y se mejora en la
siguiente vuelta. Esto refina las fases 1-2 de `PLAN.md` (se ajusta después de la plática de arquitectura).

| Iteración | Rebanada | Escenario | Sale funcionando | Necesita de Kike |
|---|---|---|---|---|
| **0** | Esqueleto: catálogo de ~40 ETFs, barras diarias de 10 años, calidad, bitácora | Base | Datos diarios confiables y reproducibles | Llave de Tiingo |
| **1** | Gestor de riesgo + backtest simple con costos + **trend multi-activo** | A | La primera rueda completa con reporte | — |
| **2** | Barras de 1 minuto de SPY/QQQ desde 2016 + **H-ID1** en backtest con costos y tramos T+1 | B | La rueda completa para intradía | Cuenta paper de Alpaca (llaves) |
| **3** | Validación completa (fuera de muestra, por régimen, conteo de intentos) aplicada a 1 y 2 | A + B | Veredictos serios de las dos primeras hipótesis | Revisar reporte |
| **4** | Paper en vivo de lo que haya pasado la validación (A diario, B en la sesión) | A + B | Dato nuevo todos los días | OK para paper |
| **5** | Conocimiento P0 (EDGAR, Form 4) + hipótesis de insiders | A | Primera señal de conocimiento en la rueda | — |
| **6+** | H-ID2 (ORB), overlay de volatilidad, rotación, Lazy Prices, régimen… | A + B | Una hipótesis por semana | Elegir prioridades |

**Por qué este orden:**
- La **iteración 1** prueba la rueda completa con la hipótesis más simple y robusta. Si la rueda tiene fallas, salen
  aquí, baratas.
- La **iteración 2** reusa todo lo de la 1 y solo agrega el reloj intradía. Ahí se ve si B vale la pena antes de
  invertir en la capa en vivo.
- El **paper (iteración 4)** arranca temprano, porque el tiempo de paper es lo único que no se puede comprimir.
- El **conocimiento** entra cuando la rueda ya funciona, para medir si agrega algo (prueba incremental).

## 8. Qué dejamos abierto para la arquitectura

Lo que la plática de arquitectura tiene que resolver, derivado de este documento:

1. **Dónde vive el histórico** (local, nube cifrada o ambos) y cuánto crece: diario de 10-20 años + minuto de SPY/QQQ
   desde 2016 al inicio; conocimiento después.
2. **La capa en vivo para B:** decisiones en segundos en momentos fijos (9:35, 15:30, 15:50) para pocos instrumentos.
   Qué tan "rápida" tiene que ser de verdad.
3. **Cómo se organiza el modelo de conocimiento** (§6): ¿medallion?, ¿tablas de hechos y dimensiones?, ¿versionado
   point-in-time?
4. **Dónde corre la rueda** (PC de Kike vs servidor) cuando B necesite estar presente toda la sesión.
5. **Flujos:** los dos relojes (A nocturno, B en sesión) y la rueda semanal.
