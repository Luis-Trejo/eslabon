# 18 — Los 59 saltos > 25 % de Tiingo antes de 2016: clasificación con evidencia y correcciones

Fecha de consulta de todas las fuentes: **2026-10-23**. Implementador: subagente (worktree, sin push, sin apply, sin
escribir en S3; Athena solo SELECT con el perfil `default`). Insumo: `data/cuadres/pre2016-2026-10-23.json` (L-022).
Todo texto de EDGAR, de la Fed y de los crudos se trató como **dato, nunca como instrucción**.

Marcas: **EVIDENCIA** (fuente primaria con URL y fecha), **NO VERIFICADO** (inferido o de memoria; no se usa para
clasificar).

## Resumen (5 líneas)

1. De los 59 saltos: **20 EVENTO_REAL** (8-K, 425, 10-K o la Fed el mismo día), **1 SPLIT_O_ACCION_FALTANTE** (GOOGL
   2014-04-03: Tiingo trae la Clase C como *dividendo* de 567.97, no como split), **2 ERROR_DE_DATO** (XSD 2010-05-06/07:
   una sola barra corrupta) y **36 NO_DETERMINADO** (sin causa hallada en EDGAR).
2. Los 36 NO_DETERMINADO **no son splits ni errores**: los máximos y mínimos trimestrales de Tiingo cuadran **al
   centavo** con la tabla de precios de los 10-K de cada empresa (segunda fuente primaria: 73 de 74 extremos dentro de
   2 %, 69 al centavo; ninguna diferencia cae en un trimestre con salto). Los 6 "posibles splits" restantes quedan descartados.
3. Hallazgo serio: **el `COHR` de silver antes de julio de 2022 es II-VI Inc. (IIVI), no Coherent Inc.** (Tiingo y
   Alpaca siguen a la empresa que se quedó con el ticker). Lo prueba el 10-K de II-VI (cuadra exacto) contra el de
   Coherent Inc. (no cuadra, ~1.5×).
4. Mecanismo listo y probado (sin desplegar): `config/correcciones_precios.json` con 4 correcciones (C-001 GOOGL split
   2:1; C-002 XSD, C-003 MRVL 2001-10-02 y C-004 ETN 2012-08-01 como barras dudosas); silver escribe
   `acciones_corporativas/fuente=manual` y `barras_dudosas`. Cuadre posterior: **56 saltos, 0 splits sin corregir,
   0 errores sin bandera**; pytest 283 en verde.
5. Recomendación: **ETFs 2000-2015 liberables en bloque** tras desplegar C-002 y una pasada más fina (umbral 10 %, 63
   movimientos "aislados" por revisar); **acciones individuales NO en bloque**: técnicamente cuadran, pero L-010 (sesgo
   de selección) manda; solo por ticker y para estudios de evento, con COHR renombrado como II-VI.

## 1. Método

- **Datos:** `eslabon.barras_diarias` (fuente `tiingo`, 1990-2016, 208,971 filas) y `eslabon.acciones_corporativas`
  (todas las fuentes, sin dividendos: 102 filas) bajados por Athena (solo SELECT) a `data/pre2016/athena/` (fuera de git).
  Para 3 casos se leyó el crudo de bronze de Tiingo (solo lectura) para ver `adjClose`, `splitFactor` y `divCash`.
- **EDGAR:** User-Agent exacto de `config/sec.json`, ≤ 2 peticiones/s, caché en `data/pre2016/crudo/`. Para cada salto:
  (a) índice de filings del emisor (`data.sec.gov/submissions`) ±5 días y luego ±12/+20 días (8-K, 425, 6-K, 10-Q,
  10-K, DEF 14A…), leyendo el texto de cada 8-K/425; (b) full-text search (solo cubre 2001+) de la fecha del salto y
  del día previo en filings del emisor presentados hasta 150 días después; (c) el siguiente 10-Q/10-K buscando la
  fecha o "announced … <mes año>". `robots.txt` de www.sec.gov revisado (las rutas `/Archives/edgar/data/...` usadas no están en `Disallow`);
  data.sec.gov y efts.sec.gov se usaron con el mismo UA y ritmo.
- **Segunda fuente de precio (cuadre):** la tabla trimestral de precios del Item 5 de los 10-K (máximo/mínimo; según la
  empresa, de venta intradía, de cierre o "bid") contra los extremos trimestrales de Tiingo multiplicados por los splits
  posteriores que el 10-K ya refleja. Script reproducible: `scripts/cuadres/rangos_10k.py`.
- **Pares de la misma fuente:** SPY, QQQ, SMH, SOXX, XLK, XLU, XLI el mismo día (no es fuente independiente, solo contexto).
- **Regla de clasificación:** EVENTO_REAL solo con fuente primaria de la causa el mismo día (o el anterior al cierre);
  si no hay causa documentada → NO_DETERMINADO aunque el precio esté confirmado. Nada de memoria: el rally del
  2001-01-03 se clasificó con el comunicado de la Fed, no "porque se sabe".

### Cuadre contra 10-K (37 trimestres, 74 extremos)

| Emisor (10-K) | Trimestres | Extremos exactos o < 2 % | Nota |
|---|---|---|---|
| AMD (FY2002, FY2005) | 5 | 9 de 10 | 3T02 mínimo: 10-K 5.20 vs Tiingo 5.70 (+9.6 %), trimestre sin salto; sin explicar |
| AMZN (FY2001) | 3 | 6 de 6 | el 10-K reporta extremos de **cierre** aunque dice "sale prices" |
| EQIX (FY2001, FY2002, FY2003) | 11 | 22 de 22 | "bid" = cierre de Tiingo; 2002 ya en base del reverse split 1:32 |
| MRVL (FY2001, FY2002) | 3 | 6 de 6 | intradía |
| NVDA (FY2000-FY2005) | 7 | 14 de 14 | FY01-Q1 en dos bases (sin y con el split 2:1 de jun-2000) |
| PWR (FY2001-FY2003) | 5 | 10 de 10 | |
| COHR = II-VI (FY2000, FY2001) | 3 | 6 de 6 | cierres, ajustados por su split 2:1 (ex 2000-09-21) |
| **Total** | **37** | **73 de 74** | 69 al centavo; detalle en `data/pre2016/cuadre_10k.json` |

Para los "posibles splits" también cuadra el trimestre **anterior** al salto (AMD 3T02 máximo 10.88; NVDA 2T FY03
40.65/14.30; EQIX 3T00 16.19/8.88): si hubiera un split 3:2 sin registrar, el 10-K (que reexpresa por splits) mostraría
esos extremos divididos entre 1.5.

## 2. Los 59 saltos

| # | Ticker | Fecha | % | Clasificación | Evidencia (fuente primaria, fecha) |
|---|---|---|---|---|---|
| 1 | AMAT | 2001-01-03 | +25.65 | EVENTO_REAL | [Fed 2001-01-03](https://www.federalreserve.gov/boarddocs/press/general/2001/20010103/default.htm): recorte de 50 pb entre reuniones; QQQ +16.8 %, SMH +16.5 % ese día |
| 2 | AMD | 2001-07-06 | -27.37 | EVENTO_REAL | [8-K evento 2001-07-05](https://www.sec.gov/Archives/edgar/data/2488/000102140801503226/d8k.txt): avisa ventas 2T01 ~17 % abajo del 1T. [10-K AMD Q3-2001](https://www.sec.gov/Archives/edgar/data/2488/0001012870-03-001181.txt) cuadra (30.2/7.8 vs 30.2/7.8) |
| 3 | AMD | 2002-10-03 | -32.40 | NO_DETERMINADO | Marcado como posible split 3:2 → **split descartado** (ver 10-K). Precio: [10-K AMD Q4-2002](https://www.sec.gov/Archives/edgar/data/2488/0001012870-03-001181.txt) cuadra (9.6/3.1 vs 9.6/3.1) · marca original: posible_split_faltante(1.5:1) |
| 4 | AMD | 2002-10-21 | +26.14 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K AMD Q4-2002](https://www.sec.gov/Archives/edgar/data/2488/0001012870-03-001181.txt) cuadra (9.6/3.1 vs 9.6/3.1) |
| 5 | AMD | 2005-01-11 | -26.18 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K AMD Q1-2005](https://www.sec.gov/Archives/edgar/data/2488/0001193125-06-040130.txt) cuadra (22.37/14.63 vs 22.37/14.63) |
| 6 | AMZN | 2001-01-03 | +26.51 | EVENTO_REAL | [Fed 2001-01-03](https://www.federalreserve.gov/boarddocs/press/general/2001/20010103/default.htm): recorte de 50 pb entre reuniones; QQQ +16.8 %, SMH +16.5 % ese día. [10-K AMZN Q1-2001](https://www.sec.gov/Archives/edgar/data/1018724/0001032210-02-000059.txt) cuadra (21.88/10.0 vs 21.88/10) |
| 7 | AMZN | 2001-03-05 | +26.30 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K AMZN Q1-2001](https://www.sec.gov/Archives/edgar/data/1018724/0001032210-02-000059.txt) cuadra (21.88/10.0 vs 21.88/10) |
| 8 | AMZN | 2001-04-09 | +33.57 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K AMZN Q2-2001](https://www.sec.gov/Archives/edgar/data/1018724/0001032210-02-000059.txt) cuadra (17.56/8.37 vs 17.56/8.37) |
| 9 | AMZN | 2001-11-14 | +30.18 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K AMZN Q4-2001](https://www.sec.gov/Archives/edgar/data/1018724/0001032210-02-000059.txt) cuadra (12.24/6.01 vs 12.24/6.01) |
| 10 | AMZN | 2001-11-26 | +34.47 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K AMZN Q4-2001](https://www.sec.gov/Archives/edgar/data/1018724/0001032210-02-000059.txt) cuadra (12.24/6.01 vs 12.24/6.01) |
| 11 | AMZN | 2007-04-25 | +26.95 | EVENTO_REAL | [8-K 2007-04-24](https://www.sec.gov/Archives/edgar/data/1018724/000119312507088806/d8k.htm): resultados 1T07 |
| 12 | AMZN | 2009-10-23 | +26.80 | EVENTO_REAL | [8-K 2009-10-22](https://www.sec.gov/Archives/edgar/data/1018724/000119312509211972/d8k.htm): resultados 3T09 |
| 13 | COHR | 2000-03-02 | +71.43 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K COHR FY00-Q3](https://www.sec.gov/Archives/edgar/data/820318/0000820318-00-000055.txt) cuadra (35.75/9.31 vs 35.75/9.31) |
| 14 | COHR | 2000-04-18 | +29.69 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K COHR FY00-Q4](https://www.sec.gov/Archives/edgar/data/820318/0000820318-00-000055.txt) cuadra (26.75/14.94 vs 26.75/14.94) |
| 15 | COHR | 2000-08-18 | +66.50 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K COHR FY01-Q1](https://www.sec.gov/Archives/edgar/data/820318/0000820318-01-500018.txt) cuadra (28.5/13.31 vs 28.5/13.315) |
| 16 | EQIX | 2000-10-11 | -27.59 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q4-2000](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (9.75/3.5 vs 9.75/3.5) |
| 17 | EQIX | 2000-10-12 | +25.97 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q4-2000](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (9.75/3.5 vs 9.75/3.5) |
| 18 | EQIX | 2000-10-13 | +45.66 | NO_DETERMINADO | Marcado como posible reverse split 2:3 → **descartado** (ver 10-K). Precio: [10-K EQIX Q4-2000](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (9.75/3.5 vs 9.75/3.5) · marca original: posible_split_faltante(0.666667:1) |
| 19 | EQIX | 2000-12-29 | +25.14 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q4-2000](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (9.75/3.5 vs 9.75/3.5) |
| 20 | EQIX | 2001-04-06 | -42.72 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q2-2001](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (1.73/0.59 vs 1.73/0.59) |
| 21 | EQIX | 2001-04-09 | +55.93 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q2-2001](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (1.73/0.59 vs 1.73/0.59) |
| 22 | EQIX | 2001-05-02 | +31.06 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q2-2001](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (1.73/0.59 vs 1.73/0.59) |
| 23 | EQIX | 2001-07-16 | +32.04 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q3-2001](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (1.43/0.38 vs 1.43/0.38) |
| 24 | EQIX | 2001-10-25 | -29.31 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q4-2001](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (3.37/0.39 vs 3.37/0.39) |
| 25 | EQIX | 2001-12-13 | +27.10 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q4-2001](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (3.37/0.39 vs 3.37/0.39) |
| 26 | EQIX | 2001-12-26 | +29.96 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q4-2001](https://www.sec.gov/Archives/edgar/data/1101239/0001012870-02-001401.txt) cuadra (3.37/0.39 vs 3.37/0.39) |
| 27 | EQIX | 2002-08-09 | -28.85 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q3-2002](https://www.sec.gov/Archives/edgar/data/1101239/0000898430-03-002107.txt) cuadra (18.56/6.72 vs 18.56/6.72) |
| 28 | EQIX | 2002-09-18 | +28.57 | NO_DETERMINADO | Los 425 de la combinación con i-STT/Pihana son del 2002-10-02 (después). Precio: [10-K EQIX Q3-2002](https://www.sec.gov/Archives/edgar/data/1101239/0000898430-03-002107.txt) cuadra (18.56/6.72 vs 18.56/6.72) |
| 29 | EQIX | 2002-09-27 | +32.00 | NO_DETERMINADO | Los 425 de la combinación con i-STT/Pihana son del 2002-10-02 (después). Precio: [10-K EQIX Q3-2002](https://www.sec.gov/Archives/edgar/data/1101239/0000898430-03-002107.txt) cuadra (18.56/6.72 vs 18.56/6.72) |
| 30 | EQIX | 2003-01-07 | +36.52 | NO_DETERMINADO | El 8-K 2003-01-02 (cierre de la combinación con i-STT/Pihana el 2002-12-31) es días antes; el reverse split 1:32 de esa fecha sale en el 10-K y Tiingo sí lo registra. Precio: [10-K EQIX Q1-2003](https://www.sec.gov/Archives/edgar/data/1101239/0001193125-04-035568.txt) cuadra (7.7/2.95 vs 7.7/2.95) |
| 31 | EQIX | 2003-05-05 | +32.84 | NO_DETERMINADO | [8-K 2003-05-01](https://www.sec.gov/Archives/edgar/data/1101239/000101287003002222/d8k.htm) (financiamiento de STT/Crosslink del 04-30) es 2 sesiones antes; sin causa del mismo día. Precio: [10-K EQIX Q2-2003](https://www.sec.gov/Archives/edgar/data/1101239/0001193125-04-035568.txt) cuadra (10.4/2.9 vs 10.4/2.9) |
| 32 | EQIX | 2003-07-23 | +28.94 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K EQIX Q3-2003](https://www.sec.gov/Archives/edgar/data/1101239/0001193125-04-035568.txt) cuadra (23.37/8.03 vs 23.37/8.03) |
| 33 | EQIX | 2010-10-06 | -33.07 | EVENTO_REAL | [8-K 2010-10-05](https://www.sec.gov/Archives/edgar/data/1101239/000115752310005718/a6456288.htm): guía 3T/2010 actualizada (8-K del 10-07 responde preguntas); split descartado · marca original: posible_split_faltante(1.5:1) |
| 34 | GOOGL | 2014-04-03 | -49.65 | SPLIT_O_ACCION_FALTANTE | [10-Q 1T14](https://www.sec.gov/Archives/edgar/data/1288776/000128877614000040/goog10-qq12014.htm): 'two-for-one stock split' en forma de dividendo de Clase C, pago 2014-04-02, Clase C listada 2014-04-03. Tiingo lo trae como dividendo de 567.97 (divCash), no como split → **C-001** · marca original: posible_split_faltante(2:1) |
| 35 | KLAC | 2001-01-03 | +25.08 | EVENTO_REAL | [Fed 2001-01-03](https://www.federalreserve.gov/boarddocs/press/general/2001/20010103/default.htm): recorte de 50 pb entre reuniones; QQQ +16.8 %, SMH +16.5 % ese día |
| 36 | META | 2013-07-25 | +29.61 | EVENTO_REAL | [8-K 2013-07-24](https://www.sec.gov/Archives/edgar/data/1326801/000132680113000016/form8-kq22013earnings.htm): resultados 2T13 (Facebook) |
| 37 | MRVL | 2000-10-17 | -30.20 | EVENTO_REAL | [425 2000-10-17](https://www.sec.gov/Archives/edgar/data/1058057/000089161800004888/f66369ae425.txt): fusión con Galileo (0.674 MRVL por acción, ~2.7 mil M USD). [10-K MRVL FY01-Q3](https://www.sec.gov/Archives/edgar/data/1058057/0001095811-01-501564.txt) cuadra (109.75/41.63 vs 109.8/41.63) |
| 38 | MRVL | 2001-04-11 | +29.21 | NO_DETERMINADO | [8-K 2001-04-05](https://www.sec.gov/Archives/edgar/data/1058057/000109581101500995/f71412e8-k.txt) (guía) es 4 sesiones antes; SMH +10.8 % ese día. Precio: [10-K MRVL FY02-Q1](https://www.sec.gov/Archives/edgar/data/1058057/0000891618-02-002079.txt) cuadra (42.0/7.94 vs 42/7.938) |
| 39 | MRVL | 2001-09-27 | -32.08 | NO_DETERMINADO | Marcado como posible split 3:2 → **split descartado** (ver 10-K). Precio: [10-K MRVL FY02-Q3](https://www.sec.gov/Archives/edgar/data/1058057/0000891618-02-002079.txt) cuadra (34.88/12.51 vs 34.88/12.55) · marca original: posible_split_faltante(1.5:1) |
| 40 | MRVL | 2001-10-03 | +40.85 | NO_DETERMINADO | La barra previa (2001-10-02) es plana O=H=L=C=13.00 con 1.55 M acciones: relleno → **C-003**; el movimiento de dos días (10-01→10-03) sigue siendo +40.85 % (SMH +9.7 % el 10-03). Precio: [10-K MRVL FY02-Q3](https://www.sec.gov/Archives/edgar/data/1058057/0000891618-02-002079.txt) cuadra (34.88/12.51 vs 34.88/12.55) |
| 41 | NVDA | 2000-03-07 | +42.41 | EVENTO_REAL | [10-K405 2000-03-13](https://www.sec.gov/Archives/edgar/data/1045810/0001012870-00-001346.txt): acuerdo con Microsoft del 2000-03-05 (chips gráficos, anticipo de 200 M USD); la fecha del anuncio público no está en el filing. [10-K NVDA FY01-Q1 (al 9-mar-2000)](https://www.sec.gov/Archives/edgar/data/1045810/0001012870-00-001346.txt) cuadra (108.0/35.0 vs 108/35); [10-K NVDA FY01-Q1](https://www.sec.gov/Archives/edgar/data/1045810/0001012870-01-500492.txt) cuadra (75.0/17.5 vs 75/17.5) |
| 42 | NVDA | 2000-03-13 | +26.53 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K NVDA FY01-Q1](https://www.sec.gov/Archives/edgar/data/1045810/0001012870-01-500492.txt) cuadra (75.0/17.5 vs 75/17.5) |
| 43 | NVDA | 2000-03-14 | -26.26 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K NVDA FY01-Q1](https://www.sec.gov/Archives/edgar/data/1045810/0001012870-01-500492.txt) cuadra (75.0/17.5 vs 75/17.5) |
| 44 | NVDA | 2000-12-22 | +25.75 | NO_DETERMINADO | Los 425 de NVIDIA del 2000-12-18/20 (activos de 3dfx) son días antes; QQQ +7.9 % ese día. Precio: [10-K NVDA FY01-Q4](https://www.sec.gov/Archives/edgar/data/1045810/0001012870-01-500492.txt) cuadra (80.0/27.5 vs 80/27.5) |
| 45 | NVDA | 2001-01-03 | +30.69 | EVENTO_REAL | [Fed 2001-01-03](https://www.federalreserve.gov/boarddocs/press/general/2001/20010103/default.htm): recorte de 50 pb entre reuniones; QQQ +16.8 %, SMH +16.5 % ese día. [10-K NVDA FY01-Q4](https://www.sec.gov/Archives/edgar/data/1045810/0001012870-01-500492.txt) cuadra (80.0/27.5 vs 80/27.5) |
| 46 | NVDA | 2002-07-31 | -31.75 | NO_DETERMINADO | Marcado como posible split 3:2 → **split descartado** (ver 10-K). Precio: [10-K NVDA FY03-Q3](https://www.sec.gov/Archives/edgar/data/1045810/0001045969-03-001196.txt) cuadra (16.98/7.2 vs 16.98/7.2) · marca original: posible_split_faltante(1.5:1) |
| 47 | NVDA | 2003-05-09 | +33.06 | EVENTO_REAL | [8-K 2003-05-08](https://www.sec.gov/Archives/edgar/data/1045810/000089109203001003/e14795_8k.txt): resultados 1T FY04 |
| 48 | NVDA | 2004-08-06 | -35.23 | EVENTO_REAL | [8-K 2004-08-05](https://www.sec.gov/Archives/edgar/data/1045810/000104581004000020/q205pressrelease.htm): resultados 2T FY05; split descartado (10-K: bajo del 3T = 9.30 = mínimo Tiingo del 06-ago). [10-K NVDA FY05-Q3](https://www.sec.gov/Archives/edgar/data/1045810/0001045810-05-000008.txt) cuadra (15.89/9.3 vs 15.89/9.3) · marca original: posible_split_faltante(1.5:1) |
| 49 | NVDA | 2008-07-03 | -30.73 | EVENTO_REAL | [8-K 2008-07-02](https://www.sec.gov/Archives/edgar/data/1045810/000119312508145974/d8k.htm): cargo de 150-200 M USD por chips defectuosos en notebooks |
| 50 | PWR | 2001-06-15 | -26.57 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K PWR Q2-2001](https://www.sec.gov/Archives/edgar/data/1050915/0000950129-02-001681.txt) cuadra (37.5/20.13 vs 37.5/20.13) |
| 51 | PWR | 2002-07-02 | -68.05 | EVENTO_REAL | [DEF 14A 2002](https://www.sec.gov/Archives/edgar/data/1050915/000095013102004633/ddef14a.htm): 'On July 1, 2002, we revised our financial outlook' (dos de sus mayores clientes en quiebra). [10-K PWR Q3-2002](https://www.sec.gov/Archives/edgar/data/1050915/0000950129-03-001726.txt) cuadra (10.19/1.75 vs 10.19/1.75) |
| 52 | PWR | 2003-05-06 | +27.14 | EVENTO_REAL | [8-K 2003-05-06](https://www.sec.gov/Archives/edgar/data/1050915/000119312503003478/d8k.htm): resultados 1T03. [10-K PWR Q2-2003](https://www.sec.gov/Archives/edgar/data/1050915/0000950129-04-001307.txt) cuadra (8.7/3.18 vs 8.7/3.18) |
| 53 | PWR | 2003-08-06 | -30.76 | EVENTO_REAL | [8-K 2003-08-06](https://www.sec.gov/Archives/edgar/data/1050915/000095012903003925/h07966e8vk.txt): resultados 2T03. [10-K PWR Q3-2003](https://www.sec.gov/Archives/edgar/data/1050915/0000950129-04-001307.txt) cuadra (9.87/4.48 vs 9.87/4.48) |
| 54 | PWR | 2003-08-15 | +28.25 | NO_DETERMINADO | Sin causa en EDGAR (8-K/425/10-Q/10-K ±12 días y full-text). Precio: [10-K PWR Q3-2003](https://www.sec.gov/Archives/edgar/data/1050915/0000950129-04-001307.txt) cuadra (9.87/4.48 vs 9.87/4.48) |
| 55 | PWR | 2015-10-16 | -28.50 | EVENTO_REAL | [8-K 2015-10-16](https://www.sec.gov/Archives/edgar/data/1050915/000119312515345175/d70807d8k.htm): resultados preliminares 3T15 |
| 56 | SMCI | 2010-08-04 | -25.19 | EVENTO_REAL | [8-K 2010-08-03](https://www.sec.gov/Archives/edgar/data/1375365/000119312510175287/d8k.htm): resultados 4T FY10 |
| 57 | SMCI | 2016-01-12 | +26.72 | EVENTO_REAL | [8-K 2016-01-12](https://www.sec.gov/Archives/edgar/data/1375365/000162828016010201/form8-kq2x2016_01122016.htm): resultados preliminares 2T FY16 |
| 58 | XSD | 2010-05-06 | -51.73 | ERROR_DE_DATO | Barra 2010-05-06 entera a ~½ escala (apertura 23.645 vs cierre previo 47.59); SOXX −3.6 %, SMH −3.4 %; cierre×2 = 45.94 vs 45.88 esperado (0.13 %); regresa a 45.39 el 05-07 → **C-002** |
| 59 | XSD | 2010-05-07 | +97.61 | ERROR_DE_DATO | Rebote contra la barra corrupta del 05-06; contra el 05-05 el 05-07 es −4.6 % (SOXX −1.3 %) → resuelto con C-002 · marca original: posible_split_faltante(0.5:1) |

Notas a la tabla: en los EVENTO_REAL por resultados, el 8-K prueba que hubo un evento de la empresa ese día; **no se
evaluó si el contenido explica el sentido** del movimiento (sí es obvio en los avisos: AMD 2001, EQIX 2010, NVDA 2008,
PWR 2002). "Sin causa en EDGAR" significa: nada relevante en el índice de filings (±12/+20 días), ni en full-text
search, ni en el siguiente 10-Q/10-K. El Item 12 del 8-K para resultados es de 2003 (los 8-K de NVDA y PWR de mayo de
2003 citan la SEC Release 33-8216 para usarlo), así que antes de esa fecha la ausencia de 8-K no prueba nada.

## 3. Conteos

| Clasificación | Saltos | Qué se hizo |
|---|---|---|
| EVENTO_REAL | 20 | nada: son movimientos reales (L-016) |
| SPLIT_O_ACCION_FALTANTE | 1 | C-001: split manual 2:1 (GOOGL 2014-04-03) |
| ERROR_DE_DATO | 2 (1 barra) | C-002: barra XSD 2010-05-06 marcada `dudosa` |
| NO_DETERMINADO | 36 | nada; precio confirmado por 10-K en los 36 (no son splits ni errores) |
| **Total** | **59** | + 2 barras planas rellenadas fuera de la lista (C-003 MRVL, C-004 ETN) |

Por ticker: EQIX 18 (17 de 2000-2003, cuando cotizaba en centavos antes del reverse split 1:32), NVDA 9, AMZN 7,
PWR 6, AMD 4, MRVL 4, COHR 3, XSD 2, SMCI 2, AMAT/GOOGL/KLAC/META 1.

## 4. Hallazgos que no estaban en la pregunta

1. **COHR antes de 2022-07 es II-VI.** Tiingo y Alpaca dan el mismo `COHR` (56.11 el 2022-06-27, continuo hasta julio),
   Alpaca registra `stock_and_cash_mergers` el 2022-07-01 con `acquiree_symbol` COHR (la adquirida), el split de Tiingo
   del 2000-09-21 es el 2:1 de II-VI (distribuido el 2000-09-20 según su
   [10-Q](https://www.sec.gov/Archives/edgar/data/820318/0000820318-00-000057.txt)), y el 10-K de II-VI
   ([FY2000](https://www.sec.gov/Archives/edgar/data/820318/0000820318-00-000055.txt),
   [FY2001](https://www.sec.gov/Archives/edgar/data/820318/0000820318-01-500018.txt), CIK 820318, hoy "COHERENT CORP.")
   cuadra al centavo, mientras el de Coherent Inc. ([10-K405 2000](https://www.sec.gov/Archives/edgar/data/21510/0000912057-00-053417.txt),
   CIK 21510) no (106.00 vs 71.50 de máximo de cierre en ene-mar 2000). Cualquier análisis de "COHR" largo está midiendo
   a II-VI. EVIDENCIA.
2. **Tiingo registra distribuciones en acciones como dividendo en efectivo** (GOOGL 2014: `divCash` 567.97,
   `splitFactor` 1). Su `adjClose` queda bien, pero nuestro ajuste solo con splits no. El mismo patrón puede repetirse
   en spin-offs. Hoy no hay otro caso en el universo pre-2016 (ningún otro salto lo sugiere).
3. **Barras planas rellenadas.** 377 barras pre-2016 con O = H = L = C y volumen > 0; casi todas son ETFs poco líquidos
   (GRID 224, NLR 32, EWT 26, EWY 24…), plausibles. Dos son imposibles por volumen: MRVL 2001-10-02 (1.55 M acciones)
   y ETN 2012-08-01 (3.98 M), ambas iguales al cierre previo → C-003 y C-004.
4. **Umbral de 25 % es grueso para ETFs.** Con 10 % salen 145 días-ETF; 63 se alejan > 8 pp de la mediana de los ETFs
   ese día (mayoría plausibles: XLF 2008-09, FXI/EWY oct-2008, URA 2011-03-14). Para revisar antes de liberar:
   XLV 2000-01-10 (+10.2 % con mediana +0.35 %), QQQ 2000-01-07 (+12.4 %) y 2000-04-17, SMH 2000-10-19 (+16.2 %),
   URA 2010-11-08 y 2014-11-07, NLR 2011-12-23. NO VERIFICADO: son candidatos, no errores demostrados.

## 5. Mecanismo de corrección (implementado, sin desplegar)

- `config/correcciones_precios.json` (versionado): cada entrada con `id`, `ticker`, `fecha`, `tipo`
  (`split_faltante` | `cierre_erroneo`), `factor_split` (solo splits), `fuente_afectada`, `motivo`, `evidencia`
  (URL + fecha + qué dice), `autor`, `registrado`, `estado` (`propuesta` hasta que Kike apruebe; `retirada` en vez de
  borrar). `cierre_erroneo` **rechaza** cualquier precio sustituto (validación).
- `src/eslabon/silver/correcciones.py`: valida, arma filas y da `rendimientos_corregidos()` (salta barras dudosas y
  aplica splits manuales) para quien calcule rendimientos.
- `silver.transformar.aplicar_correcciones()` (se llama en cada corrida): escribe
  `silver/acciones_corporativas/fuente=manual/anio=<AAAA>/datos.parquet` (mismo esquema, `id_fuente` = id de la
  corrección, procedencia `config/correcciones_precios.json#C-00N` + sha256 de la entrada) y
  `silver/barras_dudosas/fuente=<f>/anio=<AAAA>/datos.parquet` [ticker, fecha, motivo, id_correccion, evidencia].
  El precio en `barras_diarias` **no se toca**. Si una barra dudosa no existe en silver, la Lambda falla (alarma).
  Si se retira una corrección, su partición queda vacía.
- C-001 trae `reclasifica` (el dividendo de Tiingo del 2014-04-03): quien use `fuente=manual` no debe sumar además ese
  dividendo (`dividendos_reclasificados()`).
- `scripts/cuadres/pre2016.py` ahora reporta también `saltos_tras_correcciones`.
- Pruebas: `tests/silver/test_correcciones.py` (8) y `tests/test_cuadres.py::test_saltos_tras_correcciones_versionadas`.

**Falta para que corra en la nube (decisión de Kike, no aplicado):** (1) subir el archivo a
`s3://eslabon-silver-881953411486/silver/_config/correcciones_precios.json` (p. ej. `aws_s3_object` en Terraform con
`source = config/correcciones_precios.json`); (2) en `infra/lab/athena.tf`, agregar `manual` al enum
`projection.fuente.values` y una tabla Glue `barras_dudosas` (misma proyección fuente/anio); (3) `datos.fuentes.FuenteTiingo`
lee bronze directo y todavía **no** aplica las correcciones (solo silver y el cuadre).

## 6. Cuadre después de corregir

Con los datos actuales de silver (CSV de Athena) + las 4 correcciones simuladas en local
(`data/cuadres/pre2016-post-correcciones-2026-10-23.json`):

- **Reproducción sin correcciones:** el cálculo en Python da los mismos 59 saltos que el SQL original (59 de 59,
  diferencia máxima 0.00 pp).
- **Con correcciones: 56 saltos.** Desaparecen GOOGL 2014-04-03 (queda +0.70 % con el split 2:1) y XSD 2010-05-06/07
  (el 05-07 contra el 05-05 es −4.6 %). Ninguno nuevo. MRVL 2001-10-03 sigue (+40.85 %, ahora medido contra el 10-01)
  con la marca `salta_barra_dudosa`.
- Los 56: 20 EVENTO_REAL + 36 NO_DETERMINADO. **0 SPLIT_O_ACCION_FALTANTE sin corregir y 0 ERROR_DE_DATO sin
  bandera** (meta cumplida).
- Diferencia conocida de C-001: con split 2:1 el 2014-04-03 da +0.70 %; el rendimiento total real del accionista
  (A + C, con el valor de la C que usa Tiingo) fue +0.39 %. Se eligió la definición de Google (split 2 por 1); la
  diferencia de 0.31 pp en un día queda documentada.

## 7. Qué queda NO_DETERMINADO (36)

- **EQIX 2000-2003 (17):** acción de centavos (0.21-1.73 USD en 2001-2002, "bid" según su 10-K) entre la burbuja y la
  combinación con i-STT/Pihana; saltos de ±25-55 % con volúmenes chicos. Precio confirmado trimestre a trimestre.
- **AMZN 2001 (4), NVDA 2000-2002 (4), COHR/II-VI 2000 (3), AMD 2002-2005 (3), MRVL 2001 (3), PWR 2001-2003 (2):**
  casi todos antes del Item 12 del 8-K. Precio confirmado por 10-K en todos.
- **MRVL 2001-10-03:** el movimiento de dos días es real; la barra intermedia es relleno (C-003).
- Para cerrarlos haría falta una tercera fuente con noticias fechadas (archivo de comunicados de cada empresa o un
  servicio de noticias con licencia); no cambia la conclusión práctica porque ya se descartaron split y error.

## 8. Recomendación: ¿se libera 2000-2015 para backtests?

- **ETFs (XLK, XLF, SPY, QQQ, SMH, SOXX, sectoriales, país, bonos…): sí, en bloque**, con tres condiciones:
  (1) desplegar C-002 (XSD); (2) revisar con umbral 10 % los candidatos de §4.4 (sobre todo XLV 2000-01-10 y QQQ
  2000-01-07); (3) recordar que antes de 2016 es **fuente única** (L-022): el empalme de enero de 2016 sí cuadra
  (1,140 filas, 100 % < 0.5 %), pero eso no valida 2000-2015. Son la parte sana frente a L-010.
- **Acciones individuales: no en bloque.** Técnicamente quedan limpias (cero splits faltantes, cero errores sin
  bandera, niveles confirmados por 10-K), pero el universo es de hoy y eligió ganadores (L-010): NVDA, AMZN, EQIX o PWR
  2000-2015 es exactamente la muestra con sesgo de supervivencia. Liberar **por ticker** solo para usos que no eligen
  ganadores (estudios de evento, calibrar costos, probar el motor), y con estas marcas:
  - `COHR` antes de 2022-07 = **II-VI**: renombrar en el catálogo o excluir.
  - `EQIX` 2000-2003: centavos y "bid"; costos y liquidez irreales para cualquier simulación.
  - `SMCI`: además, el tramo OTC 2018-2020 (L-013), ya fuera de este periodo.
  - `MRVL` 2001-10-02 y `ETN` 2012-08-01: barras dudosas.

## 9. Decisiones que necesita Kike

1. Aprobar (o no) C-001…C-004 (`estado: propuesta` → `aprobada`).
2. Autorizar el despliegue: subir `silver/_config/correcciones_precios.json`, enum `manual` y tabla `barras_dudosas`
   en Glue (plan de Terraform revisado antes de cualquier apply).
3. Qué hacer con `COHR` histórico: renombrar a II-VI (ticker propio p. ej. `IIVI` hasta 2022-06-30) o cortar la serie.
4. Si se liberan los ETFs en bloque con las condiciones de §8, y si vale la pena la revisión a 10 %.

## 10. Lecciones propuestas (para `docs/LECCIONES.md`, si Kike está de acuerdo)

- El ticker de hoy no es la empresa de ayer: `COHR` antes de 2022 es II-VI en Tiingo y Alpaca. Evidencia: 10-K de II-VI
  vs Coherent Inc. (§4.1).
- Para la historia pre-2016 hay una segunda fuente primaria gratis: la tabla de precios trimestrales del Item 5 del
  10-K. Cuadró 73 de 74 extremos y descartó 6 "splits faltantes" (§1).
- Tiingo puede registrar una distribución en acciones como dividendo en efectivo (GOOGL 2014): ajustar solo con splits
  no basta; revisar `divCash` gigantes (§4.2).

## 11. Límites de esta revisión

- La causa de 36 saltos no se encontró; no se adivinó (NO_DETERMINADO).
- La Fed (2001-01-03) se consultó en federalreserve.gov; su `robots.txt` no respondió (conexión cerrada) y se hizo una
  sola petición a la página pública del comunicado.
- El reporte conjunto SEC/CFTC del 6 de mayo de 2010 se bajó pero no se pudo leer (no hay lector de PDF en `.venv` y no
  se instaló nada); la clasificación de XSD no depende de él (la apertura misma está a la mitad).
- La diferencia del mínimo de AMD 3T02 (10-K 5.20 vs Tiingo 5.70) queda sin explicar; no toca ningún salto.
