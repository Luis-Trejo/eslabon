# F01: conjunto de eventos (fechas, guía, sorpresa) al 2026-10-23

> Primer entregable del pre-registro `pre-registros/F01-tsmc-sorpresa-mensual.md` (D-025), con la
> **enmienda 1** (`pre-registros/F01-enmienda-1.md`, D-026): la fuente pasa a ser **SEC EDGAR** (los 6-K que TSMC
> entrega a la SEC), porque `pr.tsmc.com` e `investor.tsmc.com` bloquearon la IP de Kike. **Aquí no hay precios ni
> rendimientos**: nadie los miró. Autor: constructor de experimentos (subagente), 2026-10-23.

## Resumen (5 líneas)

1. **129 meses (2016-01 a 2026-09): 111 eventos válidos y 18 excluidos.** Los 18 son de 2016-01 a 2017-06, cuando
   TSMC daba su guía **en NT$ y no en US$**. El pre-registro no cubre ese caso; queda como decisión de Kike.
2. Todos los meses tienen comunicado en EDGAR con **hora exacta** de recepción, y los 45 trimestres (2015Q4 a 2026Q4)
   tienen guía.
3. **Verificación de la serie: 129 de 129 meses idénticos (diferencia máxima 0.0 %)** entre nuestro Excel histórico y
   los comunicados originales. La serie del archivo propio es confiable.
4. EDGAR recibe el comunicado mensual entre las **6:00 y las 8:30 de la mañana (hora del Este)**, antes de que abra la
   bolsa de Nueva York. Por eso `t0` cae el mismo día de la recepción en 128 de 129 meses.
5. Hay que saber dos cosas: (a) el campo de hora del JSON de la SEC viene corrido y usé el encabezado oficial;
   (b) la sorpresa S cambia de nivel entre entrenamiento y validación (TSMC le gana a su guía casi siempre desde 2022).

## Qué hicimos, en simple

Por cada mes buscamos el aviso de ventas de TSMC que se entregó a la SEC (un "6-K") y anotamos **la hora exacta en
que la SEC lo recibió**. Esa hora es igual o posterior a la publicación en Taiwán, así que nunca usamos información
antes de tiempo. Con esa hora decidimos el primer día de bolsa en Nueva York en que el dato ya era público (`t0`).
Después tomamos la promesa de ventas del trimestre (la "guía") del último reporte trimestral recibido antes de ese
día. La **sorpresa S** compara lo vendido en lo que va del trimestre contra la parte proporcional de esa promesa: si
a mitad de trimestre ya vendió 5 % más que la mitad de la guía, S = +5 %.

## Números

| Concepto | Cantidad |
|---|---|
| 6-K de TSMC revisados (2015-10 a 2026-10) | 577 (133 comunicados mensuales, 60 con guía, 290 otros, 94 descartados por nombre: estados financieros, fin de mes, dividendos, consejo, asamblea) |
| Meses con comunicado y hora exacta | **129 / 129** (todos con hora de recepción EDGAR; ninguno duplicado) |
| Trimestres con guía | **45 / 45** (2015Q4 a 2017Q2 en NT$, 7 trimestres; 2017Q3 en adelante en US$, 38) |
| Eventos válidos | **111** (entrenamiento 2016-2021: 54; validación 2022-01 a 2026-09: 57) |
| Excluidos | **18**, todos por `guia_en_NTD_o_sin_tipo_de_cambio(decision_pendiente)` (2016-01 a 2017-06) |
| Peticiones a la SEC | ~430 nuevas, ≤ 2 por segundo, con el User-Agent de `config/sec.json`; 1 error 503 pasajero (reintento) |

El pre-registro esperaba ~72 eventos de entrenamiento; con la exclusión quedan **54**. Validación queda completa (57).

### Sorpresa S por año (S no es precio)

| Año | Eventos válidos | Excluidos | S mínima | S mediana | S máxima |
|---|---|---|---|---|---|
| 2016 | 0 | 12 | - | - | - |
| 2017 | 6 | 6 | -13.2 % | +0.8 % | +2.3 % |
| 2018 | 12 | 0 | -13.9 % | +0.3 % | +7.2 % |
| 2019 | 12 | 0 | -10.4 % | +1.0 % | +3.5 % |
| 2020 | 12 | 0 | -7.4 % | +0.6 % | +6.5 % |
| 2021 | 12 | 0 | -9.9 % | -2.6 % | +5.9 % |
| 2022 | 12 | 0 | -6.6 % | +1.9 % | +10.7 % |
| 2023 | 12 | 0 | -6.4 % | +3.2 % | +18.8 % |
| 2024 | 12 | 0 | +2.4 % | +4.2 % | +13.1 % |
| 2025 | 12 | 0 | -0.4 % | +5.3 % | +12.0 % |
| 2026 | 9 | 0 | -3.1 % | +1.2 % | +8.2 % |

Para estandarizar (§4) se usan **solo** los 54 eventos de entrenamiento: media de S = **-1.43 %** y desviación =
**5.23 %** (`data/f01/resumen.json`).

## Hora de publicación y `t0`

- **Fuente de la hora:** `<ACCEPTANCE-DATETIME>` del encabezado de cada filing (`.hdr.sgml`). La especificación
  oficial de la SEC lo define como "Time (EST) at which the submission was accepted by EDGAR" (PDS Dissemination
  Spec, https://www.sec.gov/files/info/edgar/pdsdissemspec072213.pdf, consultada 2026-10-23).
- **Horas observadas (ET):** 108 meses entre 6:00 y 6:59, 12 entre 7:00 y 7:59 y 9 entre 8:00 y 8:59. Es decir, TSMC
  lo entrega en cuanto EDGAR abre (6:00 ET). En Taiwán ya es la tarde o la noche del mismo día.
- **`t0` = día de recepción en 128 de 129 meses.** La excepción es 2020-03: se recibió el Viernes Santo
  (2020-04-10, NYSE cerrada), así que `t0` = lunes 2020-04-13.
- **Fecha del comunicado (Taiwán) contra fecha de recepción:** igual en 126 meses. En 3 meses la SEC lo recibió
  después:
  - 2016-01 (lunes 2016-02-15, feriado en EE. UU.): no cambia nada, porque NYSE también estaba cerrada.
  - **2017-10 y 2023-10:** TSMC publicó el viernes 10-nov en Taiwán, pero ese día era Veterans Day. EDGAR estaba
    cerrado y NYSE abierta, así que `t0` se corre al lunes y se pierde el viernes. La regla de la enmienda lo manda
    así (es conservadora); no se cambió.
- **Aviso importante sobre la hora:** el campo `acceptanceDateTime` del JSON de la SEC (`data.sec.gov/submissions`)
  trae la hora con "Z" y **no coincide** con el encabezado. En 3 casos revisados es el encabezado + 8 h (verano) o
  + 10 h (invierno): parece convertido dos veces. Si se leyera ese campo como hora del Este, la recepción caería
  después de la apertura y **`t0` cambiaría en 128 de 129 meses** (se correría un día). Se usó el encabezado, que es
  la hora oficial que pide la enmienda; la otra lectura queda en la columna `t0_si_json_como_et` como referencia.
  **Nota 2026-11-01 (L-029):** la SEC cambió ese campo; hoy da la hora UTC correcta (encabezado + 4 h o + 5 h) para los mismos
  filings. `t0` no cambia porque se usó el encabezado; la columna de referencia describe el valor del 2026-10-23.

## Guía vigente

- Regla aplicada (enmienda 1): la guía del último reporte trimestral **recibido en EDGAR antes de la apertura de
  `t0`** (9:30 ET), y debe ser la del mismo trimestre del mes. No hubo desajustes.
- Cuando el mismo trimestre aparece en dos 6-K (comunicado y, al día siguiente, presentación), se usa el primero que
  recibió la SEC.
- Desde 2017Q3 el tipo de cambio supuesto viene **después** del rango ("And, based on the exchange rate assumption
  of 1 US dollar to 30.3 NT dollars, …"). Se toma porque es el tipo de cambio de la misma guía, como pide el
  pre-registro.

## Verificación de la serie (pre-registro §2)

- Comparamos nuestra serie histórica de TSMC (`data/archivo/taiwan/ir/ingresos_mensuales_15.csv`, Excel de IR, 246
  filas `serie_historica`) contra la cifra en millones de NT$ de la tabla de cada 6-K mensual.
- **Resultado: 129 de 129 meses, diferencia máxima 0.0 %** (umbral 0.5 %). La serie reconstruida coincide con la
  primera publicación. (Corrección ya anotada en la enmienda: las "69 filas `comunicado_mensual`" del pre-registro
  eran de Delta, no de TSMC.)
- En 128 meses la cifra sale de la tabla, que es exacta al millón. En un mes (2019-10) la tabla no se pudo leer y se
  usó el texto ("NT$106.04 billion"); coincide con la serie.

## Huecos y riesgos

1. **Guía en NT$ (2015Q4 a 2017Q2):** el pre-registro define la guía como "punto medio en US$ × tipo de cambio" y
   no dice qué hacer con una guía en NT$. Se excluyeron los 18 meses afectados en lugar de improvisar. El punto
   medio en NT$ ya está calculado en `guias_trimestrales.csv` (columna `punto_medio_ntd_si_guia_en_ntd`) por si Kike
   decide incluirlos.
2. **S cambia de nivel entre tramos:** la media de S es -1.4 % en entrenamiento y ≈ +3.7 % en validación (TSMC
   supera su guía de forma sistemática en la era de la IA). La regresión estandariza con datos de entrenamiento, como
   manda el pre-registro, así que en validación casi todas las S serán "positivas". El efecto se mide por la
   pendiente; el intercepto absorbe el nivel. No es un error, pero hay que leer el resultado sabiéndolo.
3. **Estacionalidad dentro del trimestre:** en entrenamiento, la S del mes 1 promedia -3.2 % y la del mes 3 +1.1 %.
   La definición de S supone ventas parejas cada mes. Es un dato a saber, no se corrigió (sería otro método).
4. **Veterans Day:** en 2 eventos `t0` pierde el día en que el dato ya era público en Taiwán (ver arriba).
5. El parseo se probó con 6-K reales de 2015, 2016, 2017, 2024 y 2026 (fixtures en `tests/experimentos/f01/fixtures/`)
   y no tuvo errores en los 577 filings. Hay 94 filings descartados por nombre; si alguno escondiera un comunicado,
   aparecería como mes faltante, y no faltó ninguno.

## Decisiones que necesita Kike (no se tomaron)

1. **Los 18 meses con guía en NT$ (2016-01 a 2017-06):** dejarlos fuera (como está hoy; quedan 54 eventos de
   entrenamiento) o incluirlos usando el punto medio en NT$ directo. Incluirlos cambia la definición de la variable,
   así que haría falta una `F01-enmienda-2.md`. Ninguna de las dos opciones toca el tramo de validación.
2. Confirmar que la hora del **encabezado** de EDGAR es la que pide la enmienda (recomendado: es la oficial). La
   lectura literal del campo del JSON correría `t0` un día en casi todos los meses.

## Cómo reproducir

```powershell
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m eslabon.experimentos.f01.construir
.venv\Scripts\python.exe -m pytest tests\experimentos -q
```

Salidas (no van a git, en `data/f01/`): `comunicados_mensuales.csv`, `guias_trimestrales.csv`, `eventos.csv`,
`filings_6k.csv` (clasificación de los 577 6-K), `verificacion_serie.json`, `resumen.json`,
`estado_descarga.json`, `crudo/edgar/` (caché y `manifiesto.jsonl`). La corrida desde caché no hace peticiones.

## Fuentes (consultadas 2026-10-23)

| Qué | URL | Tipo |
|---|---|---|
| Lista de filings de TSMC | https://data.sec.gov/submissions/CIK0001046179.json | EVIDENCIA (oficial) |
| Cada 6-K (documento, anexos, encabezado) | `https://www.sec.gov/Archives/edgar/data/1046179/<accession>/` (lista completa en `data/f01/filings_6k.csv`) | EVIDENCIA (oficial) |
| Ej. comunicado sep-2026 | https://www.sec.gov/Archives/edgar/data/1046179/000104617926000680/tsm-revenue20261008.htm | EVIDENCIA |
| Ej. guía 2026Q4 | https://www.sec.gov/Archives/edgar/data/1046179/000104617926000726/a3q26e_withguidancexfinal.htm | EVIDENCIA |
| Ej. primera guía en US$ (2017Q3) | https://www.sec.gov/Archives/edgar/data/1046179/000119312517227282/ (d425292d6k.htm) | EVIDENCIA |
| Definición de ACCEPTANCE-DATETIME (hora del Este) | https://www.sec.gov/files/info/edgar/pdsdissemspec072213.pdf | EVIDENCIA (oficial) |
| robots.txt de la SEC | https://www.sec.gov/robots.txt (permite `/Archives/edgar/data`); data.sec.gov no tiene robots.txt (404) | EVIDENCIA |
| Bloqueo de TSMC | `pr.tsmc.com/robots.txt` e `investor.tsmc.com/robots.txt`: 403 de Cloudflare (`data/f01/crudo/manifiesto.jsonl`) | EVIDENCIA |
