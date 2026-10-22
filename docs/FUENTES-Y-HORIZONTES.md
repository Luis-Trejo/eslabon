# Revisión de fuentes y margen por horizonte

> Actualizado 2026-10-22 por D-019 (advertencia de techo optimista en §5).
>
> Versión 1 · 2026-10-21 · Responde dos preguntas de Kike después de la fase 0:
> 1. ¿Las fuentes (y las llaves gratuitas) aportan evidencia? ¿Hay arquitecturas de referencia, estudios o papers de
>    quienes ya lo intentaron?
> 2. ¿Se pueden comprar y vender ETFs rápido? ¿Cuál es nuestro margen de operación por minuto, hora, día y semana?
>
> La arquitectura (local vs nube, medallion, base rápida, flujos) **se discute después**, con esto como insumo.
>
> Soporte: [`investigacion/08`](investigacion/08-referencias-y-lecciones.md) (59 fuentes),
> [`investigacion/09`](investigacion/09-evidencia-verificada-y-corto-plazo.md) (cifras verificadas contra PDF o
> abstract oficial) y el estudio propio [`research/horizontes/`](../research/horizontes/) (script + resultados
> reproducibles).

## 1. Las llaves gratuitas no son fuentes de señal

Las cuatro llaves que pedí en la fase 0 **no dan ventaja ni evidencia de nada**: son plomería.

| Llave | Para qué sirve | ¿Señal? |
|---|---|---|
| Tiingo | Precios diarios crudos + splits/dividendos (segunda fuente para validar ajustes) | No: insumo |
| Banxico SIE | Tipo de cambio FIX para el libro fiscal | No: obligación fiscal |
| OpenFIGI | Identificadores (ticker ↔ FIGI) para no confundir empresas | No: calidad de datos |
| Telegram | Alertas al celular | No: operación |

La pregunta de evidencia aplica a las **fuentes de señal**. Ahí está el resultado de verificarlas.

## 2. ¿Qué fuentes de señal tienen evidencia? (verificado contra PDF o abstract oficial)

| Señal | Cifra verificada | Estado hoy | Veredicto para nosotros |
|---|---|---|---|
| **Insiders oportunistas** (Form 4) | 82 pb/mes value-weighted, 1986-2007 (Cohen-Malloy-Pomorski 2012, *JF*) | **Sin réplica después de 2007** | Prometedora y gratis, pero **hay que medirla nosotros** en 2008-2026 |
| **Lazy Prices** (cambios de texto en 10-K/Q) | "**Hasta** 188 pb/mes" (máximo entre especificaciones), 1995-2014 (Cohen-Malloy-Nguyen 2020, *JF*) | Sin réplica post-publicación; muy conocida → probablemente decayó | Esperar una fracción; medirla nosotros |
| Noticias con modelo de texto | Sharpe 4.29 bruto (mucha acción chica); **2.3 neto** con 10 pb; en large caps **11 pb y se agota en 1 día** (Ke-Kelly-Xiu, NBER, PDF) | Sin réplica independiente | Real pero rápida; débil como estrategia minorista en large caps |
| Herding de Robinhood | **−4.7 %** a 20 días para los más comprados (Barber et al. 2022, *JF*) | Muestra 2018-2020, sin réplica | Útil como **filtro de "no comprar"** |
| WSB (Reddit) | Predecía antes de GameStop | **Decayó** (lo dicen los propios autores, *RFS* 2024) | No usar como señal de compra |
| PEAD | Large caps sin efecto desde 2006 (Martineau 2022); sin microcaps t=1.43 (Subrahmanyam) | **Decayó** en lo operable | No |
| Google Trends (atención) | +2 semanas y reversión (Da-Engelberg-Gao 2011) | Réplicas débiles o negativas | No |
| Sentimiento de X/Twitter | Bollen 2011 no replicó | — | No pagar salvo piloto mínimo |

**Regla práctica (McLean-Pontiff 2016):** una anomalía publicada rinde **~58 % menos** después de publicarse.
**Conclusión:** ninguna fuente de señal gratuita tiene evidencia **vigente** demostrada por terceros. Por eso el
protocolo de [`CONOCIMIENTO.md`](CONOCIMIENTO.md) §1 (pre-registro, prueba incremental, fuera de muestra) no es
burocracia: es la única forma de saber si sirven **hoy**.

## 3. Lo que aprendieron quienes ya lo intentaron

| Caso | Dato | Lección |
|---|---|---|
| **Quantopian** (888 algoritmos reales, 2016) | El Sharpe del backtest explica **~2 %** del Sharpe real (R² < 0.025); entre más backtests corría el autor, peor le iba en vivo. **El riesgo sí se predice**: volatilidad R² 0.67, drawdown 0.34 | El backtest sirve para **descartar**, no para elegir. Cerró su fondo en 2020 |
| **López de Prado**, "10 razones por las que fallan los fondos de ML" (*JPM* 2018, verificado en PDF) | 6 de 10 son errores de **datos y evaluación**, no de modelo | Invertir en datos y validación, no en modelos sofisticados |
| **AIEQ** (ETF "con IA" de IBM Watson, 2017) | +100 % vs +200 % del S&P | "Con IA" no es ventaja |
| **Sentient Technologies** (fondo de IA) | Liquidado en 2018 | Ídem |
| **LIVR** (ETF cuyo "comité" son GPT, Claude y Gemini) | 7.5 % vs 11.3 % del S&P en su primer reporte | Ídem; LLMs con backtest contaminado |
| **Numerai** | +25 % en 2024, −17 % en 2023 | Funciona por ensamble de miles de modelos evaluados **solo en vivo**: no se copia con un usuario |
| **Minoristas** | 74-89 % pierde en CFDs (ESMA); 97 % de day traders persistentes pierde (Brasil, Taiwán); en Taiwán **< 1 %** tiene habilidad persistente (verificado en PDF) | Baja rotación, sin apalancamiento |

**Las arquitecturas de referencia serias convergen en lo mismo** (detalle para la plática de arquitectura):
- **Qlib (Microsoft):** archivos binarios planos en vez de base de datos; la velocidad sale de **cachear features**
  (147 s → 7.4 s).
- **ArcticDB (Man Group):** empezó en MongoDB y lo reescribieron sobre object storage, sin servidor, con versiones
  `as_of` (point-in-time).
- **kdb+ (estándar de la industria):** memoria para el día en curso + disco particionado por fecha para el histórico.
  La capa caliente en memoria existe porque deciden en milisegundos.
- **LEAN y NautilusTrader:** el **mismo código** en backtest y vivo.
- **Amazon FinSpace** (servicio gestionado para esto): AWS le quitó el soporte el 7-oct-2026 → formatos abiertos y
  portables.
- **Medallion:** no hay referencia oficial para datos de mercado; en la práctica todos hacen *crudo inmutable →
  columnar particionado → features materializadas*, que es lo mismo con otros nombres.

## 4. ¿Se pueden comprar y vender ETFs rápido?

**Sí.** Un ETF cotiza como una acción toda la sesión; la orden se llena en milisegundos. SPY, IWM, TLT, EEM y EFA
cotizan a **1 centavo de spread** (0.1-2 pb) con decenas de millones de acciones al día. Con 1,000 USD la orden no
mueve el precio. Las tarifas regulatorias son ruido: SEC 20.60 USD por millón vendido y FINRA TAF 0 en 2026
(< 0.3 pb). **El costo de ejecución no es la barrera; la barrera es la comisión mínima del broker y que exista una
ventaja.**

| ETF | Spread mediano 30 días (emisor, 20-oct-2026) | Nota |
|---|---|---|
| SPY | 0.13 pb (1 tick) | El más barato del mundo para operar |
| QQQ, DIA, GLD | 0.14-0.26 pb | QQQ sin dato oficial [NV] |
| IWM, XLK, AAPL, NVDA | 0.3-0.5 pb | AAPL/NVDA sin dato oficial [NV] |
| TLT, XLF, XLE, EEM, EWY | 1.2-1.8 pb | EWY ~2.5 ticks |
| FXI, MCHI, KWEB | 2-4 pb | Asia: el spread se abre en la apertura y en días de noticias |

**Reglas que limitan la frecuencia con 1,000 USD:**
- **PDT eliminado** (FINRA RN 26-10, vigente desde el 4-jun-2026; los brokers tienen hasta el 20-oct-2027 para
  aplicarlo).
- **Cuenta cash:** la liquidación es T+1, así que se rota todo el capital **~1 vez al día** (o se parte en tramos). Una
  **cuenta margin sin apalancar** quita ese límite.

## 5. Margen por horizonte (estudio propio, datos reales)

> **Advertencia (D-019): este estudio es un techo optimista, no una estimación central.**
> ([`REVISION-INDEPENDIENTE.md`](REVISION-INDEPENDIENTE.md), hallazgos 11 y 12.)
> - Las filas intradía salen de **28 días de un régimen tranquilo** (sept-oct 2026; σ intradía de SPY ≈ 0.44 %/día,
>   ≈ 7 % anual), mientras que las diarias usan 10 años: las dos mitades de la tabla no son comparables.
> - Usa el **spread del emisor**, no el de **Abdi-Ranaldo** que el propio script estima 2-4× mayor.
> - **Sin deslizamiento**, sin gaps en stops ni fills de subasta, y sin la diferencia **IEX vs SIP** (el tiempo real
>   gratis de Alpaca es IEX, ≈ 2-3 % del volumen).
> - Supone capturar el 100 % del movimiento medio (la media, con cola gorda, no la mediana).
>
> Con spread Abdi-Ranaldo y captura del 50 %, "15 min-1 h factible" se vuelve más bien "1 h-1 día factible". Las
> conclusiones intradía quedan etiquetadas como **"régimen de baja volatilidad, mejor caso"** hasta rehacer el estudio
> con minuto de Alpaca 2016-2026 por régimen (terciles de VIX), que es parte del kill-test de B (`FUNCIONAL.md` §7).

**Qué medí** (`research/horizontes/medir.py`):
- 16 instrumentos.
- Barras de 1 minuto de los últimos 28 días (sept-oct 2026) y diarias de 10 años, de Yahoo (fuente no oficial, solo
  exploración).
- Cuánto se mueve en promedio cada instrumento en cada horizonte contra lo que cuesta una ida y vuelta: spread oficial
  + comisiones + tarifa SEC.
- **Acierto mínimo para empatar** = qué % de operaciones habría que atinar en la dirección **solo para no perder**.
  Es un piso de costos, no una promesa de que se pueda lograr.

**Movimiento medio por horizonte** (pb; 100 pb = 1 %):

| | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|
| SPY | 1.8 | 4.0 | 6.8 | 15 | 73 | 163 | 355 |
| QQQ | 2.7 | 6.1 | 10.8 | 23 | 99 | 221 | 451 |
| EWY (Corea) | 5.9 | 13.3 | 22.4 | 46 | 131 | 296 | 604 |
| NVDA | 4.8 | 10.6 | 19.2 | 38 | 225 | 520 | 1,050 |

**Acierto mínimo para empatar, según broker y capital:**

| SPY | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|
| **Alpaca** (sin comisión), 1,000 USD | 59 % | 54 % | 52.5 % | 51.1 % | 50.2 % | 50.1 % | 50.0 % |
| **IBKR** Tiered (mín. 0.35 USD), 1,000 USD | imposible | imposible | imposible | 74 % | 55 % | 52.3 % | 51.0 % |
| **IBKR** Tiered, 270 USD (≈ 5 mil pesos) | imposible | imposible | imposible | imposible | 68 % | 58 % | 54 % |

| QQQ | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|
| Alpaca, 1,000 USD | 56 % | 52.8 % | 51.6 % | 50.8 % | 50.2 % | 50.1 % | 50.0 % |
| IBKR, 1,000 USD | imposible | imposible | 84 % | 66 % | 53.7 % | 51.7 % | 50.8 % |

(Tablas completas de los 16 instrumentos en [`research/horizontes/resultados.md`](../research/horizontes/resultados.md).)

**Lo que dicen los números:**
1. **El broker decide qué horizontes existen.** Con comisión cero (Alpaca), operar cada 15 min-1 hora en SPY/QQQ solo
   exige ~51-52.5 % de acierto para empatar: es **factible en costos**. Con la comisión mínima de IBKR y 1,000 USD, todo
   lo menor a 1 hora es **imposible**, y con 5 mil pesos hasta el diario es durísimo. **La intuición de Kike sobre el
   corto plazo solo es viable con un broker sin comisión o con más capital.**
2. **1 minuto no es para nosotros** con ningún broker: el movimiento típico (~2 pb) es del tamaño del costo.
3. **Los ETFs de Asia (FXI, MCHI, KWEB) casi no se mueven intradía y se mueven mucho de un día a otro**: el movimiento
   de Asia ya llegó cuando abre Nueva York (brecha en la apertura). Para ellos solo tiene sentido diario o más.
4. **Empatar no es ganar.** 52 % de acierto sostenido en intradía es muy difícil. Lo que dice la evidencia del §6 es lo
   que define si se puede.
5. Advertencias: los 28 días de 1 minuto son un solo régimen de mercado; no incluye deslizamiento adicional (mejor caso);
   el "acierto" supone ganancias y pérdidas del mismo tamaño.

## 6. Juicio justo sobre el corto plazo

**A favor de la intuición de Kike (con evidencia):**
- Hay patrones intradía en índices publicados en el *Journal of Financial Economics* y con razón económica:
  - **Momentum de la última media hora** (Gao-Han-Li-Zhou 2018): el retorno del día hasta las 15:30 predice la última
    media hora de SPY. 4.5 %/año neto de spread en 1993-2013.
  - **Presión de cobertura al cierre** (Baltussen-Da-Lammers-Martens 2021): los market makers de opciones y los ETFs
    apalancados están **obligados** a comprar o vender al cierre. Sharpe 0.87-1.73 sin costos, en 60+ mercados,
    1974-2020.
- **En corto plazo se valida mucho más rápido**: un patrón diario junta ~250 observaciones al año, contra años de
  espera en una estrategia de meses. Separar "ventaja" de "apuesta" sale más barato.
- En SPY el costo real es menor que el que suponían esos papers (0.13 pb vs ~1.2 pb).

**En contra (con evidencia):**
- Son **pocos pb por operación**: un mal fill se come la ventaja.
- **Los dos patrones de corto plazo que se volvieron a medir después de publicarse murieron**: el overnight drift
  (≈ 0 en 2021-2025, lo confirmaron sus autores en la NY Fed en jul-2026) y el pre-FOMC drift (desaparece después de
  2015).
- Los backtests intradía "para minoristas" más famosos (ORB de Zarattini) suponen **apalancamiento 4x y deslizamiento
  cero**; la única réplica independiente da ~0 neto.
- **No hay un solo estudio independiente que muestre que un algoritmo intradía minorista gane neto.** Es ausencia de
  evidencia, no evidencia en contra.

**Veredicto:** el corto plazo es un **programa de investigación legítimo**, no una ventaja conocida. Propongo agregar
una línea intradía a la fase 2, con criterios de muerte:

| Hipótesis | Qué es | Muere si |
|---|---|---|
| **H-ID1** | Signo del retorno de 9:30 a 15:30 → posición en SPY/QQQ de 15:30 a 16:00, salida en la subasta de cierre | Tras ~120 sesiones (backtest 2014-2026 + paper), retorno neto por operación ≤ 0 con t < 2, o menor que spread + 1 pb |
| **H-ID2** | Apertura de rango de 5 min (ORB) en QQQ **sin apalancamiento** y con deslizamiento realista | Misma regla |
| **H-ID3** | Filtro: no comprar lo más comprado por minoristas en apps | Es filtro, se evalúa como mejora de otras estrategias |

Requisito: **broker sin comisión** (Alpaca, si acepta México) o capital ≥ 20 mil pesos, y cuenta margin sin
apalancar (o capital en tramos) para no chocar con T+1.

## 7. Qué cambia en el plan

1. **Pregunta a Alpaca: urgente.** Si acepta México, abre la puerta al intradía. Si no, el corto plazo queda
   prácticamente descartado con 5-20 mil pesos en IBKR.
2. **Fase 2 suma la línea intradía** (H-ID1/H-ID2) junto a las estrategias de días-semanas. Datos: barras de 1 minuto de
   Alpaca (gratis desde 2016) para SPY/QQQ.
3. **Benchmark obligatorio de todo:** comprar y mantener SPY/VOO, neto de costos e impuestos en México.
4. **Para la plática de arquitectura:** H-ID1 decide a las 15:30 y ejecuta antes de las 16:00. Eso pide un camino
   **casi en tiempo real (segundos, no milisegundos)** para unos cuantos instrumentos, además del histórico. Esa es la
   "base más rápida" que Kike intuye, pero acotada.
