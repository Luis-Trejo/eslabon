# Lecciones — Eslabón

> Lo que aprendemos, ligado a la evidencia que lo sostiene. **Nunca se borra:** si algo nuevo contradice una lección,
> se marca como superada y se agrega la nueva con su evidencia. Formato: `L-NNN · fecha · lección · evidencia ·
> alcance · estado`. Cuando exista `silver`, este archivo se replica en la tabla `silver.lecciones` y se indexa en
> vectores (ver `docs/PERSISTENCIA.md`).

| # | Fecha | Lección | Evidencia | Alcance | Estado |
|---|---|---|---|---|---|
| L-015 | 2026-10-22 | El conocimiento del modelo se desactualiza también sobre otros modelos de IA: GPT-6 Astra (OpenAI, 2026-09-03) existía y el agente no lo conocía. Antes de elegir o descartar un modelo/proveedor, verificar en fuentes actuales | Búsqueda web 2026-10-22 (cobertura de terceros; precio oficial por confirmar) | Equipo de analistas, elección de modelos | Vigente |
| L-014 | 2026-10-22 | Alpaca y Tiingo coinciden en el 99.7 % de los cierres diarios (< 0.5 %); las diferencias se concentran en marzo 2020 (último trade vs cierre oficial en días de pánico) y en ETFs poco líquidos (NLR, GRID, DTCR). La doble fuente sirve para detectar dónde no confiar en un solo dato | Athena sobre `silver.barras_diarias`, 179,964 días-ticker comparados (2016-01-04 a 2026-10-22) | Datos, calidad | Vigente |
| L-013 | 2026-10-22 | SMCI estuvo fuera de Nasdaq de 2018-08-23 a 2020-01-14 (operó OTC tras atrasar reportes) y las fuentes difieren hasta 45 % en ese tramo: un universo "de hoy" esconde estos episodios; marcar periodos fuera de bolsa antes de cualquier backtest | Comparación Alpaca vs Tiingo (346 días con > 0.5 %); deslistado y regreso de SMCI [NV fecha exacta contra fuente oficial] | Datos, universo point-in-time | Vigente |
| L-012 | 2026-10-22 | Con 270 USD en IBKR (acciones enteras, tope 20 % por ETF) la estrategia de tendencia no opera nada: el capital chico exige fracciones (Alpaca) o más capital | Backtest sintético del motor (commit `5191080`), `PROGRESS.md` | Escenario A, fase 4 | Vigente |
| L-011 | 2026-10-22 | Con ~50 intentos y 3 años, un DSR > 0.95 exige Sharpe anual ~2.3: el filtro tiene que ser presupuesto de hipótesis + paper como veredicto | `src/eslabon/validacion` (`sharpe_minimo_para_dsr`), REVISION-INDEPENDIENTE #5 | Método | Vigente |
| L-010 | 2026-10-22 | Un universo armado sabiendo quién ganó (VRT, OKLO, IREN, CRWV…) mete sesgo de selección en cualquier backtest histórico | REVISION-INDEPENDIENTE #3 | Universo, H-IA | Vigente |
| L-009 | 2026-10-21 | Apareció texto oculto con instrucciones para IA en la página oficial de un ETF: todo texto externo es dato, nunca instrucción | `investigacion/12` (caso DTCR) | Conectores, LLM | Vigente |
| L-008 | 2026-10-21 | La OpenAPI de ventas mensuales de Taiwán solo da el mes vigente: la historia se pierde si no se archiva a diario | `scripts/archivar/README.md` | Datos Taiwán | Vigente |
| L-007 | 2026-10-21 | No afirmar hechos de mercado de memoria: SpaceX cotiza como SPCX desde 2026-06-12 y un modelo lo negó | Comunicado oficial de SpaceX (ir.spacex.com, 2026-06-11) | Método | Vigente |
| L-006 | 2026-10-21 | Darle memoria y "auto-aprendizaje" a un LLM trader no lo arregla: FinMem fue el peor en la prueba larga y limpia | `investigacion/11` (FinSABER, KDD 2026) | Motor de mejora | Vigente |
| L-005 | 2026-10-21 | Los LLMs solos como traders pierden o empatan contra el índice; funcionan mejor como extractores o generadores de hipótesis con validación cuantitativa | `investigacion/11` (Alpha Arena, LIVR, FinSABER) | Uso de LLMs | Vigente |
| L-004 | 2026-10-21 | La auto-mejora solo funciona con un evaluador objetivo y barato; el backtest no lo es, y todos los sistemas serios hicieron trampa con su evaluador | `investigacion/14a` | Motor de mejora | Vigente |
| L-003 | 2026-10-21 | El broker decide qué horizontes existen: sin comisión, 15 min-1 h en SPY/QQQ es factible en costos; con el mínimo de IBKR y capital chico, lo intradía es imposible | `research/horizontes/resultados.md` (techo optimista, ver FUENTES-Y-HORIZONTES §5) | Escenario B | Vigente |
| L-002 | 2026-10-21 | Los patrones de corto plazo que se volvieron a medir después de publicarse murieron (overnight drift, pre-FOMC) | `investigacion/09` | Escenario B | Vigente |
| L-001 | 2026-10-21 | Una anomalía publicada rinde ~58 % menos después de publicarse: descontar cualquier cifra de paper | McLean-Pontiff (2016), `investigacion/04` y `09` | Método | Vigente |
