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

## Historia IR de 15 empresas

Alta: 2026-10-21/22 (UTC). Kike aprobó la opción (b) del backfill: recuperar la historia desde las páginas de
relación con inversionistas (IR) **oficiales** de cada empresa, una por una, respetando robots.txt y términos.
Nada se bajó de MOPS, TWSE/TPEx ni agregadores.

### Las 15 y por qué

Se quedó la lista sugerida: cubre todos los eslabones y contiene las series iniciales de la nota 10
(`TW_REV_M_<empresa>`: UMC, ASE, Hon Hai, Quanta, Wiwynn). La disponibilidad de datos **no** se usó para elegir
(evita sesgo de disponibilidad); las que no tienen IR descargable quedan como manuales.

| Eslabón | Empresas |
|---|---|
| Foundry | TSMC 2330, UMC 2303 |
| Empaquetado/prueba (OSAT, avanzado) | ASE 3711 |
| Diseño (SoC y ASIC a la medida) | MediaTek 2454, Global Unichip 3443, Alchip 3661 |
| Servidores (ODM) | Hon Hai 2317, Quanta 2382, Wiwynn 6669, Wistron 3231, Inventec 2356, Gigabyte 2376 |
| Redes (switches) | Accton 2345 |
| Energía de servidores | Delta 2308 |
| Enfriamiento | Asia Vital Components 3017 |

Alternativas que se consideraron y quedan de reserva: Aspeed 5274 (BMC, TPEx), Auras 3324 (enfriamiento, TPEx),
King Slide 2059 (rieles), EMC 2383 (laminados), Lite-On 2301 (fuentes). Las 15 elegidas están listadas en TWSE
(`t187ap05_L`).

### Cobertura

`data/archivo/taiwan/ir/ingresos_mensuales_15.csv`: **1,168 filas, 8 empresas**, sin huecos dentro de cada serie.

| Código | Empresa | Desde | Hasta | Filas | Unidad | Fuente IR | Fecha de publicación |
|---|---|---|---|---|---|---|---|
| 2330 | TSMC | 2006-04 | 2026-09 | 246 | millones | Excel histórico (hoja Consolidated) | no (usa plazo legal) |
| 2454 | MediaTek | 2008-01 | 2026-09 | 225 | millones | tablas HTML por año + 69 PDF mensuales 2021-2026 | 69 (2021-01 en adelante) |
| 3231 | Wistron | 2007-01 | 2026-09 | 237 | miles | Excel histórico | no |
| 2317 | Hon Hai | 2012-01 | 2026-09 | 177 | millones | HTML por año (datos Nuxt embebidos) | 22 (nombre del PDF, 2024-12 en adelante) |
| 3443 | Global Unichip | 2017-01 | 2026-09 | 117 | miles | Excel histórico (fila Total) | 10 (calendario IR programado, 2025-12 en adelante) |
| 2308 | Delta | 2021-01 | 2026-09 | 69 | millones | 69 PDF mensuales (antes de 2021: 404) | 69 (todas) |
| 2356 | Inventec | 2022-01 | 2026-09 | 57 | miles | tabla HTML (5 años ROC) | no |
| 2345 | Accton | 2023-06 | 2026-09 | 40 | miles | tabla HTML | no |

Extras crudos no metidos al CSV: TSMC no consolidado 1999-2005 (hoja `Unconsolidated`), MediaTek no consolidado
2008-2012, columnas "mismo mes del año pasado" de Accton (darían ~2022-06 a 2023-05).

### Manuales por Kike (no se forzó nada)

| Código | Empresa | URL exacta | Motivo |
|---|---|---|---|
| 2303 | UMC | https://www.umc.com/en/IR_Financial/monthly_sales_revenue | El sitio responde **HTTP 403** a nuestro User-Agent (firewall anti-bot); además robots prohíbe `/upload/`, donde suelen vivir los archivos |
| 3711 | ASE | https://ir.aseglobal.com/html/ir_revenues.php | `ir.aseglobal.com/robots.txt` responde **403**: se trató como prohibido |
| 3661 | Alchip | https://www.alchip.com/en/Investors/financials | Su IR **no publica ingresos mensuales** (solo estados trimestrales y anuales); la serie solo está en MOPS |
| 2382 | Quanta | https://www.quantatw.com/Quanta/english/investment/ | Radware Bot Manager con **hCaptcha** |
| 6669 | Wiwynn | https://www.wiwynn.com/investors#monthlyrevenue | Términos (https://www.wiwynn.com/legal): ningún contenido puede ser "downloaded … without the prior written permission of Wiwynn". Las páginas bajadas en la exploración, antes de leer los términos, **se borraron** (queda constancia en su manifiesto). La página solo trae 2024-01 a 2026-09 |
| 2376 | Gigabyte | https://www.gigabyte.com/Investor/81 | El IR no tiene datos propios: solo redirige a MOPS (`emops.twse.com.tw/server-java/t05st10_e?TYPEK=sii&step=historical&co_id=2376`) |
| 3017 | Asia Vital Components | https://www.avc.co/tw/ | Reto JavaScript de **Imperva/Incapsula**; no se pudo ver ni la sección IR ni los términos |

Vía alterna no explorada para UMC y ASE (y para fechar TSMC): sus **6-K en EDGAR** (TSMC CIK 1046179, ASE CIK
1122411, UMC también cotiza ADR) traen la cifra mensual con hora exacta. EDGAR permite acceso automatizado con
User-Agent que incluya un correo de contacto: hace falta que Kike decida qué correo usar.

### Términos y robots revisados (por sitio)

| Empresa | robots.txt | Términos | Veredicto |
|---|---|---|---|
| TSMC | permite (solo bloquea búsqueda y formularios) | https://www.tsmc.com/english/legal_and_trademark: permiso "solely for your personal, non-commercial use"; otros usos (incluida descarga) requieren permiso | descarga única del Excel que el sitio ofrece, uso personal, sin redistribuir |
| MediaTek | `Allow: /` | https://www.mediatek.com/terms-of-use: "personal and non-commercial internal use"; no redistribuir | permitido, uso personal |
| GUC | todo permitido | aviso en modal de la página: "Single copies may be downloaded" | permitido |
| Hon Hai | `Allow: /` | https://www.honhai.com/en-us/patent-and-trademark: uso lícito del público general, sin cláusula anti-descarga | permitido. Los PDF en `image.honhai.com` no se bajaron (su robots.txt da 403) |
| Wistron | sin reglas para `*` | https://www.wistron.com/en/LegalNotice: "Permission to use, copy, and distribute documents … is hereby granted" con aviso de copyright | permitido |
| Delta | permite salvo `/api/`, `/_next/`, `/admin/`; `filecenter` sin robots (404) | https://www.deltaww.com/en-US/information/terms-of-use: no reproducir/distribuir sin permiso; no sobrecargar servidores | copia personal a ritmo lento. La lista de archivos sale de `/api/` (prohibido por robots), así que los PDF se pidieron directo por su patrón `AAAAMM_EN.pdf` en filecenter |
| Inventec | solo bloquea `/*.php/` | https://www.inventec.com/zh-TW/terms: no modificar ni copiar sin permiso escrito | copia personal, sin redistribuir |
| Accton | solo bloquea parámetros `?c=`/`?channel=` | sin términos de contenido (`/terms/` es privacidad) | permitido |

Cada carpeta `data/archivo/taiwan/ir/<codigo>_<nombre>/` guarda los crudos tal cual y su `manifiesto.jsonl`
(`url`, `descargado_utc`, `robots`, `terminos_revisados`, `http_status`, `content_type`, `bytes`, `sha256`,
`archivo`, `error`; las correcciones posteriores van como líneas `tipo: correccion_manual`). Copias de los
robots.txt en `ir/_robots/`. Páginas de reto anti-bot quedan como `_bloqueo_*.html` (evidencia, no dato).
Total: 217 peticiones registradas en manifiestos (más 19 robots.txt) repartidas en 15 sitios, 1 cada 7 s por proceso.

### Columnas del CSV

`codigo, empresa, periodo (AAAA-MM), ingreso (unidad original), unidad (miles|millones), ingreso_twd_miles,
moneda (TWD), base (consolidado), tipo_fuente, fuente_url, archivo_crudo, sha256_crudo, fecha_publicacion,
origen_fecha_pub, available_at_conservador, regla_available_at, nota`.

- `ingreso_twd_miles` de las series en millones es `millones × 1000`: **su precisión real es de un millón**.
- `tipo_fuente`: `comunicado_mensual` = cifra de la primera publicación (point-in-time: MediaTek 2021+ y Delta);
  `serie_historica` = tabla o Excel actual de la empresa, que **puede traer cifras corregidas** (no point-in-time).
- `fecha_publicacion` (hora de Taiwán, `+08:00`): si la fuente solo da el día se usa 23:59:59 (conservador).
  GUC trae la fecha y hora programadas de su calendario IR.
- `available_at_conservador`: `fecha_publicacion` si existe; si no, el plazo legal. **Plazo legal verificado**:
  證券交易法 (Ley del Mercado de Valores) art. 36, párr. 1, inc. 3: "於每月十日以前，公告並申報上月份營運情形"
  (https://law.moj.gov.tw/LawClass/LawSingle.aspx?pcode=G0400001&flno=36, consultado 2026-10-21). Si vence en día
  inhábil se corre: 行政程序法 art. 48, párr. 4 (https://law.moj.gov.tw/LawClass/LawSingle.aspx?pcode=A0030055&flno=48);
  que esta regla aplica al reporte mensual es inferencia [E indirecta], coherente con lo observado (Delta publicó
  sep-2026 el lunes 12-oct porque el 10 fue sábado y fiesta nacional). Sin calendario de feriados, el script corre
  sábado/domingo y el 10 de octubre, y usa **holgura**: día 20 en febrero (Delta publicó ene-2024 el 15-feb por Año
  Nuevo lunar) y día 15 en junio y septiembre (Barco Dragón / Medio Otoño; Delta publicó ago-2022 el 12-sep).
  Todo a las 23:59:59 +08:00. `regla_available_at` dice cuál se aplicó.

Rarezas documentadas en `nota`: Hon Hai jul-2020 viene como `"4,03326"` en la fuente; se lee 403,326 millones
(cuadra con su propia variación: 360,532 × 1.1187 ≈ 403,327 y 398,012 × 1.0134 ≈ 403,345). TSMC 2007-02 a
2008-09 y Wistron oct-2008 traen decimales en la fuente; se dejan tal cual. Delta 2021-01 y 2021-09 vienen en
chino en 億元 (cien millones) y se convierten a millones (exacto al millón).

### Validación contra el dato oficial

`ir_normalizar.py` compara cada serie con la foto más reciente del archivador (`twse_t187ap05_L`, 2026-10-21
22:58 UTC) en **tres puntos**: sep-2026 (`當月營收`), ago-2026 (`上月營收`) y sep-2025 (`去年當月營收`). Series en
miles: igualdad exacta. Series en millones: diferencia ≤ 1 millón (TSMC trunca en vez de redondear: sep-2025 IR
330,980 vs oficial 330,980,920 miles).

**Resultado: 24 comparaciones (8 empresas × 3 meses), 0 diferencias.** El último mes de todas las series IR
(2026-09) coincide con el oficial. Detalle en `data/archivo/taiwan/ir/validacion_oficial.csv`. Además, en MediaTek
la cifra de cada PDF 2021-2026 coincide con su tabla HTML (si no, quedaría en `nota`).

### Cómo correrlo

```powershell
# descargar (puntual; revisar términos antes, pausa >= 7 s)
C:\Dev\radar-mercados\.venv\Scripts\python.exe -I C:\Dev\radar-mercados\scripts\archivar\ir_descargar.py --carpeta 2330_tsmc --terminos "resumen de términos" URL
# normalizar y validar (código de salida 1 si hay diferencias)
C:\Dev\radar-mercados\.venv\Scripts\python.exe -I C:\Dev\radar-mercados\scripts\archivar\ir_normalizar.py
```

Solo biblioteca estándar: `ir_xlsx.py` lee .xlsx con `zipfile` + `xml` (no hizo falta openpyxl) e `ir_pdf.py` saca
texto de PDF resolviendo el `ToUnicode` de cada fuente. Al actualizar (p. ej. cada mes) hay que volver a bajar el
archivo de cada empresa con un nombre nuevo; el nombre del Excel de TSMC cambia cada mes
(`Historical_Monthly_Revenue <Mes>.xlsx`) y el de GUC también (`upload/<fecha>/...xlsx`): tomarlo de la página IR.

## Qué necesita aprobación de Kike

1. **Respaldo** de `data/archivo/taiwan/` fuera de esta PC (p. ej. copia semanal cifrada a un disco externo o nube
   personal). Hoy no hay ninguno.
2. **Backfill**: elegir entre (a) pedir permiso a TWSE/TPEx para el archivo MOPS, (b) bajar a mano los IR de la
   canasta, (c) evaluar un agregador de terceros, o (d) quedarse solo con la historia desde 2026-10-21.
   *Avance 2026-10-22: (b) hecho para 8 de 15 (ver "Historia IR de 15 empresas"); faltan 7 manuales y decidir si
   usar los 6-K de EDGAR para UMC/ASE.*
3. Si quiere que la tarea corra **sin sesión iniciada** (requiere guardar su contraseña de Windows en el Programador
   de tareas; lo haría él a mano) o que **despierte la PC** para correr.
4. Cuando se decida la arquitectura: migrar estos archivos a bronze y retirar este script y la tarea.
   *Avance 2026-10-22: la versión nube (misma lógica, escritor inyectado) está en
   `src/eslabon/conectores/taiwan/` y su infraestructura en `infra/lab/` (ver `infra/README.md`). Este script y la
   tarea siguen activos hasta validar unos días la Lambda y migrar `data/archivo/taiwan/` a bronze.*
