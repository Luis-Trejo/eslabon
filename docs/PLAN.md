# Plan — fases y criterios de salida

> Versión 1 · 2026-10-21. Cada fase termina **solo** cuando cumple sus criterios de salida, medidos y anotados en
> `PROGRESS.md` con evidencia (comando, corrida de MLflow, reporte). Si un criterio no se cumple, se documenta por qué y
> se decide con Kike: repetir, ajustar o parar. **Un "no funciona" bien documentado también cierra una fase.**
>
> Las semanas son estimaciones de esfuerzo del agente con Kike disponible de forma intermitente; no son compromisos.

## Resumen

| Fase | Qué | Duración estimada | Dinero | Decide Kike |
|---|---|---|---|---|
| 0 | Investigación y arquitectura en papel | 1 día (2026-10-21) | 0 | Aprobar el plan |
| 1 | Ingesta, histórico de EE.UU. y conocimiento P0 | 2-3 semanas | 0 (etapa 0 de datos) | Llaves gratuitas |
| 2 | Gestor de riesgo, laboratorio y backtesting honesto | 3-5 semanas | 0 → ~49 USD/mes de datos (con OK) | Gasto en datos; qué estrategia pasa a paper |
| 3 | Paper trading en vivo | **≥ 3 meses** (mín. 60 sesiones) | 0-12 USD/mes (VPS si hace falta) | Broker de paper; abrir IBKR o no |
| 4 | Dinero real chico | 3 meses por escalón | 5k → 10k → 20k MXN | **OK explícito en cada escalón y cada arranque** |
| 5 | Más mercados (Corea, HK) | por definir | — | Con contador de por medio |

## Dos escenarios en paralelo (acordado con Kike el 2026-10-21)

Detalle y números en [`FUENTES-Y-HORIZONTES.md`](FUENTES-Y-HORIZONTES.md).

| | **A. Diario / días-semanas** | **B. Intradía (N veces al día, todo cerrado al final del día)** |
|---|---|---|
| Broker | IBKR o Alpaca | Solo sin comisión (Alpaca) o con más capital |
| Hipótesis | C1 trend multi-activo, C3 overlay de volatilidad, C2 rotación sectorial, insiders, Lazy Prices | H-ID1 última media hora SPY/QQQ, H-ID2 ORB 5 min en QQQ sin apalancar, H-ID4 rango intradía (débil) |
| Datos | Diarios | Barras de 1 minuto (Alpaca, gratis desde 2016) |
| Infraestructura | Job diario | Camino casi en tiempo real (segundos) para pocos ETFs |

Los dos pasan por el mismo laboratorio (fase 2), el mismo gestor de riesgo y el mismo paper trading en Alpaca
(fase 3, gratis para cualquier país). Que Alpaca acepte residentes de México solo decide la **fase 4**: si acepta, A y
B pueden ir a real; si no, A va con IBKR y B se queda en paper hasta tener más capital.

**¿Cuándo sabremos si "funciona"?** Al cerrar la fase 2 (~6-8 semanas) habrá evidencia de backtest honesto (sí o no).
La confirmación fuera de muestra real llega con la fase 3: **la decisión de poner dinero es hacia el mes 4-5**, no
antes. Saltarse el paper es exactamente el tipo de atajo que la evidencia dice que sale caro.

---

## Fase 0 — Investigación y arquitectura (✅ 2026-10-21)

**Entregables:** `VISION.md`, `INVESTIGACION-MERCADOS.md` (+ 7 notas en `investigacion/`), `CONOCIMIENTO.md`,
`ARQUITECTURA.md`, este `PLAN.md`, `PROGRESS.md`.

**Criterios de salida:**
- [x] Brokers por mercado con fuentes oficiales fechadas.
- [x] Fuentes de datos con costo, deslistadas y licencia.
- [x] Estado del arte con evidencia vs marketing.
- [x] Arquitectura y capa de conocimiento.
- [x] Impuestos y regulación (informativo) con preguntas para el contador.
- [ ] **Kike revisa y aprueba** (o corrige) la visión, la arquitectura y este plan.

---

## Fase 1 — Ingesta, histórico de EE.UU. y conocimiento P0

**Objetivo:** un lakehouse local reproducible con precios crudos, acciones corporativas, calendario, security master y
los primeros datos de conocimiento, todo point-in-time.

**Alcance:**
1. Repo base: `src/radar/`, `pyproject.toml`, `.venv`, ruff, pytest, pre-commit con detect-secrets, `config.py`
   (variables `RADAR_*`, `SinCredenciales`, filtro de redacción en logs).
2. **Spike de DuckLake** (1-2 días): snapshots, time travel, rendimiento en Windows. Decisión escrita: DuckLake o Parquet
   Hive + manifiesto.
3. Universo inicial: **~40 ETFs** (índices de EE.UU., sectores SPDR, internacionales incl. EWY/FXI/MCHI/KWEB, bonos,
   oro, commodities, REITs) **+ S&P 500 actual** (marcado con sesgo de supervivencia hasta tener datos de etapa 1).
4. Conectores de precios: Tiingo (diario crudo + `divCash`/`splitFactor`) y Alpaca (diario y minuto crudo) →
   bronze → silver `bars_1d_raw`, `bars_1m_raw` (minuto solo ETFs al inicio), `corporate_actions`.
5. `security_master` (SEC `company_tickers.json` + OpenFIGI) con `listado_en_sic` (de los listados públicos de
   BMV/BIVA, con fecha); `calendar_sessions` (XNYS, con la sesión nocturna aparte desde dic-2026).
6. `gold.bars_1d_adj` calculado por nosotros, con `adj_version`.
7. Conocimiento P0: EDGAR (bulk nocturno de submissions y companyfacts; Form 4; índices de 8-K y 10-K/Q) para el S&P 500
   desde 2010; `entity_map`; tablas `kn_documents`, `kn_filings`, `kn_insider_tx`.
8. `fx_fix` (Banxico SIE) y FRED básico (tasas, VIX).
9. Orquestación: Task Scheduler con un job diario idempotente; `ops.ingest_runs` y `ops.dq_results`.
10. Respaldo de bronze a R2/B2 **solo si Kike crea la cuenta** (si no, queda pendiente).

**Criterios de salida (medibles):**
- [ ] **Reproducibilidad:** borrar silver/gold y reconstruir desde bronze da tablas idénticas (mismo hash por partición).
- [ ] **Idempotencia:** correr la ingesta del mismo día dos veces no cambia ninguna fila.
- [ ] **Cobertura:** ≥ 99 % de las sesiones de XNYS desde 2005 (o desde el inicio del ETF) presentes para los 40 ETFs; 0
      barras en días sin sesión.
- [ ] **Doble fuente:** cierre ajustado Tiingo vs Alpaca (o vs nuestro ajuste) con discrepancia ≤ 0.5 % en ≥ 99 % de
      los días-símbolo; las excepciones, listadas y explicadas.
- [ ] **Ajustes:** nuestro total return de SPY 2010-2025 difiere ≤ 0.1 %/año del publicado por el emisor del ETF.
- [ ] **Point-in-time:** prueba automática de que ninguna fila de `kn_*` tiene `available_at < published_at` y de que el
      8-K/Form 4 se mapea a la sesión correcta según la hora de aceptación (casos de prueba con 16:45 y 17:45 ET).
- [ ] **Calidad:** las reglas de `ARQUITECTURA.md` §4.3 corren en cada ingesta y una falla dispara alerta.
- [ ] **Seguridad:** `git log -p` no contiene secretos (detect-secrets limpio); ninguna llave en logs.
- [ ] El job diario corre solo **10 sesiones seguidas** sin intervención.
- [ ] Costo de la fase: **0 USD**.

---

## Fase 2 — Gestor de riesgo, laboratorio y backtesting honesto

**Orden obligatorio:** primero el gestor de riesgo, luego la validación, luego el motor, luego las estrategias.

**Alcance:**
1. **`riesgo/`** completo (`ARQUITECTURA.md` §7) con pruebas unitarias y de propiedades; kill switch por archivo,
   variable y Telegram; lista blanca/negra (incluye NS-CMIC).
2. **`validacion/`**: walk-forward, purged K-fold con embargo, CPCV, Deflated Sharpe, PBO, bootstrap/SPA (`arch`).
   Probado contra ejemplos sintéticos con respuesta conocida.
3. **`backtest/`**: motor vectorizado de pesos diarios con modelo de costos (comisión real con mínimos por orden de
   IBKR y Alpaca, spread, deslizamiento, impuestos de transacción, FX), ejecución en t+1. Contrastado con vectorbt/bt.
4. MLflow local; plantilla de **pre-registro**; reporte estándar (§5 de `ARQUITECTURA.md`).
5. **Datos de etapa 1** (Massive Starter + EODHD, ~49 USD/mes) **solo con OK de Kike**, para tener deslistadas y quitar
   el sesgo de supervivencia en las pruebas con acciones.
6. Estrategias en orden: **C1** trend multi-activo con ETFs → **C3** overlay de volatilidad → **C2** rotación sectorial
   → señales de conocimiento (**insiders oportunistas**, **Lazy Prices**, eventos 8-K) → C4 LightGBM en large caps. Asia
   entra vía ETFs proxy (EWY, FXI, MCHI) dentro de C1/C2.
7. Cada estrategia se evalúa **con el capital real previsto** (5k, 10k, 20k MXN) para ver el efecto de los mínimos por
   orden.

**Criterios de salida (medibles):**
- [ ] Gestor de riesgo: 100 % de sus pruebas en verde; prueba de propiedades con ≥ 10,000 secuencias aleatorias sin
      una sola violación de topes; simulacro de kill switch documentado.
- [ ] Validación: DSR y PBO reproducen los valores de ejemplos publicados o sintéticos con error < 1 %.
- [ ] Motor: buy & hold de SPY reproduce el total return del emisor (≤ 0.1 %/año); el mismo C1 en nuestro motor y en
      vectorbt/bt difiere ≤ 0.5 %/año en CAGR con los mismos costos.
- [ ] **Cada estrategia probada** tiene pre-registro, corrida en MLflow y reporte con periodo, universo, costos, DSR,
      PBO y comparación contra SPY y 60/40. Las que fallan, también.
- [ ] **Al menos una estrategia candidata** cumple, neta de costos y con el capital real previsto:
  - DSR > 0.95 contando **todas** las pruebas del grupo;
  - PBO < 0.2;
  - Sharpe neto ≥ el del benchmark **o** correlación con SPY < 0.5 con Sharpe neto > 0.4;
  - max drawdown del backtest ≤ 20 %;
  - resultado estable en el **holdout final** (últimos 12 meses, mirado una sola vez): Sharpe del holdout dentro del
    intervalo de confianza del walk-forward;
  - sin dependencia de un solo parámetro (la mayoría de las variantes razonables también funcionan).
- [ ] **Si ninguna cumple:** reporte "no hay ventaja demostrable con estos datos", se presenta a Kike y se decide si se
      itera (nuevas hipótesis pre-registradas) o se para. **No se pasa a paper "para ver qué pasa".**

---

## Fase 3 — Paper trading en vivo

**Alcance:**
1. OMS + adaptador **`AlpacaPaper`** (gratis, sin fondear). `IbkrPaper` solo si Kike decide abrir y fondear IBKR
   (pendiente #2 de `INVESTIGACION-MERCADOS.md` §9).
2. Corrida diaria automática: después del cierre (datos → señales → pesos → riesgo → órdenes para la siguiente apertura)
   y verificación de fills.
3. Observabilidad completa: Streamlit, alertas, `estado.json` para el HUD de JARVIS, `ops.*`.
4. **Sombra del backtest:** cada día se corre el backtest de ese mismo día con el `SimBroker` para medir la diferencia.
5. Conocimiento: prueba **hacia adelante** de noticias + LLM (si la fuente es gratis) y, solo con OK de Kike, piloto de X
   con tope de 20 USD/mes.
6. VPS (~12 USD/mes) solo si la PC no puede correr los jobs a tiempo.

**Criterios de salida (medibles), tras ≥ 3 meses y ≥ 60 sesiones:**
- [ ] **Operación:** el sistema corrió solo en ≥ 95 % de las sesiones; cada falla tiene causa y corrección documentadas.
- [ ] **Riesgo:** 0 violaciones de topes; el gestor rechazó/recortó lo que debía (revisión de `ops.risk_events`);
      **simulacro de kill switch en vivo** hecho al menos una vez.
- [ ] **Paridad:** correlación de retornos diarios paper vs sombra del backtest ≥ 0.9; deslizamiento medido ≤ 1.5× el
      supuesto en el modelo de costos (si no, se recalibra el modelo y se re-evalúa la fase 2).
- [ ] **Desempeño:** el retorno neto del paper cae dentro del intervalo de confianza esperado por el backtest para ese
      periodo (no se exige que gane: se exige que **se comporte como se predijo**); drawdown ≤ el tope del gestor.
- [ ] **Libro fiscal** simulado genera el reporte anual del art. 129 y el de régimen acumulable sin intervención manual.
- [ ] Reporte final a Kike con la recomendación: ir a real (con qué broker, qué capital, qué estrategia) o no.

---

## Fase 4 — Dinero real chico (solo con OK explícito de Kike)

**Precondiciones:** fase 3 cerrada; Kike resolvió broker (Alpaca si acepta MX, o IBKR), cuenta fondeada por él, y
revisión del contador sobre el régimen de los instrumentos elegidos.

**Reglas:**
1. Escalones: **5,000 MXN** → (3 meses y criterios) → **10,000** → (3 meses y criterios) → **20,000**.
2. **Cada arranque y cada escalón requieren OK explícito de Kike en el momento.** El candado técnico
   (`ARQUITECTURA.md` §8) exige `RADAR_LIVE=1` puesto por él + cuenta en lista blanca + confirmación interactiva.
3. Topes del gestor: pérdida diaria 2 %, drawdown 10 % (pausa y revisión), **pérdida total 15 % del capital asignado =
   fin del experimento real**.
4. Universo de dinero real: solo instrumentos de la lista blanca, **preferentemente listados en el SIC** (régimen del
   10 %), pocas posiciones y rotación baja (los mínimos por orden pesan).
5. Paper sigue corriendo en paralelo como control.

**Criterios para subir de escalón (medibles, por escalón de 3 meses):**
- [ ] 0 violaciones del gestor de riesgo y 0 órdenes fuera del candado.
- [ ] Paridad real vs paper: correlación diaria ≥ 0.9; costos reales ≤ 1.5× los modelados.
- [ ] Retorno neto dentro del intervalo esperado y drawdown < 10 %.
- [ ] Libro fiscal conciliado contra el estado de cuenta del broker (diferencia 0 en cantidades; ≤ 1 MXN por redondeo en
      importes).
- [ ] OK de Kike.

---

## Fase 5 — Más mercados

1. **Asia vía ETFs de EE.UU.** ya entra en las fases 2-4 (EWY, FXI, MCHI, KWEB).
2. **Corea directo (KRX vía IBKR):** después de que el contador aclare el régimen no-SIC y el provisional del art. 126.
   Datos: FinanceDataReader + OpenDART (conocimiento P0 de Corea). Costo de transacción ~0.32 % ida y vuelta → solo
   estrategias de baja rotación.
3. **Hong Kong directo:** lotes por acción, stamp duty 0.1 % por lado, posible informativa del art. 178 (HK/Caimán).
4. **Stock Connect:** al final, solo si se confirma acceso para persona física de México.

**Criterio para abrir un mercado:** una estrategia pre-registrada para ese mercado pasa los criterios de la fase 2 **con
sus costos e impuestos locales**, y el régimen fiscal está validado por el contador.

---

## Riesgos del plan

| Riesgo | Mitigación |
|---|---|
| No hay ventaja demostrable | Es un resultado válido; el criterio de la fase 2 lo detecta antes de gastar en paper o real |
| Sobreajuste disfrazado | Pre-registro, conteo de pruebas, DSR/PBO, holdout de una sola mirada, paper ≥ 3 meses |
| Costos fijos con capital chico | Modelados desde el primer backtest con el capital real; Alpaca o pocas posiciones |
| Alpaca no acepta México | IBKR con baja rotación; o casa de bolsa mexicana sin API (manual asistido) para el capital real |
| Cambio de régimen de mercado (23/5 desde dic-2026, IA) | Sesión explícita, validación contra datos recientes, monitoreo de drift en paper |
| Fragilidad de fuentes gratis | Bronze inmutable + doble fuente + alertas de calidad |
| Fiscal | Libro fiscal desde el paper; contador antes de real y antes de Asia directo |
