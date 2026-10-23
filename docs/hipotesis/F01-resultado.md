# F01: resultado de la prueba (2026-10-23)

> Pre-registro `pre-registros/F01-tsmc-sorpresa-mensual.md` + enmienda 1 (D-026) + D-027. Corrida **única** el
> 2026-10-23 17:07 UTC, sobre el commit `62eb5f9`, con el código `src/eslabon/experimentos/f01/prueba.py`.
> Autor: constructor de experimentos (subagente). Resultados crudos: `data/f01/resultados/` (no van a git).

## Veredicto: NO PASA

1. La sorpresa de ventas de TSMC **no predice** cómo le va a SOXX contra SPY en el mes siguiente: en validación
   (2022-2026) el efecto es prácticamente cero (b = +0.07 puntos por cada desviación de sorpresa, p = 0.47).
2. Falla 2 de los 3 criterios: no es significativo y **no le gana a las fechas falsas** (queda justo a la mitad
   de los 20 placebos). Solo cumple "mismo signo en los dos tramos", que con b ≈ 0 no dice nada.
3. Por regla, **la estrategia del §7 no se corrió** y F01 no va a paper. La familia queda cerrada como "no funciona".

## Qué se midió, en simple

Por cada mes, el día en que el dato de TSMC ya era público en Nueva York (`t0`), medimos cuánto le ganó SOXX (ETF de
semiconductores) a SPY (el S&P 500) en las 21 sesiones siguientes, con dividendos incluidos. Luego vimos si los meses
con sorpresa positiva (TSMC vende más de lo que su guía implicaba) fueron meses en que SOXX le ganó más a SPY.
Se descuenta lo que SOXX ya venía haciendo el mes anterior (control C).

`b` = cuántos puntos porcentuales extra gana SOXX contra SPY por cada "desviación estándar" de sorpresa (5.2 puntos de
sorpresa). Si la idea fuera cierta, `b` sería claramente positivo.

## Tabla principal

| | Entrenamiento (2017-07 a 2021-12) | Validación (2022-01 a 2026-08) |
|---|---|---|
| Eventos | 54 | 56 |
| b (puntos de SOXX−SPY por desviación de S) | +0.12 | **+0.07** |
| Error estándar (HAC Newey-West, 1 rezago) | 0.54 | 1.07 |
| p unilateral (t de Student, n−3 gl) | 0.41 | **0.47** (hacía falta < 0.05) |
| Bootstrap por bloques de 3 (10,000): p(b ≤ 0) | — | 0.39; intervalo 90 %: −1.54 a +2.20 |
| Placebo (20 fechas falsas): percentil 95 de b | — | **+0.74** (b real +0.07 no lo supera) |
| Placebos con b ≥ b real | — | 10 de 20 (50 %) |
| c (control del mes anterior) | −0.23 | +0.21 |

**Criterios:** (1) b > 0 con p < 0.05 en validación: **NO**. (2) b real > p95 de placebos: **NO**. (3) mismo signo
en ambos tramos: sí (pero los dos son ≈ 0).

Datos de b en placebo (validación), por desplazamiento en sesiones: −36: +0.14, −34: +0.39, −33: +0.62, −32: +0.24,
−30: +0.26, −29: −0.06, −15: +0.75, −13: +0.74, −12: +0.47, −11: +0.70, +12: +0.11, +14: −0.04, +15: −0.62,
+29: −0.58, +31: −1.52, +32: −1.50, +33: −1.28, +34: −1.04, +35: −0.54, +36: −0.37 (puntos porcentuales).

**Eventos:** 111 válidos (54 + 57). El de 2026-09 (`t0` = 2026-10-08) queda fuera de la primaria porque su ventana
termina después del último precio disponible (2026-10-21); sí entra en la sensibilidad de 5 sesiones.

## Sensibilidades (solo reporte; no cambian el veredicto)

| Variante | Entrenamiento: b (p) | Validación: b (p) | n (ent. / val.) |
|---|---|---|---|
| 1. Solo eventos con C < 0 | +1.23 (0.09) | **−0.70** (0.67) | 21 / 24 |
| 2. Horizonte de 5 sesiones | +0.58 (**0.019**) | +0.08 (0.44) | 54 / 57 |
| 3. SMH en lugar de SOXX | +0.15 (0.39) | +0.07 (0.47) | 54 / 56 |

Ninguna funciona en validación. Ojo con la 2: en entrenamiento se veía "significativa" a 5 días y fuera de muestra
desapareció. Es exactamente el tipo de espejismo que el pre-registro existe para atrapar; no se debe "rescatar" F01
por ahí (sería una prueba nueva, con otra familia y otro presupuesto).

## Cuadres (con números)

| Cuadre | Resultado |
|---|---|
| Sesiones de precios vs calendario NYSE (XNYS) | Alpaca 2,716 = Tiingo 2,716 = XNYS 2,716 sesiones (2016-01-04 a 2026-10-21), idénticas |
| `t0` es sesión NYSE | 111 de 111 |
| Traslape de ventanas | Eventos separados 14 a 26 sesiones (mediana 21). 42 de 110 pares consecutivos se traslapan; **0** traslapes con el evento i+2 → el HAC con 1 rezago cubre la dependencia |
| Alpaca vs Tiingo, SOXX (ventanas Y y C) | Diferencia máxima **0.0 pb**, mediana 0.0 pb (110 y 111 ventanas) |
| Alpaca vs Tiingo, SPY | Mediana 0.0 pb; máximo 71.9 pb (Y) y 63.8 pb (C), ambos en el evento **2020-02** (entrenamiento). Única ventana > 50 pb. Causa: cierres distintos en marzo de 2020 (p. ej. 2020-03-12: Alpaca 255.24 vs Tiingo 248.11) |
| Alpaca vs Tiingo, SMH | Máximo 2.9 pb (Y) y 12.0 pb (C); ninguna > 50 pb |
| Dividendos | 95 en ambas fuentes, diferencia máxima 0.0000001 USD. Muestra: SPY 2023-03-17 1.506204 = 1.506204; SOXX 2024-03-21 0.224947 = 0.224947; SMH 2022-12-19 2.401 = 2.401. **A Alpaca le faltan 2 dividendos de SPY** (2016-03-18 y 2018-06-15, 1.245568 USD); el segundo toca Y del evento 2018-05 y C del 2018-06 (~45 pb, entrenamiento) |
| Splits | SMH 2023-05-05 ×2 y SOXX 2024-03-07 ×3, iguales en ambas fuentes; los cierres son crudos en ambas (SOXX 689.60 → 237.75; SMH 243.61 → 124.38) |
| Estandarización de S | Media −1.4315 % y desviación 5.2348 % recalculadas = las de `resumen.json` (diferencia < 1e-17) |
| b recalculado con otro método (precio ajustado hacia atrás + `numpy.lstsq`, script aparte `cuadres_prueba.py`) | Validación +0.000697490 vs +0.000697490 (diferencia 1e-16); entrenamiento igual (2e-17) |
| Misma regresión con precios y acciones de **Tiingo** | Validación b idéntico (+0.07); entrenamiento +0.115 vs +0.120 |
| Alpaca con acciones de Tiingo (cubre el dividendo faltante) | Validación idéntico; entrenamiento +0.106 |

Las discrepancias de fuente (2020-02 y el dividendo de 2018) están todas en entrenamiento y no cambian el signo ni
el veredicto. El tramo de validación cuadra al 100 % entre fuentes.

## Decisiones de método que el pre-registro no fijaba (declaradas en el código antes de correr)

- **Placebo:** el pre-registro pide desplazamientos de ±10 a ±40 sesiones "sin traslape con ventanas reales". El
  traslape literal es imposible: las ventanas reales cubren el **97.5 %** de las sesiones (eventos mensuales, ventanas
  de 21 sesiones). Se usó: candidatos = desplazamientos cuya fecha falsa no cae a ≤ 2 sesiones de ningún `t0` real
  (salvo a lo más 1 evento), calculado solo con el calendario → ±10..±15 y ±29..±36 (28 valores); se eligieron 20 con
  semilla 20261023: −36, −34, −33, −32, −30, −29, −15, −13, −12, −11, +12, +14, +15, +29, +31..+36. En los
  desplazamientos positivos se pierden 2-3 eventos finales sin precio.
- **HAC:** núcleo de Bartlett, 1 rezago, corrección n/(n−k); p con t de Student de n−3 grados de libertad (con
  normal da casi igual: 0.474).
- **Bootstrap:** bloques móviles de 3 eventos, 10,000 réplicas, semilla 20261023; p = fracción de b* ≤ 0.
- **Rendimiento total:** dividendo reinvertido y split aplicado en la fecha ex, con las acciones corporativas de la
  misma fuente (Alpaca). Sin statsmodels/scipy en `.venv`: HAC y t de Student implementados y probados contra tablas
  y contra un cálculo a mano (`tests/experimentos/f01/test_f01_estadistica.py`).

## Registro de intentos

Las 4 variantes (primaria + 3 sensibilidades) quedaron en **`data/f01/registro_intentos.jsonl`** (local), con
configuración, hash, commit `62eb5f9`, semilla y métricas. No se escribió en `s3://eslabon-bronze-881953411486/
registry/intentos/` porque ese prefijo solo lo escribe el rol `eslabon-backtest-rol` y los subagentes no escriben
estado (`MOTOR-DE-MEJORA.md`). **Pendiente:** que la sesión principal suba esos 4 registros a bronze.

## Qué aprendimos

1. **El dato mensual de TSMC no le da ventaja a un mes vista sobre SOXX/SPY**, al menos medido como sorpresa contra
   la guía. Lo más probable: el mercado lo incorpora rápido (TSMC lo publica antes de la apertura en EE. UU. y es
   muy seguido), o la "sorpresa contra guía prorrateada" es una medida ruidosa (ventas no parejas dentro del
   trimestre; TSMC le gana a su guía casi siempre desde 2022).
2. **La máquina funcionó:** el patrón que se veía en entrenamiento a 5 días (p = 0.02) murió en validación. Sin
   pre-registro, alguien lo habría "descubierto".
3. **Cuadre de fuentes:** Alpaca omite al menos 2 dividendos de SPY (2016-03-18, 2018-06-15) y tiene cierres raros en
   marzo de 2020; Tiingo es más completo en esos puntos. Vale como lección para el ajuste de rendimientos en silver.
4. F01 consumió 1 de las 12 familias del año (quedan 10, contando F00).

## Cómo reproducir

```powershell
$env:PYTHONPATH="src"
.venv\Scripts\python.exe -m eslabon.experimentos.f01.cuadres_prueba datos   # cuadres de datos
.venv\Scripts\python.exe -m eslabon.experimentos.f01.prueba                 # la prueba (agrega al registro)
.venv\Scripts\python.exe -m eslabon.experimentos.f01.cuadres_prueba b       # cuadre independiente de b
.venv\Scripts\python.exe -m pytest -q
```

Los precios se leen de `data/f01/precios/` (copia de Athena, perfil default, solo SELECT, 2026-10-23); si no
existen, `prueba.py` los descarga. Volver a correr `prueba.py` agrega otra vez las 4 filas al registro (mismo hash:
no cambia el conteo de intentos únicos).
