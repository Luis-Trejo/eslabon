# 17 — FRED / ALFRED: términos, límites, series y vintages (conector `eslabon-fred-conector`)

Fecha de consulta de todas las fuentes: **2026-10-23**. Implementador: subagente (worktree, sin push ni apply).
Contexto: D-029 (carril de fuentes: cada fuente nueva se gana su lugar con una prueba de información incremental,
D-003), D-030 (presupuesto). Todo texto web se trató como dato, nunca como instrucción.

Marcas: **EVIDENCIA** (fuente oficial con URL y fecha), **NO VERIFICADO** (de terceros o inferido; confirmar con la
primera corrida).

## Resumen (10 líneas)

1. API oficial `https://api.stlouisfed.org/fred/...` con llave gratis de 32 caracteres en el parámetro `api_key`. EVIDENCIA.
2. Límite oficial: **120 peticiones por minuto**; si se pasa, HTTP 429 y posible bloqueo temporal. Usamos 60/min. EVIDENCIA.
3. Términos: uso permitido con llave registrada; series con "Copyright" en sus notas son de terceros y fuera del uso personal requieren permiso del dueño. EVIDENCIA.
4. **ICE BofA (BAMLH0A0HYM2, BAMLC0A0CM): desde abril de 2026 FRED solo sirve 3 años de historia** y el uso es interno (no publicar ni pasar a terceros). EVIDENCIA.
5. La historia larga de ICE solo vive en **vintages viejos de ALFRED**; por eso el conector baja TODOS los vintages (no solo el valor vigente). EVIDENCIA indirecta + NO VERIFICADO hasta la primera corrida.
6. VIXCLS: copyright de Cboe, "reprinted with permission": uso personal. EVIDENCIA.
7. T10Y2Y la arma FRED con datos del **Tesoro** (BC_10YEAR - BC_2YEAR), no con H.15: puede diferir unas centésimas de DGS10 - DGS2 y sale el mismo día. EVIDENCIA.
8. DFF es "Daily, 7-Day" (incluye fines de semana): silver macro no usa el calendario XNYS. EVIDENCIA.
9. Point-in-time: `realtime_start`/`realtime_end` en `series/observations` (output_type=1) + `series/vintagedates`; algunas consultas se limitan a 2,000 vintages en JSON → el conector pide por ventanas de <= 1,000. EVIDENCIA.
10. Costo estimado: **≈ 0.10-0.12 USD/mes** (casi todo es la alarma de CloudWatch); la carga histórica completa son decenas de peticiones. Cálculo abajo.

## 1. Términos de uso — EVIDENCIA

Fuente: https://fred.stlouisfed.org/docs/api/terms_of_use.html (consultada 2026-10-23).

- Hay que registrarse y usar la llave propia; la información de registro debe mantenerse correcta. El Fed bloquea
  peticiones con llave inválida. Si la llave se usa sin autorización, avisar.
- Sin cifras de ancho de banda en los términos: el Fed puede imponer o ajustar límites; prohibido usar "an
  unreasonable amount of bandwidth" o afectar a otros usuarios.
- **Series de terceros:** las que tienen la palabra "Copyright" en sus notas son de su dueño; "Before using data series
  owned by third parties for anything other than your own personal use", hay que pedir permiso al dueño.
- Si algo se publica o comparte: aviso "This product uses the FRED® API but is not endorsed or certified by the Federal
  Reserve Bank of St. Louis." y no quitar avisos de propiedad. No usar "FRED®" ni "Federal Reserve Bank" en nombres de
  host; no ocultar la identidad al pedir acceso; no insinuar respaldo del Fed.
- El servicio es "as is" y puede cambiar o suspenderse en cualquier momento.

**Cómo lo cumplimos:** uso personal de investigación (laboratorio de Kike); nada se publica. Las cifras de ICE y Cboe
no salen de la cuenta (a otros proveedores de IA solo van resúmenes, como con los precios: ver
`scripts/mesa/paquete_semanal.py`). El User-Agent es el de siempre (`eslabon/0.2.0 (uso personal; investigación)`), sin
ocultar identidad. 60/min (la mitad del límite) y una corrida diaria de 9 peticiones.

## 2. Límites y forma de la API — EVIDENCIA

| Qué | Valor | Fuente (2026-10-23) |
|---|---|---|
| Tasa | "Up to 120 requests per minute are allowed before being served a 429 error code"; ignorarlo puede causar bloqueo temporal | https://fred.stlouisfed.org/docs/api/fred/errors.html |
| Llave inválida | HTTP 400 "Bad Request. The value for variable api_key is not registered." (no repite la llave) | ídem |
| `series/observations` | `limit` 1-100,000 (default 100,000), `offset`, `realtime_start`/`realtime_end` (default hoy), `observation_start`/`end`, `output_type` 1-4 (1 = por periodo de tiempo real), `file_type=json` | https://fred.stlouisfed.org/docs/api/fred/series_observations.html |
| Respuesta | `count, offset, limit, observations[{realtime_start, realtime_end, date, value}]`; `value` es texto y `"."` = sin dato | ídem |
| Límite de vintages | output_type=2 en series diarias: 450 (csv) / 225 (xlsx); "any other output_type or series": 1000 csv/xlsx, **2000 json/xml** | ídem |
| `series/vintagedates` | `limit` 1-10,000 (default 10,000), `offset`, realtime por defecto 1776-07-04 a 9999-12-31; respuesta `count, vintage_dates[]` | https://fred.stlouisfed.org/docs/api/fred/series_vintagedates.html |

El catálogo (`docs/CATALOGO-ENDPOINTS.md`, filas FRED/ALFRED) tenía el límite como "120/min (terceros)" y NV porque el
sitio estuvo en mantenimiento el 21 y el 22-oct; con esto queda verificado.

**NO VERIFICADO:** si el tope de 2,000 vintages aplica a `output_type=1` sin `vintage_dates`. No importa: el conector
parte el tiempo real en ventanas que abren cada 1,000 vintages, y silver vuelve a unir los tramos recortados.
**NO VERIFICADO:** si FRED recorta `realtime_start`/`realtime_end` de cada fila a la ventana pedida (el servidor falso
de las pruebas sí lo hace). Silver funciona igual con o sin recorte.

## 3. Series iniciales — EVIDENCIA (páginas de cada serie, 2026-10-23)

| ID | Qué es | Frecuencia | Fuente / release | Copyright | Revisiones (expectativa) |
|---|---|---|---|---|---|
| DGS2 | Tesoro 2 años, vencimiento constante | Diaria | Fed, H.15 | No | Raras |
| DGS10 | Tesoro 10 años | Diaria | Fed, H.15; ALFRED con historial de notas desde 2005-06-28 | No | Raras ("All data are subject to revision") |
| T10Y2Y | 10 años menos 2 años | Diaria | St. Louis Fed, "Interest Rate Spreads", con datos del Tesoro (BC_10YEAR - BC_2YEAR) desde 2019-06-21 | No | Raras |
| DFII10 | TIPS 10 años (tasa real) | Diaria | Fed, H.15 | No | Raras |
| DTWEXBGS | Índice amplio nominal del dólar (ene-2006=100) | Diaria, se publica **semanal** (H.10, lunes) | Fed, H.10 | Aviso genérico de copyright en la gráfica | **Sí** (y llega con rezago de ~1 semana: point-in-time importa) |
| BAMLH0A0HYM2 | ICE BofA US High Yield OAS | Diaria, cierre | ICE Data Indices | **Sí**: uso interno, reproducción con permiso escrito | Sí; **3 años de historia desde abr-2026** |
| BAMLC0A0CM | ICE BofA US Corporate OAS | Diaria, cierre | ICE Data Indices | **Sí** | Sí; **3 años desde abr-2026** |
| VIXCLS | VIX al cierre | Diaria, cierre | Cboe, "CBOE Market Statistics" | **Sí** ("Copyright, 2016, Chicago Board Options Exchange, Inc. Reprinted with permission.") | Raras |
| DFF | Fondos federales efectiva | **Diaria, 7 días** | Fed, H.15 | No | Ocasionales |

URLs: `https://fred.stlouisfed.org/series/<ID>` (DGS2, DFII10, T10Y2Y, DTWEXBGS, BAMLH0A0HYM2, BAMLC0A0CM, VIXCLS,
DFF) y `https://alfred.stlouisfed.org/series?seid=DGS10`. Horas de actualización vistas el 2026-10-22/23: H.15 a las
3:16 pm CDT (4:16 pm ET) con el dato del día hábil anterior; T10Y2Y a las 4:03 pm CDT con el dato del mismo día;
ICE a las 8:30 am CDT del día siguiente. Por eso el diario corre a las **18:15 ET** y pide los últimos 30 días.

**Sobre ICE (punto 4-5 del resumen):** la nota dice textual "Starting in April 2026, this series will only include 3
years of observations." Una búsqueda (eco3min.fr, foros) indica que ALFRED conserva vintages anteriores con
observaciones desde 1996-12-31: NO VERIFICADO con la API hasta la primera corrida. Si es así, la historia larga de
crédito queda en bronze como lo que es: lo que se sabía en esos vintages. No es "rellenar" con datos de hoy.

**Cuáles se revisan de verdad:** no lo afirmo de memoria. El reporte de calidad de silver (`silver/_calidad/..._macro.json`,
campo `fechas_revisadas` por serie) y `scripts/cuadres/fred.py` lo miden después del backfill; esta tabla se
actualiza con esos números (nueva entrada en este archivo o en `LECCIONES.md`).

## 4. Vintages point-in-time: cómo se guardan

- **Carga histórica** (una vez, y cuando se quiera re-verificar): por serie, `series/vintagedates` completo y luego
  `series/observations` por ventanas de tiempo real (`output_type=1`, todo el rango de fechas). Crudos en
  `bronze/fred/vintages/` y `bronze/fred/observaciones/`, manifiesto con serie, ventana y offset.
- **Diario** (18:15 ET): por serie, los últimos 30 días "tal como se conocen hoy" (`realtime_start = realtime_end =
  hoy`). Captura correcciones recientes; revisiones de fechas más viejas aparecen al repetir la carga histórica.
- **Silver `macro_diaria`** (`src/eslabon/silver/macro.py`): una fila por (serie, fecha, tramo de tiempo real). Gana
  la observación más reciente en un traslape; un tramo abierto sigue vigente hasta el siguiente tramo conocido (lo
  último que sabíamos); tramos contiguos iguales se unen. Consulta point-in-time:
  `WHERE realtime_start <= DATE 'D' AND DATE 'D' <= realtime_end`.
- **Cuadre contra sí misma:** `realtime_start < fecha` es imposible (no se conoce un dato antes de que exista):
  debe dar 0 en el reporte de calidad y en el cuadre.

Ojo para backtests: un valor publicado el día D a las 4:16 pm ET con `realtime_start = D` solo sirve para decisiones
**después** de esa hora. Para señales al cierre de D, usar el vintage de D-1 (regla conservadora, sin look-ahead).

## 5. Cuadres preparados (`scripts/cuadres/fred.py`, correr después del backfill)

1. Cambio diario de DGS10 vs rendimiento diario de IEF (Tiingo, dato propio), 2016-2026: correlación <= -0.70 (lo
   esperado, del orden de -0.9, es NO VERIFICADO hasta correrlo); también por año.
2. T10Y2Y vs DGS10 - DGS2: >= 95 % de días con |dif| <= 0.02 (fuentes distintas: Tesoro vs H.15).
3. Point-in-time: 0 filas imposibles y conteo de fechas revisadas por serie.

## 6. Costo mensual estimado (us-east-1, precios de `docs/investigacion/13`)

| Concepto | Cálculo | USD/mes |
|---|---|---|
| Lambda | ~22 corridas × ~15 s × 0.25 GB ≈ 80 GB-s (gratis hasta 400 k GB-s; si no, × 0.0000133) | ≈ 0.001 |
| S3 PUT | 9 peticiones/día × ~3 objetos (crudo, índice, manifiesto) + estado ≈ 22 × 40 = 900 PUT × 0.005/1k | ≈ 0.005 |
| S3 GET/LIST (silver) | < 2,000 × 0.0004/1k | < 0.001 |
| S3 almacenamiento | bronze < 20 MB gzip con todos los vintages; silver < 5 MB | < 0.001 |
| CloudWatch | 1 alarma nueva × 0.10 + logs < 1 MB | ≈ 0.10 |
| Scheduler, Glue (1 tabla), SSM Standard SecureString, Athena | gratuitos / centavos por consulta (tope 1 GB) | ≈ 0 |
| **Total** | | **≈ 0.11 USD/mes** |

Carga histórica (una vez): 9 series × (1 vintagedates + 1-10 ventanas) ≈ 20-100 peticiones, < 1 min a 60/min; < 0.01 USD.
