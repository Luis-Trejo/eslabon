# Archivador PROVISIONAL de ingresos mensuales de Taiwán

Alta: 2026-10-21. Aprobado por Kike como medida temporal mientras se decide la arquitectura.

## Por qué existe y por qué es provisional

Las OpenAPI de TWSE y TPEx publican el reporte mensual de ingresos (`t187ap05_*`) **solo en su versión vigente**:
cada día que no se guarda se pierde el "qué se sabía ese día" (incluidas correcciones y empresas que reportan tarde).
Este script guarda la foto **cruda** dos veces al día para no perder historia point-in-time.

Es provisional a propósito: no usa lakehouse, DuckDB, DuckLake ni esquema; solo biblioteca estándar de Python.
Cuando se decida la arquitectura, estos `.json.gz` + `manifiesto.jsonl` se migran a la capa bronze tal cual.

## Qué guarda

| Fuente (carpeta) | Endpoint | Qué es | Filas (2026-10-21) |
|---|---|---|---|
| `twse_t187ap05_L` | https://openapi.twse.com.tw/v1/opendata/t187ap05_L | 上市公司: **listadas en TWSE** (TSMC 2330, UMC, ASE, Hon Hai, Quanta, Wiwynn, Accton, Delta…) | 1,088 |
| `twse_t187ap05_P` | https://openapi.twse.com.tw/v1/opendata/t187ap05_P | 公開發行公司: públicas **no listadas** | 302 |
| `tpex_t187ap05_O` | https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O | 上櫃公司: **OTC de TPEx** (Phison 8299, WIN Semi 3105, GlobalWafers 6488, VIS 5347…) | 893 |
| `tpex_t187ap05_R` | https://www.tpex.org.tw/openapi/v1/t187ap05_R | 興櫃公司: mercado emergente de TPEx | 366 |

Ojo: la nota `docs/investigacion/10` citaba `t187ap05_P` como la fuente de las listadas; es `t187ap05_L` (ya corregido).
`_P` se archiva igual porque es barato y no se puede recuperar después.

Cada fila trae: `出表日期` (fecha de generación, calendario ROC: `1151017` = 2026-10-17), `資料年月` (mes reportado,
`11509` = sep-2026), código, nombre, industria, ingreso del mes, mes anterior, mismo mes del año pasado, variaciones %,
acumulado del año y `備註` (comentario de la empresa). Montos en **miles de TWD**. Ejemplo real, TSMC sep-2026:
`營業收入-當月營收` = 511,857,399 (≈ NT$511.9 mil millones), +54.6 % anual.

Primera corrida real (2026-10-21 22:58 UTC): 4 fuentes, 0 fallas; 1,469,615 bytes crudos → ~237 KB en gzip.
A dos corridas diarias, y como solo se guarda una copia por día si el contenido no cambió, el crecimiento es de
~0.25-0.5 MB/día (≈ 100-180 MB/año).

## Dónde quedan los datos

```
data/archivo/taiwan/
  <fuente>/fecha=AAAA-MM-DD/<HHMMSS>Z.json.gz   respuesta HTTP cruda, gzip, hora UTC; nunca se sobrescribe
  manifiesto.jsonl                              una línea por corrida y fuente
  archivador.log                                log en UTC
```

Campos del manifiesto: `ingested_at` (UTC ISO), `fuente`, `url`, `http_status`, `bytes` (crudos, sin gzip), `sha256`
(de los bytes crudos), `filas`, `periodos` (valores de `資料年月`), `cambio_vs_anterior` (`null` = primera vez,
`true/false` vs el último registro exitoso), `archivo` (ruta relativa) y `error`.

Reglas: si el contenido es idéntico al último guardado **del mismo día**, no se escribe otro archivo (idempotente),
pero sí queda la línea en el manifiesto como evidencia de la observación. Si cambia, o es otro día, se guarda copia
nueva. Si dos corridas caen en el mismo segundo se agrega sufijo `_1`. Respuestas no-JSON, que no son lista o vacías
cuentan como error y no se guardan. Código de salida 1 si alguna fuente falló.

**`data/` solo vive en esta PC (está en `.gitignore`) y NO tiene respaldo.** Si se pierde el disco, se pierde la
historia acumulada y no hay forma oficial de reconstruirla (ver backfill). Ver pendientes.

## Cómo correrlo a mano y probarlo

```powershell
C:\Dev\radar-mercados\.venv\Scripts\python.exe -I C:\Dev\radar-mercados\scripts\archivar\taiwan_ingresos.py
C:\Dev\radar-mercados\.venv\Scripts\python.exe -I -m unittest discover -s C:\Dev\radar-mercados\scripts\archivar
```

Opciones: `--fuentes twse_t187ap05_L tpex_t187ap05_O` (subconjunto) y `--dir <carpeta>` (otra carpeta base).

## Tarea programada (nivel usuario, sin admin)

- Nombre: `\radar-mercados\archivar-taiwan`
- Corre a las **08:00 y 20:00** hora local (la PC está en `Central Standard Time (Mexico)`, UTC-6 sin horario de
  verano) = 14:00 y 02:00 UTC.
- Ejecuta `C:\Dev\radar-mercados\.venv\Scripts\pythonw.exe -I "C:\Dev\radar-mercados\scripts\archivar\taiwan_ingresos.py"`
  (`pythonw` para que no parpadee una consola; el resultado queda en el log y el manifiesto).
- `StartWhenAvailable` activado (si la PC estaba apagada a la hora, corre al volver), límite de 30 min, no lanza
  una segunda instancia si sigue corriendo, corre con batería.
- Modo **"solo interactivo"**: corre únicamente con la sesión de Kike iniciada. Correr sin sesión pediría guardar la
  contraseña de Windows en el Programador de tareas; no se hizo.

Ver, correr, pausar, borrar:

```powershell
schtasks /Query /TN "radar-mercados\archivar-taiwan" /V /FO LIST
schtasks /Run   /TN "radar-mercados\archivar-taiwan"
schtasks /Change /TN "radar-mercados\archivar-taiwan" /DISABLE    # pausar
schtasks /Change /TN "radar-mercados\archivar-taiwan" /ENABLE     # reanudar
schtasks /Delete /TN "radar-mercados\archivar-taiwan" /F          # borrar
```

`Último resultado` = 0 es éxito; 1 = alguna fuente falló (ver `archivador.log` y el campo `error` del manifiesto).

## Términos de uso y robots (revisados 2026-10-21)

- **TWSE OpenAPI**: el swagger dice "歡迎各位介接使用" (bienvenidos a integrarse) y enlaza los términos de TWSE y la
  licencia de datos abiertos (政府資料開放授權條款-第1版, https://data.gov.tw/license, pide citar la fuente).
  Los términos de TWSE (https://www.twse.com.tw/zh/terms/use.html) **prohíben bajar datos con scripts/crawlers salvo
  por la vía que TWSE consienta**, y exceptúan los datos que TWSE autorizó al portal de datos abiertos. La OpenAPI es
  esa vía. `openapi.twse.com.tw/robots.txt` no existe (404); `www.twse.com.tw/robots.txt` permite todo salvo
  `/epaper/` y `/FTSE/`.
- **TPEx OpenAPI**: mismos términos en esencia (https://www.tpex.org.tw/zh-tw/gtsm_disclaimer.html): prohíbe descarga
  automatizada salvo vía consentida y exceptúa lo autorizado a data.gov.tw. Su OpenAPI está publicada para integrarse.
  `www.tpex.org.tw/robots.txt` no existe.
- data.gov.tw publica el mismo conjunto (dataset 18420, `上市公司每月營業收入彙總表`, licencia abierta v1) apuntando a
  la OpenAPI y a `https://mopsfin.twse.com.tw/opendata/t187ap05_L.csv`: también es la foto vigente.
- Ritmo: 4 peticiones por corrida, 2 corridas al día, User-Agent identificado. Muy por debajo de cualquier límite.

## Backfill (meses pasados): hallazgos

**No se encontró una vía oficial *y permitida para scripts* que dé el histórico completo de todas las empresas.**

1. **OpenAPI TWSE/TPEx y data.gov.tw**: solo el mes vigente (verificado: las 4 fuentes traen únicamente `資料年月` =
   `11509`). No tienen parámetro de fecha.
2. **Archivo histórico de MOPS** (`https://mops.twse.com.tw/nas/t21/sii/t21sc03_<año ROC>_<mes>_0.html` y su par
   `/otc/`, y los CSV de `mopsov.twse.com.tw`): es la fuente oficial con historia desde 2013 (IFRS) y antes.
   Pero:
   - `https://mopsov.twse.com.tw/robots.txt` es `User-Agent: * / Disallow: /` (solo permite a bingbot): **prohibido
     para nosotros**.
   - `mops.twse.com.tw` no tiene robots.txt (404), pero es sitio de TWSE y sus términos prohíben la descarga
     automatizada fuera de la vía consentida (la OpenAPI).
   - Por eso **no se bajó ni el mes de prueba**: no está claramente permitido. Tampoco se verificó si esas rutas
     `nas/` siguen vivas tras el rediseño de MOPS.
3. **Vías legítimas para recuperar historia** (requieren decisión de Kike):
   - **TSMC**: el Excel de investor.tsmc.com trae 1999-2026 (ya es fuente P0 aparte).
   - **Por empresa**: las páginas de relación con inversionistas de cada compañía de la canasta (≈10-20 empresas)
     suelen publicar su historial mensual; es descarga manual o puntual, empresa por empresa.
   - **Pedir permiso a TWSE/TPEx**: los términos permiten la descarga "經同意者" (con su consentimiento). Se puede
     escribir al contacto que lista el dataset 18420 de data.gov.tw ("開放資料管理者", 02-2792-8188) o al formulario de
     contacto de TWSE, pidiendo autorización para bajar el
     archivo t21sc03 mensual desde 2013 a ritmo lento.
   - **Consulta manual en el navegador**: MOPS permite ver/descargar el CSV de un mes a mano; un humano bajando
     ~150 meses × 2 mercados es tedioso pero no viola los términos.
   - Agregadores de terceros (p. ej. FinMind) tienen la serie desde ~2002, pero hay que revisar sus términos y
     licencia antes; no se tocaron.
4. **Si Kike obtiene permiso**, el backfill se haría así: un script aparte (no este), 1 petición cada 10-15 s, solo en
   horario nocturno de Taiwán, de 2013-01 al mes anterior, `sii` y `otc` (~300 páginas, ~1-1.5 h), guardando cada
   respuesta cruda con su URL y fecha de descarga en `data/archivo/taiwan/backfill_mops/`, marcada como
   **no point-in-time** (refleja el dato corregido, no lo que se sabía ese mes).

## Qué necesita aprobación de Kike

1. **Respaldo** de `data/archivo/taiwan/` fuera de esta PC (p. ej. copia semanal cifrada a un disco externo o nube
   personal). Hoy no hay ninguno.
2. **Backfill**: elegir entre (a) pedir permiso a TWSE/TPEx para el archivo MOPS, (b) bajar a mano los IR de la
   canasta, (c) evaluar un agregador de terceros, o (d) quedarse solo con la historia desde 2026-10-21.
3. Si quiere que la tarea corra **sin sesión iniciada** (requiere guardar su contraseña de Windows en el Programador
   de tareas; lo haría él a mano) o que **despierte la PC** para correr.
4. Cuando se decida la arquitectura: migrar estos archivos a bronze y retirar este script y la tarea.
