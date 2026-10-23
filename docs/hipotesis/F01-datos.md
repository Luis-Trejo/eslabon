# F01 — Conjunto de eventos (fechas, guía, sorpresa): estado al 2026-10-23

> Primer entregable del pre-registro `pre-registros/F01-tsmc-sorpresa-mensual.md` (D-025). **Aquí no hay precios ni
> rendimientos**: nadie los miró. Autor: constructor de experimentos (subagente), 2026-10-23.

## Resumen (5 líneas)

1. **El conjunto de eventos NO se pudo construir**: los dos sitios oficiales de TSMC (`pr.tsmc.com` e
   `investor.tsmc.com`) nos responden **403 de Cloudflare ("Sorry, you have been blocked")** hasta para `robots.txt`.
2. Por regla no se evadió el bloqueo (ni otro User-Agent, ni otro cliente, ni copias de terceros) y EDGAR quedó fuera
   porque falta el correo de contacto (P-08). Resultado: **0 de 129 eventos válidos**; 128 sin fecha, 129 sin guía.
3. El código ya está listo y probado (descarga con caché, parseo, t0 con calendario NYSE, sorpresa S, exclusiones):
   en cuanto haya acceso a los comunicados, se vuelve a correr y salen los CSV completos.
4. La hora típica de publicación **no quedó verificada con fuente primaria**; hay pistas de terceros (≈14:00-14:40
   hora de Taiwán en años recientes) que **no** se usaron.
5. Hacen falta decisiones de Kike/coordinador (abajo): de dónde sacar los comunicados y la guía, y qué hora usar
   cuando solo hay fecha.

## Qué pasó, en simple

Para medir la "sorpresa" de cada mes necesitamos dos cosas por mes: **cuándo** publicó TSMC su venta mensual (para
saber desde qué día el mercado de EE. UU. ya la conocía) y **cuánto había prometido** vender ese trimestre (su guía).
Las dos viven en los sitios de TSMC. Hoy esos sitios bloquean a nuestra computadora (el 2026-10-22 sí nos dejaron
bajar el Excel histórico; hoy ya no, ni con el mismo programa). Un bloqueo es un "no" del dueño del sitio, así que nos
detuvimos.

## Números

| Concepto | Cantidad |
|---|---|
| Meses en el periodo (2016-01 a 2026-09) | 129 |
| Meses con fecha de publicación | 1 (2026-09: 2026-10-08, verificado antes por el escéptico en https://pr.tsmc.com/english/news/3343) |
| … con hora exacta | 0 |
| Trimestres con guía reconstruida (2015Q4 a 2026Q4) | 0 de 45 |
| Eventos válidos | **0** |
| Excluidos | 129: 128 `sin_fecha` (comunicado no disponible, sitio bloqueado) y todos `sin_guia` y/o `acumulado_incompleto` |

Tabla por año (n eventos, S mínima/mediana/máxima): **no aplica**, no hay ningún evento con S.

## Hora típica de publicación

- **No verificada con fuente primaria.** Sin la página de TSMC no hay hora oficial.
- Pistas de terceros, **NO usadas** (NO VERIFICADO): la búsqueda web del 2026-10-23 encontró notas de TechNews
  (`finance.technews.tw/AAAA/MM/DD/tsmc-2330-AAAAMM-financial-report/`) con hora de nota ~14:10-14:40 (Taiwán) en
  2024-2026, y 06:40 (2021-12) y 10:20 (2019-12) en años viejos. La hora de una nota es posterior a la del
  comunicado, así que solo sirve como cota; y el cambio entre años sugiere que la hora **no** fue igual siempre.
- Por qué importa: la bolsa de Nueva York abre a las 9:30 ET = 21:30 (verano de EE. UU.) o 22:30 (invierno) hora de
  Taiwán. Si TSMC publica en la tarde de Taiwán, `t0` es **el mismo día**; si solo sabemos la fecha y suponemos lo
  peor (23:59 de Taiwán), `t0` se corre **al día siguiente** y se pierde justo el día del anuncio (el ataque del
  escéptico). Ejemplo: sep-2026 → `t0` = 2026-10-09 con la regla conservadora; sería 2026-10-08 con hora de tarde.
- **Regla aplicada hoy:** conservadora (23:59:59 de Taiwán) para el único mes con solo fecha. Es segura (no mete
  información del futuro) pero puede matar un efecto real. Cambiarla necesita evidencia y decisión.

## Verificación de la serie (pre-registro §2)

- Corrección al pre-registro (dato, no cambia el método): en `data/archivo/taiwan/ir/ingresos_mensuales_15.csv`,
  **TSMC tiene 246 filas, todas `serie_historica`** (Excel de IR bajado el 2026-10-22). Las "69 filas
  `comunicado_mensual`" son de **Delta** y las "177" son de **Hon Hai**. La comparación que sí tiene sentido es la
  serie de TSMC contra los comunicados de `pr.tsmc.com`.
- Hecho: **1 de 129 meses** comparado (2026-09): 511,857 vs 511,860 millones de NT$, diferencia 0.0006 % (es el
  redondeo del Excel). **No basta** para aceptar la serie: la verificación queda pendiente.

## Huecos y riesgos

1. **Comunicados mensuales y guías trimestrales: bloqueados** (403 Cloudflare en `pr.tsmc.com` e
   `investor.tsmc.com`, 2026-10-23 ~16:00 UTC; ver `data/f01/estado_descarga.json` y `data/f01/crudo/manifiesto.jsonl`).
2. **EDGAR (6-K de TSMC, CIK 1046179)**: alternativa oficial con hora exacta de presentación, pero requiere el correo
   de contacto en el User-Agent (P-08 pendiente). No se usó.
3. **Guía en NT$ en años viejos**: no se sabe (no verificado) desde cuándo TSMC da la guía en dólares. Si en
   2015-2016 venía en NT$, el pre-registro (punto medio USD × tipo de cambio) no la cubre; el código hoy **excluye**
   esos trimestres con motivo `decision_pendiente` en lugar de improvisar.
4. **El parseo** se escribió con el formato conocido del comunicado de sep-2026 y no se ha probado contra páginas
   reales (no se pudieron bajar). Al tener acceso hay que revisar 3-4 comunicados de distintos años.
5. **Regla de guía vigente** aplicada: la guía cuenta si su fecha (Taiwán) es **anterior** a la fecha de `t0` (no el
   mismo día). Es la lectura conservadora de "publicada antes de t0"; en la práctica no debería excluir nada porque
   TSMC reporta trimestre a media mes y el mensual hacia el día 10.

## Decisiones que necesita Kike (no se tomaron)

1. **De dónde sacar comunicados y guías**, una de:
   a. Kike revisa desde su navegador si `pr.tsmc.com` le abre (el bloqueo puede ser de la IP de salida actual, p. ej.
      VPN). Si abre normal y sin reto, volver a intentar el script con su OK.
   b. Aprobar el correo de contacto para EDGAR (P-08) y usar los 6-K (oficiales, con hora exacta). Esto **cambia la
      fuente** del pre-registro → `F01-enmienda-1.md`.
   c. Fuentes de terceros que replican el comunicado (TechNews, design-reuse) → también enmienda, y es dato de
      menor calidad.
   d. Kike baja a mano los comunicados desde su navegador (129 + 45 páginas) y el script los parsea desde la caché.
2. **Regla de hora cuando solo hay fecha**: conservadora (hoy) o "hora típica" con evidencia primaria.
3. **Trimestres con guía en NT$** (si existen): excluir (hoy) o usar el punto medio en NT$ directo (enmienda).

## Cómo reproducir

```powershell
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m eslabon.experimentos.f01.construir            # intenta bajar
$env:PYTHONPATH = "src"; .venv\Scripts\python.exe -m eslabon.experimentos.f01.construir --sin-red  # solo caché
.venv\Scripts\python.exe -m pytest tests\experimentos -q
```

Salidas (no van a git): `data/f01/comunicados_mensuales.csv`, `guias_trimestrales.csv`, `eventos.csv`,
`verificacion_serie.json`, `estado_descarga.json`, `crudo/`.

## Fuentes (consultadas 2026-10-23)

| Qué | URL | Resultado | Tipo |
|---|---|---|---|
| robots.txt de PR de TSMC | https://pr.tsmc.com/robots.txt | 403 Cloudflare (3 intentos con UA identificado, pausados) | EVIDENCIA (del bloqueo) |
| robots.txt de IR de TSMC | https://investor.tsmc.com/robots.txt | 403 Cloudflare (copia previa del 2026-10-22 en `data/archivo/taiwan/ir/_robots/` permitía todo salvo búsqueda/formularios) | EVIDENCIA |
| Comunicado sep-2026 | https://pr.tsmc.com/english/news/3343 | NT$511,860 M, publicado 2026-10-08 (verificado por el escéptico el 2026-10-23, no por este agente) | EVIDENCIA (de segunda mano) |
| Notas de TechNews por mes | https://finance.technews.tw/2026/01/09/tsmc-2330-202512-financial-report/ (y similares) | horas de nota, solo como pista | NO VERIFICADO / terceros, no usado |
| Réplica de comunicado | https://cn.design-reuse.com/news/56334/tsmc-may-2024-sales-report.html | may-2024 publicado 2024-06-07 | terceros, no usado |
| Plazo legal del mensual | 證券交易法 art. 36 (ver `scripts/archivar/README.md`) | a más tardar el día 10 | EVIDENCIA (previa) |
