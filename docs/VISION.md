# Visión — radar-mercados

> Fuente: brief de Kike del 2026-10-21 (`C:\Dev\_jarvis\notas\proyectos\radar-mercados.md`). Este documento es la
> fuente de verdad de *qué* buscamos y *qué no*. Si algo aquí cambia, cambia con OK de Kike y queda en git.

## 1. Qué buscamos

Una plataforma personal de **datos + trading algorítmico** que:

1. **Cargue, modele y versione bien la historia de mercado** (énfasis en los últimos 1-2 años y lo que viene), porque el
   diferencial de Kike es la arquitectura de datos: lakehouse, modelado, tecnología costo-eficiente.
2. **Busque ventajas de corto plazo realistas** (horizonte de **días a semanas**, no milisegundos) y las valide con
   backtesting honesto contra datos recientes, sin asumir que "el mercado funciona como dice la teoría vieja".
3. **Opere de forma automatizada y diversificada**: primero EE.UU.; después Corea (KRX) y Hong Kong/China si la
   investigación y los costos lo permiten.
4. **Ponga el riesgo por delante**: un gestor de riesgo que existe *antes* que cualquier modelo y que ninguna señal
   puede saltarse.
5. Avance por **iteraciones**: 2-3 meses hasta saber, con evidencia, si algo funciona o no.

## 2. Qué NO buscamos

- **No** es HFT ni scalping de segundos: del otro lado hay fondos con colocación, datos de nivel 3 y costos de
  ejecución que un minorista no tiene.
- **No** es "un modelo de IA que adivina el precio". Los modelos son una pieza; la ventaja realista es
  **disciplina + riesgo estricto + muchos mercados a la vez + horizontes de días-semanas + buena data**.
- **No** perseguimos un Sharpe de backtest espectacular: un backtest muy bonito es primero sospechoso de sobreajuste.
- **No** se opera dinero real hasta que el paper trading lo justifique con criterios medibles (ver `PLAN.md`).
- **No** es asesoría financiera ni fiscal. Lo de impuestos es informativo; las decisiones las valida un contador.

## 3. Premisas aceptadas (Kike + JARVIS, 2026-10-21)

| Premisa | Consecuencia de diseño |
|---|---|
| El corto plazo es el terreno más difícil | Horizonte objetivo días-semanas; intradía solo si la evidencia lo pide |
| El enemigo #1 es el **sobreajuste**, no la manipulación | Walk-forward, purged CV, Deflated Sharpe, registro de *todas* las pruebas (no solo las ganadoras) |
| Los mercados cambiaron en la era de la IA | Todo se valida contra datos recientes; nada se da por hecho por venir de un libro |
| La ventaja es disciplina y amplitud | Sistema 100% automatizado, multi-mercado, con reglas fijas y apagado de emergencia |

## 4. Reglas duras (no se negocian)

1. **Nada de dinero real ni órdenes reales sin Kike.** Ninguna llamada a un endpoint de órdenes de una cuenta real
   sin su OK explícito *en el momento*. Paper trading sí. En código esto se hace cumplir con un candado técnico
   (ver `ARQUITECTURA.md` §Ejecución): el modo real requiere una variable de entorno que solo Kike pone, además de una
   confirmación interactiva.
2. **Credenciales solo por variables de entorno**, nunca en archivos, git, logs ni salidas impresas.
3. **Gestor de riesgo antes que cualquier modelo**: tope de pérdida diaria, tamaño máximo por posición, exposición
   máxima total, interruptor de apagado (kill switch). Ninguna señal llega a ejecución sin pasar por él.
4. **Backtesting honesto**: fuera de muestra, walk-forward, costos reales (comisión, spread, deslizamiento, impuestos
   de transacción donde existan), sin look-ahead y sin sesgo de supervivencia.
5. **Evidencia o nada**: cada afirmación de rendimiento va con su corrida (id de experimento), periodo, universo y
   costos. Sin eso, la afirmación no existe.
6. Commits chicos; `docs\` es la fuente de verdad; `PROGRESS.md` (Done / In progress / Next / Notes) se actualiza al
   cerrar cada paso.

## 5. Dinero y escalamiento

- Capital real considerado: **5,000 / 10,000 / 20,000 MXN**, *solo* después de que el paper trading cumpla los
  criterios de salida de la fase 3 de `PLAN.md` y **siempre con OK explícito de Kike en el momento**.
- Con montos así, los **costos fijos** (datos de mercado mensuales, comisiones mínimas, lotes mínimos en HK) pesan
  muchísimo en el rendimiento porcentual. Esto es una restricción de diseño de primer orden, no un detalle.

## 6. Cómo se ve el éxito

- **A 2-3 meses**: una respuesta honesta, con evidencia, a "¿hay una ventaja explotable después de costos?". Un "no"
  bien documentado también es éxito: evita perder dinero.
- **Plataforma**: historia limpia y reproducible (bronze/silver/gold), backtests reproducibles por id, paper trading
  corriendo solo, riesgo auditado, y un tablero que después se pinta en el HUD de JARVIS.
