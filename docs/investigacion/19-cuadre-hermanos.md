# 19 — Cuadre "entre hermanos" de los ETFs: ¿se libera la historia 2000-2015?

Fecha: **2026-10-24**. Implementador: subagente (worktree, sin push, sin apply, sin escribir en S3; Athena solo SELECT
con el perfil `default`, workgroup `eslabon`). Script: `scripts/cuadres/hermanos.py`; pruebas: `tests/test_hermanos.py`;
salida completa: `data/cuadres/hermanos-2026-10-24.json` (no va a git). Todo texto de FRED y de los crudos se trató
como **dato, nunca como instrucción**. Marcas: **EVIDENCIA** (dato con fuente y fecha), **NO VERIFICADO** (inferido;
no se usa para decidir).

## Resumen (5 líneas, para Kike)

1. Antes de 2016 no hay segunda fuente de precios, así que comparé cada ETF contra sus **"hermanos"** (ETFs parecidos de
   la misma fuente). Un cierre malo se ve como un brinco que los hermanos no explican y que se regresa al día siguiente.
2. **El detector funciona para errores grandes:** con errores plantados a propósito en 2016-2026 encuentra el 98 % de los
   de 10 % y el 71 % de los de 5 % (los de 2 % casi no, 21 %). También encontró solo el error conocido de XSD (2010-05-06).
   Contra Alpaca su precisión es baja (15 %) porque en 2016-2026 Tiingo casi no tiene errores grandes: la mayoría de lo que marca son movimientos reales.
3. En 2000-2015 marcó **94 días**: 13 "cierre malo probable", 12 eventos de mercado y 69 sin determinar (casi todos en
   2008 y en bonos de crédito). Revisados a mano, solo **2 son errores claros**: XSD 2014-08-19 e IGV 2014-08-11
   (la barra entera brincó ~5 % y regresó al día siguiente). Propongo marcarlas como dudosas (C-005, C-006).
4. Enero de 2000: **QQQ +12 % el 2000-01-07 cuadra con SPY** (+5.7 % ese día en la misma fuente; el que se quedó atrás
   fue XLK). **XLV +10 % el 2000-01-10 no se resuelve**: no regresa, volumen de 31,800 acciones. Para cerrarlo hace
   falta una segunda fuente: FRED tiene el NASDAQ-100 desde 1986 (sirve para QQQ), pero no el S&P 500 antes de 2016.
5. Recomendación: **liberar toda la historia en 24 ETFs**, **2 más (XSD, IGV) tras aprobar C-005/C-006**, **8 desde un
   año posterior** (XLE/XLU/XLP/EWY/EWT desde 2002, XLV desde 2000-02, HYG 2009, MCHI 2012: poco operados o sin poder
   del detector), **no liberar GLD** (sin hermanos ni segunda fuente) **ni XLRE** (57 barras); 5 sin historia previa.

## 1. Método

- **Datos (EVIDENCIA, Athena 2026-10-24):** `eslabon.barras_diarias` fuentes `tiingo` y `alpaca` de los 41 ETFs de
  referencia (326,693 barras), splits y dividendos de `eslabon.acciones_corporativas`, correcciones vigentes de
  `config/correcciones_precios.json` (C-001..C-004), y `eslabon.macro_diaria` (DGS10 desde 1962, DGS2 desde 1976,
  DTWEXBGS desde 2006; última vintage por fecha).
- **Rendimientos:** log, corregidos por splits (Tiingo + `manual`), saltando `barras_dudosas`
  (`rendimientos_corregidos`) y **totales** (dividendos con ex en el intervalo / cierre previo). Esto último fue
  necesario: sin dividendos el detector marcaba las distribuciones de fin de año (EWT −15.6 % el 2022-12-13, UUP
  −6 % el 2023-12-18) y la distribución de XLRE a los tenedores de XLF el 2016-09-19 (Tiingo la registra como dividendo
  de 4.44; **Alpaca solo trae 0.139** — su rendimiento total ese día sale −17.7 %: es un error de **Alpaca**, no de Tiingo).
- **Grupos de hermanos** (documentados en `GRUPOS` del script): mercado EE.UU. entre sí; sectores SPDR con SPY/RSP/DIA y
  sectores afines; semis SMH↔SOXX↔XSD↔XLK/QQQ; temáticos con sus capas; países asiáticos entre sí (+SPY); TLT/IEF/SHY
  entre sí y con **−ΔDGS10/−ΔDGS2** de FRED; HYG↔LQD/SPY/IWM; LQD↔IEF/TLT/DGS10/HYG; UUP con **DTWEXBGS**; GLD con
  UUP/TLT/COPX (débiles).
- **Detector:** para cada hermano, regresión `r_obj = a + b·r_h` en una ventana **móvil hacia atrás** de 250
  rendimientos (mín. 60) y escala robusta del residuo (1.4826·MAD). El z del día es el **menor |z| de los dos hermanos
  con mayor R²** (≥ 0.2): un cierre malo del ETF tiene que contradecir a sus dos mejores hermanos, y un cierre malo de
  un hermano no basta para marcar al ETF (prueba unitaria). Sin hermanos fuertes, z contra la volatilidad propia.
  Excepción documentada: los primeros días de cada serie (menos de 60 rendimientos previos) usan los primeros 250
  rendimientos de la serie (`arranque`, mira hacia adelante; es control de calidad, no señal). Se marca **|z| > 6**.
- **Ida y vuelta:** día marcado cuyo día siguiente tiene z de signo contrario, |z| ≥ 3 y residuo de tamaño parecido
  (cociente 0.5-2). Usa el día siguiente (permitido en control de calidad).
- **Clasificación:** `CIERRE_MALO_PROBABLE` si la barra es plana con volumen normal o el cierre cae fuera de
  [mínimo, máximo]; si no, `EVENTO_DE_MERCADO` si ≥ 75 % de los hermanos se movieron con |z propio| ≥ 3 en la misma
  dirección; si no, `CIERRE_MALO_PROBABLE` si hay ida y vuelta **con hermanos en calma** (mediana de |z propio| < 2, o
  residuo ≥ 3 veces su movimiento típico) o volumen anómalo con cierre en el extremo y redondo; si no, `NO_DETERMINADO`.
  La condición de calma salió de la calibración: en crisis los rebotes reales también "van y vuelven" (LQD y UUP en
  2020-03, SPY 2025-04-09).

## 2. Calibración 2016-2026 (dos fuentes): ¿el detector sirve?

Detector corrido **solo sobre Tiingo** (hermanos también de Tiingo, como antes de 2016); verdad = Alpaca en el mismo
intervalo: discrepancia real si |r_tiingo − r_alpaca| > 1 %.

| Umbral | Marcas (de 105,938 días-ETF) | Con discrepancia | Precisión | Recall (de 155 discrepancias) |
|---|---|---|---|---|
| \|z\| > 4 | 407 | 20 | 4.9 % | 12.9 % |
| \|z\| > 5 | 179 | 17 | 9.5 % | 11.0 % |
| **\|z\| > 6** | **103** | **15** | **14.6 %** | **9.7 %** |
| \|z\| > 8 | 41 | 7 | 17.1 % | 4.5 % |

Recall a |z| > 6 por tamaño de la discrepancia: 1-2 %: 5 de 99; 2-5 %: 9 de 50; > 5 %: 1 de 6.

**Por qué precisión y recall salen bajos (y por qué eso no invalida el detector):**
- Las 155 discrepancias son casi todas **chicas** (99 entre 1 y 2 %) y se concentran en **marzo de 2020** (cierre
  oficial contra último trade, en todos los ETFs a la vez: los hermanos se mueven igual, por diseño no se ve) y en
  **NLR** (poco líquido). Las 6 mayores a 5 % son XLF 2016-09-19 (error de **Alpaca**, ver §1), XLF/XLE/XLRE/EWY en
  2020-03-12..17 y LQD 2020-03-16/17. **Ninguna es un cierre malo aislado de Tiingo**: no hay qué encontrar.
- De las 103 marcas, 56 son de marzo de 2020 y el resto son movimientos reales en los que **ambas fuentes coinciden**
  (p. ej. FXI −9.2 % y MCHI −10.8 % el 2024-10-08; SMH +8.6 % el 2023-05-25). El detector no es un juez: es una lista
  corta para revisar (0.10 % de los días).
- La clase importante, `CIERRE_MALO_PROBABLE`, salió en **8 días (5 barras)** en 10.8 años y **ninguna** con discrepancia
  contra Alpaca: es la **tasa de falsas alarmas de base** (≈ 0.5 barras/año en todo el universo). Antes de 2016 hay que
  esperar algo parecido de falsas alarmas.

**La prueba de que sirve (recall con errores plantados, EVIDENCIA del script):** 300 cierres de Tiingo 2016-2026
multiplicados por (1 ± tamaño), al azar:

| Error plantado | Detectados | Recall | Clasificados como cierre malo |
|---|---|---|---|
| 2 % | 63/300 | 21.0 % | 63 |
| 5 % | 214/300 | 71.3 % | 213 |
| 10 % | 294/300 | 98.0 % | 294 |
| 20 % | 299/300 | 99.7 % | 299 |

**Recuperación de un error real conocido:** sin aplicar C-002, el detector encuentra XSD 2010-05-06 (z = −125 y +90 al
día siguiente) y lo clasifica `CIERRE_MALO_PROBABLE`, aun siendo el día del *flash crash* (por eso existe la regla
"residuo ≥ 3 veces el movimiento de los hermanos").

Conclusión: **sirve para errores ≥ 5-10 %**, que son los que rompen un backtest (los casos de L-025 son de 10-12 %).
No sirve para errores de 1-2 % ni para errores comunes a todo el mercado el mismo día.

## 3. 2000-2015 (Tiingo, fuente única): días marcados

**94 días marcados: 13 CIERRE_MALO_PROBABLE (10 barras), 12 EVENTO_DE_MERCADO, 69 NO_DETERMINADO.** Por año: 2008: 41,
2007: 12, 2011: 11, 2014: 10, 2015: 5, resto ≤ 3. Por ETF: LQD 17, HYG 16, GLD 7, XLV 5, el resto ≤ 4; **SPY, QQQ, DIA,
XLK, XLI, XLB, SOXX, PHO, EWY (salvo 2 eventos), IEF (1)**: nada o casi nada.

### 3.1 Las 10 barras "cierre malo probable", revisadas a mano (o/h/l/c, volumen; EVIDENCIA Athena 2026-10-24)

| ETF | Fecha | r | Hermanos ese día | Barra | Veredicto manual |
|---|---|---|---|---|---|
| **XSD** | **2014-08-19** | +5.17 %, luego −1.95 % | SOXX +0.71 %, SMH +0.6 %, XLK +0.6 % | o 78.05 = h 78.05, l 76.76, c 76.89, v 53,400; día previo c 73.11; siguiente o 74.02 | **ERROR**: la barra entera está ~5 % arriba (la apertura ya brinca +6.8 % sin nada en los hermanos) y regresa. Mismo patrón que C-002 → **C-005** |
| **IGV** | **2014-08-11** | +4.99 %, luego −4.55 % | XLK +0.49 %, QQQ +0.6 %, SPY +0.3 % | o 89.27, h 89.29, l 88.79, c 89.01, **v 415,700 (12× la mediana)**; previo c 84.78; siguiente o 85.12 | **ERROR**: barra entera desplazada ~5 % con volumen anómalo y regreso completo → **C-006** |
| LQD | 2014-07-14 | −1.18 %, luego +0.88 % | IEF −0.22 %, HYG 0.0 % | o 117.67, h 117.92, c 117.64, v 690,900 | Sospechoso pero chico (1.2 %); sin evidencia fuerte. NO_DETERMINADO |
| LQD | 2008-09-29 | −9.11 %, luego +9.77 % | HYG −8.1 %, IEF +1.4 % | l 80.00, c 81.80; siguiente c = h 89.79 | Plausible real: dislocación de ETFs de crédito en crisis (el mismo patrón aparece en 2020-03 en **ambas** fuentes). NO_DETERMINADO |
| HYG | 2011-06-16 | −1.78 %, luego +1.10 % | LQD −0.2 %, SPY +0.2 % | v 7.1 M (5.8×) | Chico, con volumen alto (operado de verdad). NO_DETERMINADO |
| EWJ | 2008-03-14 | −6.64 %, luego +2.86 % | EWY −4.3 %, EWT −3.1 % | c = l 11.53, v 40.7 M | Regreso parcial; volumen alto; los hermanos también cayeron fuerte. Plausible real. NO_DETERMINADO |
| FXI | 2007-08-27 | +6.57 %, luego −8.08 % | EWY −2.1 %, EWT −2.4 % | o 147.9, h 154.54, c 153.07, v 6.4 M | Barras coherentes (huecos de apertura y rangos amplios) en la burbuja china de 2007 (NO VERIFICADO el motivo). NO_DETERMINADO |
| FXI | 2007-10-17 | +9.77 %, luego −2.74 % | EWY +1.5 %, EWT +1.3 % | c = h 218.48, v 13.3 M (2.9×) | Igual que arriba. NO_DETERMINADO |
| XSD | 2008-11-18 | −7.47 % | SOXX −2.3 % | v 4,200 | ETF casi sin operaciones en 2008: precio rancio, no error de la fuente. NO_DETERMINADO |
| MCHI | 2011-10-04 | −4.05 %, luego +6.16 % | FXI +0.1 % | **v 700** | MCHI recién listado (2011-03) con cientos de acciones al día: precios rancios. Ver recomendación |

### 3.2 Eventos de mercado (12)

DIA 2008-10-28, RSP/XLV/XLY/EWY 2008-10-13, EWY 2008-10-30, XLF 2007-08-06, HYG 2008-09-17/09-29/10-13, GRID 2011-08-10
y 2015-08-24: en todos, ≥ 75 % de los hermanos se movieron con |z propio| ≥ 3 en la misma dirección (EVIDENCIA del
script). No se tocan.

### 3.3 No determinados (69)

Casi todos en LQD (13) y HYG (12) durante 2007-2008, GLD (7, sin hermanos: z contra su propia volatilidad) y días de
crisis (2008-09/10, 2011-08). Ninguno tiene ida y vuelta con hermanos en calma ni defecto físico de barra; la mayoría
son movimientos que **persisten** (no regresan), que es lo contrario de un cierre malo. Lista completa en el JSON
(`pre2016.eventos`). Casos de enero de 2000:

- **QQQ 2000-01-07 (+12.36 %):** **no se marca**. Contra XLK el z es +7.7, pero contra SPY es +0.3: SPY subió +5.65 % ese
  día en la misma fuente (log), DIA +3.3 %, XLP +6.2 %. El rezagado es **XLK** (+1.74 %, volumen 686,000, y +3.8 % al
  día siguiente con apertura en 53.0). QQQ abre el 2000-01-10 en 182 (cierre previo 180): sin regreso. **No hay
  evidencia de error en QQQ**; un error común a todo el mercado ese día (todas las series de Tiingo a la vez) no se
  puede descartar con hermanos: requiere el NASDAQ-100 de FRED (§4).
- **XLV 2000-01-10 (+10.20 %):** marcado (z +8.0, modo arranque), NO_DETERMINADO: la apertura ya está en 32.25 (+8 %),
  el nivel **se queda** (31.4-32.4 los días siguientes), volumen de 31,800 acciones. No parece un cierre malo aislado;
  puede ser un precio real de un ETF casi sin operaciones o un nivel mal registrado. Sin segunda fuente no se resuelve.
- **Calidad 2000-2001 de los sectores SPDR:** R² mediano con sus mejores hermanos muy bajo en 2000-2001: XLE 0.07/0.07,
  XLU 0.14/0.10, XLP 0.32/0.11, XLB 0.26/0.27, XLV 0.35/0.41, XLY 0.40/0.37 (desde 2002-2003 sube a 0.5-0.9). Puede ser
  rotación sectorial real o precios rancios de ETFs poco operados; con una sola fuente no se distingue. Lo mismo EWY
  (0.15/0.18) y EWT (0.07/0.18) en 2000-2001, y HYG (0.11/0.12) en 2007-2008.

## 4. Segunda fuente: índices diarios largos en FRED (consultado 2026-10-24)

| Serie | Historia (EVIDENCIA) | Términos | Uso propuesto |
|---|---|---|---|
| `NASDAQ100` | 1986-01-02 a 2026-10-23, diaria al cierre, fuente Nasdaq, Inc. — https://fred.stlouisfed.org/data/NASDAQ100.txt | "Copyrighted: Pre-Approval Required" (https://fred.stlouisfed.org/series/NASDAQ100) | **Agregar**: cuadre directo de QQQ 2000-2015 (incluido 2000-01-07) y hermano externo de XLK |
| `NASDAQCOM` | 1971-02-05 a 2026-10-23, fuente Nasdaq, Inc. — https://fred.stlouisfed.org/data/NASDAQCOM.txt | "Copyrighted: Pre-Approval Required" | Opcional: hermano externo de QQQ/XLK/IGV |
| `SP500` | Solo 10 años de historia diaria por acuerdo con S&P DJI (https://fred.stlouisfed.org/series/SP500) | Reproducción prohibida sin permiso escrito | **No sirve** para antes de 2016 |
| `DJIA` | 2016-10-24 a 2026-10-23 (https://fred.stlouisfed.org/data/DJIA.txt) | Igual que SP500 | **No sirve** para antes de 2016 |
| LBMA oro (`GOLDAMGBD228NLBM`) | Eliminada: aviso de FRED del 2022-01-10, "All series from the datasets below will be deleted", efectivo 2022-01-31 | — | **No hay** segunda fuente de oro en FRED para GLD |
| `DGS10`, `DGS2`, `DTWEXBGS` | Ya ingeridas (`config/fred_series.json`) | Fed H.15/H.10 | **Ya usadas** aquí como hermanos externos de TLT/IEF/LQD, SHY y UUP |

Términos: las series de Nasdaq dicen "Pre-Approval Required" para compartir; para uso interno y personal (cuadre, nunca
publicar ni pasar a terceros) es el mismo régimen que las de ICE ya ingeridas. **NO VERIFICADO** el texto legal
completo (la página legal enlazada no se leyó). No se descargó nada a `bronze` ni se tocó `config/fred_series.json`.

## 5. Correcciones propuestas (NO aplicadas; formato de `config/correcciones_precios.json`)

Evidencia fuerte solo en dos barras. Nunca precio sustituto.

```json
{
  "id": "C-005",
  "ticker": "XSD",
  "fecha": "2014-08-19",
  "tipo": "cierre_erroneo",
  "fuente_afectada": "tiingo",
  "motivo": "Toda la barra esta ~5 % arriba de su vecindad: apertura 78.05 (= maximo) contra cierre previo 73.11 y apertura siguiente 74.02, sin movimiento en los hermanos (SOXX +0.71 %, SMH +0.6 %, XLK +0.6 % ese dia). Rendimiento +5.17 % y regreso al dia siguiente (z = +8.2 contra sus dos mejores hermanos, ida y vuelta con hermanos en calma). Mismo patron de barra desplazada que C-002. No se propone precio sustituto.",
  "evidencia": [
    {"url": "athena:eslabon.barras_diarias fuente=tiingo XSD 2014-08-14..2014-08-22", "fecha": "2026-10-24", "que": "08-18 c=73.11; 08-19 o/h/l/c = 78.05/78.05/76.76/76.89 v=53400; 08-20 o=74.02 c=75.39"},
    {"url": "athena:eslabon.barras_diarias fuente=tiingo SOXX/SMH/XLK 2014-08-19", "fecha": "2026-10-24", "que": "SOXX +0.71 %, SMH +0.6 %, XLK +0.6 % el 2014-08-19 en la misma fuente"},
    {"url": "data/cuadres/hermanos-2026-10-24.json#pre2016", "fecha": "2026-10-24", "que": "Detector entre hermanos (docs/investigacion/19): z=+8.23, ida_y_vuelta, CIERRE_MALO_PROBABLE"}
  ],
  "autor": "agente implementador (Claude) por encargo de Kike",
  "registrado": "2026-10-24",
  "estado": "propuesta"
},
{
  "id": "C-006",
  "ticker": "IGV",
  "fecha": "2014-08-11",
  "tipo": "cierre_erroneo",
  "fuente_afectada": "tiingo",
  "motivo": "Toda la barra esta ~5 % arriba de su vecindad (apertura 89.27, minimo 88.79, contra cierre previo 84.78 y apertura siguiente 85.12) con volumen 415,700, 12 veces la mediana de 20 dias, sin movimiento en los hermanos (XLK +0.49 %, QQQ +0.6 %, SPY +0.3 %). Rendimiento +4.99 % y -4.55 % al dia siguiente (z = +8.5 y -9.2). No se propone precio sustituto.",
  "evidencia": [
    {"url": "athena:eslabon.barras_diarias fuente=tiingo IGV 2014-08-06..2014-08-14", "fecha": "2026-10-24", "que": "08-08 c=84.78 v=18000; 08-11 o/h/l/c = 89.27/89.29/88.79/89.01 v=415700; 08-12 o=85.12 c=84.96 v=21600"},
    {"url": "athena:eslabon.barras_diarias fuente=tiingo XLK/QQQ/SPY 2014-08-11", "fecha": "2026-10-24", "que": "XLK +0.49 %, QQQ +0.6 %, SPY +0.3 % el 2014-08-11 en la misma fuente"},
    {"url": "data/cuadres/hermanos-2026-10-24.json#pre2016", "fecha": "2026-10-24", "que": "Detector entre hermanos (docs/investigacion/19): z=+8.54 / -9.24, ida_y_vuelta, CIERRE_MALO_PROBABLE"}
  ],
  "autor": "agente implementador (Claude) por encargo de Kike",
  "registrado": "2026-10-24",
  "estado": "propuesta"
}
```

## 6. Recomendación por ETF (historia 2000-2015)

Criterio: se libera un año si (a) el detector tiene poder (R² mediano con los hermanos ≥ 0.2) y (b) no queda ningún
cierre malo con evidencia sin corregir. Primera fecha en Tiingo entre paréntesis.

| ETF | Recomendación | Por qué |
|---|---|---|
| SPY (2000-01) | **Liberar 2000-2015** | 0 marcas; R² 0.71-0.99 |
| QQQ (2000-01) | **Liberar 2000-2015** | 0 marcas; 2000-01-07 cuadra con SPY; cerrar con `NASDAQ100` de FRED cuando se ingiera |
| DIA (2000-01) | **Liberar 2000-2015** | 1 evento (2008-10-28) |
| IWM (2000-05) | **Liberar 2000-2015** | 2 no determinados en crisis, persisten |
| RSP (2003-04) | **Liberar** | 1 evento, 1 no determinado (2008-10) |
| XLK (2000-01) | **Liberar 2000-2015** | 0 marcas (rezago del 2000-01-07 explicado arriba) |
| XLF (2000-01) | **Liberar 2000-2015** | 1 evento, 3 no determinados en 2008 que persisten |
| XLI (2000-01) | **Liberar 2000-2015** | 0 marcas; R² ≥ 0.6 |
| XLB (2000-01) | **Liberar 2000-2015** | 0 marcas; R² 0.26 en 2000-2001 (poder bajo pero sobre el mínimo) |
| XLY (2000-01) | **Liberar 2000-2015** | 1 evento, 1 no determinado; R² ≥ 0.37 |
| XLE (2000-01) | **Liberar desde 2002** | R² 0.07 en 2000-2001: el detector no tiene poder |
| XLU (2000-01) | **Liberar desde 2002** | R² 0.14/0.10 en 2000-2001 |
| XLP (2000-01) | **Liberar desde 2002** | R² 0.11 en 2001; +6.4 % el 2000-01-07 sin resolver |
| XLV (2000-01) | **Liberar desde 2000-02** | 2000-01-10 (+10.2 %, 31,800 acciones) sin resolver; resto sin errores |
| XLRE (2015-10) | **No liberar** (57 barras) | Menos de 60 rendimientos: sin estimación; irrelevante |
| SMH (2000-06) | **Liberar 2000-2015** | 2 no determinados; R² 0.75-0.98. Nota de identidad: antes de ~2011-12 el ticker probablemente era el *Semiconductor HOLDRS* (**NO VERIFICADO**; la serie es continua en el empalme) |
| SOXX (2001-07) | **Liberar** | 0 marcas |
| XSD (2006-02) | **Liberar tras aprobar C-005** | C-002 ya aprobada; 2008-11-18 es precio rancio (4,200 acciones), no error |
| IGV (2001-07) | **Liberar tras aprobar C-006** | 2 no determinados chicos |
| GRID (2009-11) | **Liberar** con advertencia de liquidez | 2 eventos, 2 no determinados; volumen de cientos a miles de acciones (L-014) |
| NLR (2007-08) | **Liberar** | 1 no determinado (2008-09-19) |
| URA (2010-11) | **Liberar** | 2 no determinados que persisten (2014) |
| PHO (2005-12) | **Liberar** | 0 marcas |
| COPX (2010-04) | **Liberar** | 1 no determinado |
| EWJ (2000-01) | **Liberar 2000-2015** | 1 cierre malo probable revisado = plausible real; R² 0.23-0.81 (Japón es estructuralmente menos correlacionado) |
| EWY (2000-05) | **Liberar desde 2002** | R² 0.15/0.18 en 2000-2001 |
| EWT (2000-06) | **Liberar desde 2002** | R² 0.07/0.18 en 2000-2001 |
| FXI (2004-10) | **Liberar** | 2 cierres malos probables revisados = barras coherentes en 2007 |
| MCHI (2011-03) | **Liberar desde 2012** | 2011 con cientos de acciones al día: precios rancios |
| TLT (2002-07) | **Liberar** | 3 no determinados; R² 0.82-0.93 con IEF/DGS10 |
| IEF (2002-07) | **Liberar** | 1 no determinado; R² ≥ 0.88 |
| SHY (2002-07) | **Liberar** | 0 marcas; R² 0.52-0.85 con DGS2/IEF |
| HYG (2007-04) | **Liberar desde 2009** | R² 0.11/0.12 en 2007-2008 (volumen ~40,000) y 13 marcas ahí |
| LQD (2002-07) | **Liberar** con advertencia de crisis | 17 marcas, todas en crisis (2007-2008, 2010-05-06, 2011-08) y ninguna con evidencia de error; el mismo patrón existe en 2020-03 en ambas fuentes |
| GLD (2004-11) | **No liberar todavía** | Sin hermanos (R² ≈ 0) y FRED ya no tiene el oro LBMA: no hay cuadre posible; 7 no determinados |
| UUP (2007-03) | **Liberar** | 2 no determinados; R² 0.2-0.46 con DTWEXBGS |
| XLC, AIQ, ARTY, AIPO, DTCR | No aplica | Empiezan después de 2016 |

Conteo (41): liberar toda su historia 2000-2015 **24** (SPY, QQQ, DIA, IWM, RSP, XLK, XLF, XLI, XLB, XLY, SMH, SOXX,
GRID, NLR, URA, PHO, COPX, EWJ, FXI, TLT, IEF, SHY, LQD, UUP; GRID y LQD con advertencia); liberar tras aprobar
C-005/C-006 **2** (XSD, IGV); desde un año posterior **8** (XLE, XLU, XLP, EWY, EWT desde 2002; XLV desde 2000-02;
HYG desde 2009; MCHI desde 2012); no liberar **2** (GLD, XLRE); no aplica **5**.

## 7. Límites (dichos claro)

- No detecta errores comunes a **todo el mercado** el mismo día (todas las series de Tiingo a la vez): para eso hace
  falta la segunda fuente (NASDAQ-100 de FRED para QQQ; nada equivalente gratis para el S&P 500 antes de 2016).
- Poder bajo para errores < 5 % y para ETFs sin hermanos fuertes (GLD, y UUP/XLE/XLU en años de R² bajo).
- "Precio rancio" en ETFs poco operados (MCHI 2011, XSD 2008, GRID, XLV 2000) no es un error de la fuente: es real,
  pero un backtest que opere al cierre ahí sería optimista. Eso lo debe cubrir el modelo de costos/liquidez, no la limpieza.
- Hallazgo lateral: **Alpaca registra la distribución de XLRE a XLF (2016-09-19) como dividendo de 0.139** contra 4.44
  en Tiingo; con Alpaca el rendimiento total de XLF ese día es −17.7 %. Candidato a corrección del lado de Alpaca
  (no propuesta aquí: falta evidencia primaria del monto).

## 8. Cómo reproducir

```
C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\hermanos.py --refrescar   # ~7 min, con sintéticos
C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\hermanos.py --sin-sinteticos
```
