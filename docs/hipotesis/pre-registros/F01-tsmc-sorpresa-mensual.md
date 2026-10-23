# Pre-registro F01 — Sorpresa en las ventas mensuales de TSMC → SOXX contra SPY

> **Estado:** firmado con el commit que agrega este archivo (2026-10-23). Desde ese commit el archivo es
> **inmutable**: cualquier cambio va en un archivo nuevo `F01-enmienda-N.md` con su motivo, y cuenta como intento
> adicional. Aprobado por Kike el 2026-10-23 (D-025). Origen: tarjeta `2026-10-23-semis-claude-1` reformulada por el
> escéptico (`hipotesis/candidatas/2026-10-23/esceptico.json`).
>
> **Nadie ha visto resultados.** Ningún agente ha cruzado las ventas mensuales de TSMC con precios de SOXX/SPY en
> nuestros datos. La única cifra vista es el comunicado de septiembre de 2026 (verificación de fuente).

## 1. Hipótesis

Cuando TSMC publica su ingreso mensual, la **sorpresa** contra lo que implica su guía trimestral vigente predice el
rendimiento de SOXX contra SPY en las 21 sesiones siguientes: sorpresa positiva → SOXX gana a SPY; negativa → pierde.

**Mecanismo:** TSMC es el cuello de botella de fabricación de la cadena de la IA; su ingreso mensual es el dato
físico más temprano y frecuente de demanda real de chips avanzados. Si el mercado de EE. UU. incorpora ese dato de
Taiwán con lentitud (poca atención, otra zona horaria, otro idioma, dato mensual en NT$), la sorpresa se refleja en
semis de EE. UU. durante días o semanas.

**Lo que la mataría:** coeficiente de sorpresa ≤ 0 o no significativo en validación; o que no supere al placebo de
fechas; o que desaparezca al controlar la reversión de corto plazo.

## 2. Datos (todos point-in-time)

| Dato | Fuente | Regla point-in-time |
|---|---|---|
| Ingreso mensual de TSMC (NT$) | Archivo propio `data/archivo/taiwan/` (comunicados y serie histórica de IR) | Antes de usar la serie histórica reconstruida (177 filas), compararla contra las 69 filas `comunicado_mensual`; si la diferencia máxima supera 0.5 %, se usan solo los comunicados |
| **Fecha y hora exactas** de cada comunicado mensual | Archivo de comunicados de `pr.tsmc.com` (respetando `robots.txt` y términos) | `t0` = primera sesión de NYSE cuya apertura es posterior a la hora de publicación. Si no se puede fechar un mes, ese evento se excluye (y se reporta cuántos) |
| Guía trimestral (rango de ingreso en USD y tipo de cambio supuesto) | Comunicados de resultados trimestrales de TSMC (`investor.tsmc.com`) | La guía vigente es la del último reporte trimestral publicado **antes** de `t0` |
| Precios de SOXX y SPY | `silver.barras_diarias` (Alpaca; Tiingo como verificación) | Rendimientos totales: cierres ajustados por splits y dividendos con datos conocidos en cada fecha |

## 3. Variables

- **Guía en NT$:** `G_q = punto medio del rango en USD × tipo de cambio supuesto en la misma guía`.
- **Sorpresa del mes m del trimestre q** (m = 1, 2, 3): `S = (ingreso acumulado del trimestre hasta m) / (G_q × m/3) − 1`.
  Trimestres sin guía reconstruible se excluyen (se reporta cuántos). No hay sorpresa alternativa de respaldo.
- **Rendimiento objetivo:** `Y = R(SOXX) − R(SPY)` del cierre de `t0 − 1` al cierre de `t0 + 20` (21 sesiones).
- **Control de reversión:** `C = R(SOXX) − R(SPY)` de `t0 − 22` a `t0 − 1`.

## 4. Prueba primaria (una sola celda)

Regresión por eventos `Y = a + b·S_std + c·C + e` (S estandarizada con media y desviación del periodo de
entrenamiento, nunca del de validación). Errores estándar robustos (HAC Newey-West, 1 rezago) y, como confirmación,
bootstrap por bloques de 3 eventos.

**Criterio de éxito (todos):**
1. En **validación**, `b > 0` con p unilateral < 0.05.
2. **Placebo:** se repite la regresión con 20 fechas falsas (desplazamientos de ±10 a ±40 sesiones, sin traslape con
   ventanas reales); el `b` real debe quedar por encima del percentil 95 de los placebos.
3. El signo de `b` en entrenamiento y en validación es el mismo.

## 5. Muestras

| Tramo | Periodo de eventos | Uso |
|---|---|---|
| Entrenamiento | 2016-01 a 2021-12 (~72 eventos) | Revisar datos, estandarizar S, verificar que el código funciona. **No** se ajusta nada con base en el resultado de `b` |
| Validación (holdout de la familia) | 2022-01 a 2026-09 (~57 eventos) | Veredicto. Se corre **una vez** |
| Paper (prospectivo) | Desde 2026-10 | Veredicto final antes de cualquier uso (D-019) |

## 6. Sensibilidades declaradas (no pueden reemplazar a la primaria)

1. Condicional: solo eventos con `C < 0` (la forma original de la tarjeta: "buena noticia de TSMC con semis castigados").
2. Horizonte de 5 sesiones.
3. SMH en lugar de SOXX.

**Total de variantes de la familia: 4** (primaria + 3). Se anotan todas en el registro de intentos
(`src/eslabon/validacion/registro.py`), aunque fallen.

## 7. Estrategia y costos (solo si la prueba primaria pasa)

Regla: en `t0`, si `S > 0`, cartera 50 % SOXX + 50 % SPY durante 21 sesiones; si `S ≤ 0`, 100 % SPY. Sin cortos ni
apalancamiento. Costos: 10 pb por operación (ida o vuelta) más la comisión real del broker; acciones fraccionadas
(Alpaca) y, como escenario adverso, acciones enteras con 1,000 USD (L-012).

**Barra de DSR** (calculada con `sharpe_minimo_para_dsr`, 2026-10-23): con N = 4 variantes y 4.75 años de
validación, el mejor Sharpe esperado por suerte es 0.48; para DSR > 0.95 hace falta un Sharpe anual del diferencial
de al menos **1.24**. Si la regresión pasa pero la estrategia no llega a esa barra, el veredicto es "efecto real pero
no explotable con este capital" y no va a paper.

## 8. Presupuesto y gobierno

- Familia **F01** del año (la familia nula del analista cuantitativo del 2026-10-23, "líder-seguidor semanal entre
  eslabones", cuenta como F00). Quedan 10 de 12.
- Implementa el constructor de experimentos **exactamente** este documento (`docs/MOTOR-DE-MEJORA.md`, rol 4).
- Primer entregable: el conjunto de datos de eventos (fechas, guía, sorpresa) con su verificación, **antes** de mirar
  cualquier rendimiento. Kike lo revisa en 5 minutos.
- Riesgos reconocidos: ~130 eventos en total (poco poder estadístico); el dato es público y seguido; parte de la
  serie es reconstruida; la guía trimestral se publica en USD y el ingreso mensual en NT$.
