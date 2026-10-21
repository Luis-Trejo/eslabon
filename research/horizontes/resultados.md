# Resultados: margen por horizonte (generado por `medir.py`)

Generado: 2026-10-21 11:06 · Fuente: Yahoo vía yfinance (NO oficial; exploración).
Ventana 1 min: últimos ~28 días de sesión regular. Diario: 10 años ajustados.
Spread: mediana de 30 días publicada por el emisor (1 tick; EWY 2.5 ticks). Tarifa SEC 20.60 USD por millón vendido; FINRA TAF 0 en 2026. Sin deslizamiento extra: es el mejor caso para órdenes chicas en ETFs líquidos.

**Cómo leer:** `acierto mínimo` = porcentaje de operaciones que tendrías que atinar (dirección) solo para no perder, si cada ganancia y cada pérdida mide lo que se mueve en promedio el instrumento en ese horizonte. Es un piso de costos, no una predicción de que se pueda lograr.

## Escenario: Alpaca, 1,000 USD

Acierto mínimo para empatar (con ganancias y pérdidas del tamaño del movimiento medio). `—` = imposible (el costo supera el movimiento medio).

| Ticker | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|
| SPY | 59.4 % | 54.2 % | 52.5 % | 51.1 % | 50.2 % | 50.1 % | 50.0 % |
| QQQ | 56.4 % | 52.8 % | 51.6 % | 50.8 % | 50.2 % | 50.1 % | 50.0 % |
| IWM | 60.8 % | 54.7 % | 52.6 % | 51.3 % | 50.3 % | 50.1 % | 50.1 % |
| DIA | 60.2 % | 54.5 % | 52.6 % | 51.2 % | 50.3 % | 50.1 % | 50.1 % |
| TLT | 85.5 % | 65.5 % | 58.8 % | 53.8 % | 51.1 % | 50.5 % | 50.2 % |
| GLD | 59.8 % | 54.4 % | 52.6 % | 51.3 % | 50.3 % | 50.1 % | 50.1 % |
| XLK | 60.6 % | 54.6 % | 52.5 % | 51.3 % | 50.3 % | 50.2 % | 50.1 % |
| XLF | 88.4 % | 67.8 % | 60.6 % | 55.0 % | 51.1 % | 50.5 % | 50.2 % |
| XLE | 72.2 % | 59.9 % | 55.4 % | 52.9 % | 50.7 % | 50.3 % | 50.1 % |
| EEM | 82.8 % | 64.7 % | 58.6 % | 54.1 % | 51.0 % | 50.4 % | 50.2 % |
| EWY | 65.2 % | 56.8 % | 54.0 % | 52.0 % | 50.7 % | 50.3 % | 50.1 % |
| FXI | — | 89.6 % | 72.2 % | 60.0 % | 51.3 % | 50.6 % | 50.3 % |
| MCHI | — | 73.8 % | 63.8 % | 56.0 % | 50.9 % | 50.4 % | 50.2 % |
| KWEB | — | 86.1 % | 70.4 % | 59.4 % | 51.3 % | 50.6 % | 50.3 % |
| AAPL | 56.2 % | 52.9 % | 51.7 % | 50.9 % | 50.2 % | 50.1 % | 50.0 % |
| NVDA | 56.9 % | 53.1 % | 51.7 % | 50.9 % | 50.1 % | 50.1 % | 50.0 % |

## Escenario: IBKR Tiered, 1,000 USD

Acierto mínimo para empatar (con ganancias y pérdidas del tamaño del movimiento medio). `—` = imposible (el costo supera el movimiento medio).

| Ticker | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|
| SPY | — | — | — | 74.3 % | 55.0 % | 52.3 % | 51.0 % |
| QQQ | — | — | 83.9 % | 66.2 % | 53.7 % | 51.7 % | 50.8 % |
| IWM | — | — | 85.3 % | 66.7 % | 53.7 % | 51.6 % | 50.8 % |
| DIA | — | — | 98.5 % | 73.3 % | 55.3 % | 52.4 % | 51.1 % |
| TLT | — | — | — | 72.3 % | 56.1 % | 53.0 % | 51.4 % |
| GLD | — | — | 90.8 % | 69.9 % | 55.1 % | 52.2 % | 51.1 % |
| XLK | — | 98.7 % | 76.8 % | 63.4 % | 53.5 % | 51.6 % | 50.8 % |
| XLF | — | — | 98.1 % | 72.5 % | 54.9 % | 52.2 % | 51.0 % |
| XLE | — | — | 78.1 % | 65.0 % | 53.5 % | 51.5 % | 50.7 % |
| EEM | — | — | 92.3 % | 70.1 % | 54.7 % | 52.2 % | 51.1 % |
| EWY | — | 83.1 % | 69.7 % | 59.7 % | 53.4 % | 51.5 % | 50.7 % |
| FXI | — | — | — | 81.6 % | 54.2 % | 51.9 % | 50.9 % |
| MCHI | — | — | — | 75.2 % | 53.8 % | 51.7 % | 50.8 % |
| KWEB | — | — | — | 74.4 % | 53.3 % | 51.5 % | 50.7 % |
| AAPL | — | 93.5 % | 75.4 % | 63.5 % | 53.0 % | 51.3 % | 50.6 % |
| NVDA | — | 86.0 % | 69.9 % | 60.2 % | 51.7 % | 50.7 % | 50.4 % |

## Escenario: IBKR Tiered, 270 USD

Acierto mínimo para empatar (con ganancias y pérdidas del tamaño del movimiento medio). `—` = imposible (el costo supera el movimiento medio).

| Ticker | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|
| SPY | — | — | — | — | 67.9 % | 58.1 % | 53.7 % |
| QQQ | — | — | — | — | 63.3 % | 56.0 % | 52.9 % |
| IWM | — | — | — | — | 62.8 % | 55.7 % | 52.7 % |
| DIA | — | — | — | — | 68.8 % | 58.5 % | 53.7 % |
| TLT | — | — | — | — | 69.8 % | 59.6 % | 54.5 % |
| GLD | — | — | — | — | 68.0 % | 57.8 % | 54.0 % |
| XLK | — | — | — | 96.1 % | 62.2 % | 55.6 % | 52.7 % |
| XLF | — | — | — | — | 65.2 % | 56.7 % | 53.1 % |
| XLE | — | — | — | 97.6 % | 61.0 % | 54.6 % | 52.1 % |
| EEM | — | — | — | — | 64.9 % | 56.8 % | 53.5 % |
| EWY | — | — | — | 80.5 % | 60.6 % | 54.7 % | 52.3 % |
| FXI | — | — | — | — | 61.9 % | 55.4 % | 52.6 % |
| MCHI | — | — | — | — | 61.5 % | 55.2 % | 52.4 % |
| KWEB | — | — | — | — | 58.6 % | 54.0 % | 51.9 % |
| AAPL | — | — | — | 97.6 % | 60.4 % | 54.5 % | 52.0 % |
| NVDA | — | — | — | 85.3 % | 55.9 % | 52.6 % | 51.3 % |

## Movimiento medio |retorno| por horizonte (pb = 0.01 %)

| Ticker | spread emisor | spread Abdi-Ranaldo | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|---|---|
| SPY | 0.13 | 0.53 | 1.8 | 4.0 | 6.8 | 15.1 | 73.4 | 162.9 | 354.5 |
| QQQ | 0.14 | 0.90 | 2.7 | 6.1 | 10.8 | 22.7 | 98.7 | 220.6 | 451.3 |
| IWM | 0.36 | 0.79 | 2.6 | 6.0 | 10.7 | 22.6 | 103.1 | 231.0 | 482.3 |
| DIA | 0.19 | 0.73 | 1.9 | 4.4 | 7.6 | 15.9 | 69.9 | 154.8 | 351.0 |
| TLT | 1.25 | 0.72 | 2.0 | 4.7 | 8.2 | 18.9 | 69.1 | 142.5 | 306.4 |
| GLD | 0.26 | 0.94 | 2.4 | 5.3 | 9.2 | 18.7 | 73.2 | 168.8 | 328.0 |
| XLK | 0.53 | 1.15 | 3.5 | 7.9 | 14.4 | 28.9 | 109.6 | 239.7 | 492.1 |
| XLF | 1.78 | 1.08 | 2.6 | 5.6 | 9.3 | 20.0 | 91.9 | 207.0 | 456.7 |
| XLE | 1.48 | 1.54 | 3.8 | 8.5 | 15.4 | 29.0 | 125.6 | 298.3 | 658.3 |
| EEM | 1.57 | 1.19 | 2.7 | 6.1 | 10.4 | 21.8 | 93.2 | 204.1 | 401.4 |
| EWY | 1.60 | 2.43 | 5.9 | 13.3 | 22.4 | 45.5 | 131.0 | 295.7 | 603.9 |
| FXI | 3.03 | 1.05 | 1.8 | 4.1 | 7.3 | 16.2 | 122.1 | 270.2 | 564.6 |
| MCHI | 2.00 | 0.91 | 2.0 | 4.6 | 8.0 | 18.2 | 121.8 | 269.9 | 592.2 |
| KWEB | 4.21 | 1.98 | 2.8 | 6.1 | 10.8 | 23.4 | 175.6 | 383.0 | 815.7 |
| AAPL | 0.29 | 1.52 | 4.0 | 8.6 | 14.8 | 27.8 | 126.6 | 296.6 | 649.6 |
| NVDA | 0.45 | 2.09 | 4.8 | 10.6 | 19.2 | 37.7 | 224.5 | 520.3 | 1049.7 |

Abdi-Ranaldo (2017) estimado sobre barras de 1 min sale 2-4× arriba del spread publicado: sirve como escenario pesimista (incluye algo de ruido de microestructura).

## Costo anual de rotar todo el capital en cada intervalo (SPY, QQQ, EWY)

| Ticker | Escenario | 1 min | 5 min | 15 min | 1 hora | 1 día | 1 semana | 1 mes |
|---|---|---|---|---|---|---|---|---|
| SPY | Alpaca, 1,000 USD | 330 % | 66 % | 22 % | 5 % | 1 % | 0 % | 0 % |
| SPY | IBKR Tiered, 1,000 USD | 7,209 % | 1,442 % | 481 % | 120 % | 18 % | 4 % | 1 % |
| SPY | IBKR Tiered, 270 USD | 25,810 % | 5,162 % | 1,721 % | 430 % | 66 % | 13 % | 3 % |
| QQQ | Alpaca, 1,000 USD | 338 % | 68 % | 23 % | 6 % | 1 % | 0 % | 0 % |
| QQQ | IBKR Tiered, 1,000 USD | 7,217 % | 1,443 % | 481 % | 120 % | 19 % | 4 % | 1 % |
| QQQ | IBKR Tiered, 270 USD | 25,818 % | 5,164 % | 1,721 % | 430 % | 66 % | 13 % | 3 % |
| EWY | Alpaca, 1,000 USD | 1,771 % | 354 % | 118 % | 30 % | 5 % | 1 % | 0 % |
| EWY | IBKR Tiered, 1,000 USD | 8,651 % | 1,730 % | 577 % | 144 % | 22 % | 4 % | 1 % |
| EWY | IBKR Tiered, 270 USD | 27,251 % | 5,450 % | 1,817 % | 454 % | 70 % | 14 % | 3 % |
