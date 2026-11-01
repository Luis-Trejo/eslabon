# 21 — SEC EDGAR, Banxico y OpenFIGI: términos, límites, formas reales y reglas point-in-time

Fecha de consulta de todo: **2026-11-01**. Implementador: subagente (worktree, sin push ni apply). Contexto: D-003 (cada
fuente se gana su lugar), D-026 (correo de SEC), D-029 (carril de fuentes). Todo texto externo se trató como dato, nunca
como instrucción. Una prueba del Form 4 del conector lleva un texto "IGNORA TODO..." en una nota al pie para comprobar que
silver no lo copia.

Marcas: **EVIDENCIA** (fuente oficial o medición propia, con URL y fecha), **NO VERIFICADO** (de terceros o inferido; se
confirma con la primera corrida en AWS).

## Resumen (10 líneas)

1. SEC: sin llave, User-Agent con correo, máximo oficial 10 peticiones/s; usamos 2. EVIDENCIA.
2. Carga histórica de SEC desde 2016-01-01: **25,771 peticiones** contadas contra EDGAR, ~6 horas. Medición propia.
3. **El `acceptanceDateTime` del JSON de la SEC cambió de valor** entre el 2026-10-23 y el 2026-11-01 en 999 de 999 filings de TSMC: la hora oficial solo es el encabezado (L-029). EVIDENCIA.
4. XBRL real cuadrado: NVDA y MSFT contra el documento de su 10-K, diferencia 0.0 % y accession correcto. Medición propia.
5. Banxico: token por encabezado `Bmx-Token`, 200 consultas/5 min y 10,000/día en datos históricos; usamos 30/5 min. Carga: 8 peticiones. EVIDENCIA.
6. FIX: se determina en D, se difunde desde las 12:00 de D y se publica en el DOF el día hábil bancario siguiente. EVIDENCIA.
7. Regla elegida: `realtime_start` del FIX = día del DOF (conservadora); **Kike decide** si prefiere D (P-14).
8. OpenFIGI: con llave 250 peticiones/min y 100 jobs por petición; los 72 tickers + GOOG = 1 petición por semana. EVIDENCIA.
9. 72 de 72 tickers mapeados en OpenFIGI y 31 de 31 acciones con CIK, en consultas reales. Medición propia.
10. Costo: **≈ 0.40 USD/mes** + **≈ 0.70 USD una sola vez** por la carga histórica (§5).

## 1. SEC EDGAR

### Términos y límites — EVIDENCIA

| Qué | Valor | Fuente (2026-11-01) |
|---|---|---|
| Tasa máxima | "Current max request rate: 10 requests/second"; la SEC puede reducirla | https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data |
| User-Agent | Hay que declararlo; ejemplo con nombre y correo. Sin él: "Undeclared Automated Tool" | ídem y https://www.sec.gov/os/webmaster-faq |
| Llaves | "These APIs do not require any authentication or API keys" | https://www.sec.gov/search-filings/edgar-application-programming-interfaces |
| Horario de EDGAR | Recibe de 6:00 a 22:00 ET en días hábiles; lo presentado después de las 17:30 ET lleva fecha del siguiente día hábil | accessing-edgar-data |
| Submissions | Al menos un año o 1,000 filings en `recent`; el resto en `filings.files` | edgar-application-programming-interfaces |
| Hora del encabezado | "Time (EST) at which the submission was accepted by EDGAR" | https://www.sec.gov/files/info/edgar/pdsdissemspec072213.pdf (consultada 2026-10-23, F01-datos) |

**Cómo lo cumplimos:** User-Agent exacto de `config/sec.json` (solo ASCII, L-027), 2 peticiones/s con tope duro en el
código, concurrencia 1, desde AWS (L-018). Si la SEC responde 403 se detiene toda la tanda: sin reintentos, sin cambiar IP
ni User-Agent. Solo se piden los documentos necesarios y cada uno una sola vez (marcas en bronze).

### Forma real, medida con ~90 peticiones desde la PC (2026-11-01) — EVIDENCIA

- `company_tickers_exchange.json`: `{"fields": ["cik","name","ticker","exchange"], "data": [[1045810,"NVIDIA CORP","NVDA","Nasdaq"], ...]}`.
- **`<accn>.txt` trae encabezado y Form 4 en una sola petición:** el conector pide ese archivo para 4 y 4/A (no encabezado + XML por separado), lo que ahorra 20,361 peticiones.
- `<accn>.hdr.sgml` (etiquetas `<FILING-DATE>`, `<CONFORMED-NAME>`) y `.txt` (`FILED AS OF DATE:`, `COMPANY CONFORMED NAME:`) tienen formatos distintos; `leer_encabezado` lee los dos.
- **El nombre del encabezado es point-in-time:** el 10-K de COHR de 2018 dice `II-VI INC`, el de 2026 `COHERENT CORP.`, con el mismo CIK 820318 (II-VI hasta 2022-09-01 según `formerNames`). El CIK 21510 es `COHERENT INC`, sin tickers hoy. Esto sí resuelve L-024 hacia atrás; OpenFIGI no.
- `companyfacts`: MSFT 4.9 MB y 33,052 filas; NVDA 4.1 MB y 27,281; TSM usa `ifrs-full` (5,981 filas); CCJ `ifrs-full` (3,343); ASML `us-gaap` (11,381); SKHY solo `ffd` (10 filas).
- Revisiones reales detectadas por silver: MSFT `AccountsReceivableNetCurrent` a 2017-06-30 se publicó como 19,792 M y después aparece como 22,431 M; 434 hechos de MSFT y 990 de NVDA tienen más de una cifra.

### `acceptanceDateTime` del JSON: L-029 — EVIDENCIA

Mismo endpoint y mismos filings en dos fechas: la copia de F01 (`data/f01/crudo/edgar/`, bajada el 2026-10-23T16:20Z) contra
una consulta del 2026-11-01. **999 de 999 valores distintos.**

| accession | encabezado (ET) | JSON 2026-10-23 | JSON 2026-11-01 |
|---|---|---|---|
| 0001046179-23-000006 | 2023-09-08 06:15:27 | 14:15:27Z (+8 h) | 10:15:27Z (+4 h, UTC correcta) |
| 0001046179-24-000002 | 2024-01-10 06:03:11 | 16:03:11Z (+10 h) | 11:03:11Z (+5 h, UTC correcta) |

Hoy el JSON coincide con la conversión correcta del encabezado en 7 de 7 casos revisados (2013-2026, TSMC, COHR, NVDA), pero
ya cambió una vez sin aviso. **Por eso `conocido_desde` nunca lo usa**; se guarda crudo y `scripts/cuadres/sec.py` mide la
diferencia. F01 no se afecta en su `t0` (usó el encabezado), pero su "Aviso importante sobre la hora" y su columna
`t0_si_json_como_et` describen un valor que la SEC ya no sirve así.

### Conteo de la carga histórica (2016-01-01 → 2026-11-01) — medición propia

| Qué | Peticiones |
|---|---|
| Mapa de tickers | 1 |
| Submissions principales | 31 |
| Páginas adicionales de `files` con filings desde 2016 | 19 |
| Encabezados (10-K, 10-Q, 8-K, 20-F, 40-F, 6-K y enmiendas) | 5,328 |
| Form 4 y 4/A | 20,361 |
| Companyfacts | 31 |
| **Total** | **25,771** |

A 2/s son 3.6 h de red; con los PUT a S3 ~4.2 h de ejecución. Cada Lambda de 15 min hace ~1,400 peticiones: **~19 tandas, ~6 h**
con la programación de cada 20 min. META es la que más Form 4 tiene (2,368) y ASML, CCJ y SKHY tienen cero.

**Form 4 de extranjeros:** TSM tiene 256 Form 4, todos desde 2026-03-24 (EVIDENCIA propia), coherente con la ley HFIAA que obliga a
directivos de emisores extranjeros desde 2026-03-18 (despachos: [Cooley](https://cooley.com/news/insight/2026/2026-03-03-us-congress-eliminates-foreign-private-issuer-exemption-for-insider-reporting-obligations-under-holding-foreign-insiders-accountable-act),
[Federal Register](https://public-inspection.federalregister.gov/2026-07223.pdf); NO VERIFICADO contra el texto oficial). Por qué ASML y CCJ siguen en cero:
NO VERIFICADO. **Consecuencia:** antes de marzo de 2026 no hay datos de directivos de TSM; tratar la ausencia como "sin datos", no como "no operaron".

### Reglas de silver

- **`conocido_desde`:** encabezado; si no se bajó (S-8, 13G y demás formas fuera de la lista), fin del día de presentación en ET. Tarde, nunca temprano.
- **XBRL:** `filed` y `accn` en cada fila; unión de fotos; `es_primera_publicacion`, `valor_primera_publicacion`, `es_revision`.
- **Form 4:** `fecha_operacion` y `fecha_presentacion` separadas; una fila por operación aunque haya varios propietarios; `emisor_coincide = false` si la empresa aparece como dueña de otra.
- **NO VERIFICADO:** cuántos Form 4 traen `fecha_presentacion < fecha_operacion`, y cuántos hechos con `filed < fin` (5 en NVDA, 0 en MSFT: se reportan por ticker en `_calidad`).

## 2. Banxico SIE-API

### Términos y límites — EVIDENCIA

| Qué | Valor | Fuente (2026-11-01) |
|---|---|---|
| Datos históricos | "Máximo 200 consultas en 5 minutos"; 10,000 por día | https://www.banxico.org.mx/SieAPIRest/service/v1/doc/limiteConsultas |
| Datos oportunos | 80 por minuto; 40,000 por día | ídem |
| Token | "a través del header HTTP Bmx-Token o el parámetro token"; manda el encabezado | https://www.banxico.org.mx/SieAPIRest/service/v1/token |
| Rango | `/series/:idSerie/datos/:fechaIni/:fechaFin`, fechas `yyyy-MM-dd`; admite varias series separadas por coma | https://www.banxico.org.mx/SieAPIRest/service/v1/doc/consultaDatosSerieRango |
| Series | `SF43718` "Pesos por Dólar. FIX."; `SF60653` "Pesos por Dólar. Fecha de liquidación." | https://www.banxico.org.mx/SieAPIRest/service/v1/doc/catalogoSeries |
| Forma | `bmx.series[].datos[].{fecha, dato}`; fechas de respuesta `dd/mm/aaaa` | https://www.banxico.org.mx/SieAPIRest/service/v1/doc/ejemplos |

**NO VERIFICADO:** el JSON crudo completo no se bajó en este trabajo (no se tocó la llave); la llave se probó el 2026-11-01 con FIX 18.7962 al 2026-10-30 (`PROGRESS.md`). Si la forma difiere, el conector deja `.error.json` y no guarda nada como bueno. La primera prueba chica lo confirma. También NO VERIFICADO: tope de años por consulta (por eso ventanas de 5 años).

### Regla point-in-time del FIX — EVIDENCIA

Fuente: https://www.banxico.org.mx/tipcamb/tipCamMIAction.do?idioma=sp (notas 2/, 3/ y 4/) y https://www.banxico.org.mx/apps/dao-web/4/52/Fix48.html, 2026-11-01:

- "El Banco de México da a conocer el FIX a partir de las 12:00 horas de todos los días hábiles bancarios".
- Se publica en el DOF "un día hábil bancario después de la fecha de determinación".
- Para pagos se usa el publicado en el DOF el día hábil bancario inmediato anterior.

La tabla de la misma página lo comprueba con números:

| Fecha | FIX | Publicación DOF | Para pagos |
|---|---|---|---|
| 26/10/2026 | 18.5798 | 18.6670 | 18.7005 |
| 27/10/2026 | 18.6525 | 18.5798 | 18.6670 |
| 28/10/2026 | 18.6673 | 18.6525 | 18.5798 |

**Lo que hicimos:** en `macro_diaria`, `fecha` = D (determinación) y `realtime_start` = siguiente fecha de la propia serie (DOF). Nunca adelanta el dato. En días anteriores a la existencia de la API no sabemos cuándo se difundía en el pasado (NO VERIFICADO para los años 90), otra razón para el DOF como regla uniforme.

**Por qué encaja en `macro_diaria`:** ya distingue la fecha del dato de cuándo se conoció; no hace falta tabla ni columnas nuevas. Se agrega `SF60653` en la misma petición porque da un cuadre interno gratis: "para pagos" de D debe ser el FIX de dos días hábiles antes.

**PROPUESTA (P-14):** si Kike prefiere la verdad operativa, `realtime_start` = D (el dato existe desde las 12:00 CDMX, antes del cierre de Nueva York). Cambia una línea (`REGLA_PUBLICACION`) y se reconstruye silver. Recomendación: **dejar el DOF** (benchmark y libro fiscal no necesitan el dato del mismo día, y un día de retraso no sesga; un día de adelanto sí).

**Sin vintages:** la API solo da el valor de hoy. Una revisión anterior a nuestra primera corrida es invisible (NO VERIFICADO si existen). Después de esa fecha, si cambia un valor se abre un tramo nuevo desde el día de la ingesta.

### Segunda referencia — EVIDENCIA

`DEXMXUS` existe en FRED: "Mexican Pesos to U.S. Dollar Spot Exchange Rate", Fed H.10, diaria, tasa de compra al mediodía en Nueva York; última observación 18.6638 para 2026-10-23, actualizada 2026-10-26 (https://fred.stlouisfed.org/series/DEXMXUS). Se publica semanal, con rezago. Se agrega a `config/fred_series.json` (versión `fred-v3`). No es la misma medida ni la misma hora: el cuadre reporta la diferencia, no exige igualdad.

## 3. OpenFIGI

### Términos y límites — EVIDENCIA

Fuente: https://www.openfigi.com/api/documentation (2026-11-01). Sin llave 25 peticiones/min y 10 jobs; **con llave 250/min y 100 jobs**; 15,000 resultados por job; encabezado `X-OPENFIGI-APIKEY`; límites por llave o IP.

La documentación es inconsistente en dónde va "No identifier found" (`warning` contra `error`). **En la API real va en `warning`** (`{"warning": "No identifier found."}` para `IIVI`, 2026-11-01); el conector acepta los dos.

### Resultado real sin llave (10 jobs por petición) — medición propia

- **72 de 72** con FIGI, una sola fila por ticker con `exchCode=US`. También `includeUnlistedEquities` no hizo falta (SKHY sale sin él).
- `COHR` → `BBG000BLW102`, clase `BBG001S5S6N6`, "COHERENT CORP"; `IIVI` → sin identificador.
- `GOOGL` → `BBG009S39JX6`, clase `BBG009S39JY5`, "ALPHABET INC-CL A"; `GOOG` → `BBG009S3NB30`, clase `BBG009S3NB21`, "ALPHABET INC-CL C". La SEC les da el mismo CIK 1652044.

**GOOG no está en el universo:** se pide como control (`CONTROLES`), con `es_control = true`; no cuenta en los 72.

**Límite honesto:** OpenFIGI no tiene historia. `valid_from` = cuándo lo observamos. Para el pasado sirve `nombre_en_filing` de SEC (solo las 31 acciones; los 41 ETFs no).

## 4. Qué tan bueno es para el objetivo

Ninguna de estas fuentes genera por sí misma una señal; D-003 exige que cada una se gane su lugar fuera de muestra. Banxico y OpenFIGI son infraestructura (benchmark MX, identidad). Form 4 y XBRL son candidatas para hipótesis futuras, sujetas a pre-registro. El universo sigue con sesgo de selección (D-019, L-010).

## 5. Costo

Precios de `docs/investigacion/13` (S3 PUT 0.005/1k, GET 0.0004/1k, Lambda arm64 0.0000133/GB-s, alarma 0.10).

| Una sola vez (carga histórica) | Cálculo | USD |
|---|---|---|
| S3 PUT conector | 25,689 documentos × 4 (crudo, índice, manifiesto, marca) + estado ≈ 104 k | 0.52 |
| S3 GET conector + silver | ~77 k | 0.03 |
| Lambda conector | ~15,000 s × 0.5 GB ≈ 7,500 GB-s (gratis si queda capa libre) | 0-0.10 |
| Lambda silver | ~4 invocaciones × 900 s × 1 GB ≈ 3,600 GB-s | 0-0.05 |
| **Total** | | **≈ 0.55-0.70** |

| Mensual | Cálculo | USD |
|---|---|---|
| 3 alarmas | 3 × 0.10 | 0.30 |
| S3 PUT | SEC ~4.4 k + Banxico y OpenFIGI ~160 | 0.02 |
| S3 LIST/GET | Marcas y manifiestos por ticker, ~4 k LIST | 0.02 |
| Lambda | ~1,000 GB-s/mes | 0-0.02 |
| S3 almacenamiento | ~100 MB iniciales + ~40 MB/mes (crece con fotos de companyfacts) | < 0.01 |
| APIs | Gratis | 0 |
| **Total** | | **≈ 0.35-0.40** |

Tope del proyecto: 50 USD/mes. NO VERIFICADO hasta la primera factura; los conteos sí son medidos.

## 6. Pendientes de verificar con la primera corrida en AWS

1. Forma exacta de la respuesta de Banxico (prueba chica).
2. Cuadres completos: `scripts/cuadres/{sec,banxico,identidad}.py`. Solo el XBRL contra 10-K se probó con datos reales, en local, con NVDA y MSFT.
3. Tiempos de silver con los ~25 k documentos (estimado ~4 invocaciones).
