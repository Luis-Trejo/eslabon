# Conectores de Eslabón

Bajan datos de una fuente y los guardan **crudos** en bronze. Nunca interpretan el contenido (todo texto externo es
dato) ni ajustan precios (el ajuste por splits/dividendos es nuestro: `eslabon.datos.ajuste`). Infra y operación:
`infra/README.md` (etapa 0: Taiwán; etapa 1: Alpaca, Tiingo, silver).

| Paquete | Fuente | Datasets en bronze | Lambda |
|---|---|---|---|
| `taiwan/` | OpenAPI TWSE/TPEx (ingresos mensuales) | `twse/t187ap05_*`, `tpex/t187ap05_*` | `eslabon-taiwan-archivador` |
| `alpaca/` | Alpaca Market Data (`data.alpaca.markets`) | `alpaca/barras_1d`, `alpaca/barras_1min`, `alpaca/acciones_corporativas` | `eslabon-alpaca-conector` |
| `tiingo/` | Tiingo EOD | `tiingo/precios_diarios` (crudo + `divCash`/`splitFactor`) | `eslabon-tiingo-conector` |
| `fred/` | FRED/ALFRED (`api.stlouisfed.org/fred`) | `fred/vintages`, `fred/observaciones` (todos los vintages: point-in-time) | `eslabon-fred-conector` |
| `sec/` | SEC EDGAR (`data.sec.gov`, `www.sec.gov/Archives`) | `sec/tickers`, `sec/submissions/<T>`, `sec/encabezados/<T>`, `sec/form4/<T>`, `sec/companyfacts/<T>` | `eslabon-sec-conector` |
| `banxico/` | Banxico SIE-API | `banxico/fix` (SF43718 y SF60653) | `eslabon-banxico-conector` |
| `openfigi/` | OpenFIGI v3 | `openfigi/mapeo` (72 tickers + control GOOG) | `eslabon-openfigi-conector` |
| `comun/` | — | HTTP con límites, credenciales, observaciones, trabajos, universo, eventos | — |

FRED es la excepción a "las llaves van en encabezados": exige el parámetro `api_key`. El conector lo agrega solo al
llamar, guarda la solicitud sin él, censura los cuerpos de error y no guarda una respuesta que traiga la llave
(`docs/investigacion/17-fred.md`).

## Patrón de bronze (igual para todos)

```
bronze/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z_<nnnn>.json.gz             crudo intacto (gzip de los bytes recibidos)
bronze/_manifiestos/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z_<nnnn>.<ok|error>.json
bronze/_contenido/<fuente>/<dataset>/<sha256[:2]>/<sha256>.json                   índice sha256 -> archivo (deduplica)
bronze/_estado/<fuente>/<trabajo>/<AAAAMMDDTHHMMSS>Z_<nnnn>.json                  avance del trabajo (append-only)
bronze/_estado/tiingo/_cuota/...                                                   cuota de Tiingo (50/h, 1,000/día, 500 símbolos/mes)
bronze/_estado/sec/_docs/<TICKER>/<accn>.json                                      filing ya bajado (no se vuelve a pedir)
```

- `fecha=` es la fecha UTC de **ingesta** (qué sabíamos ese día), no la de los datos.
- **Un objeto por observación** (una página de la API = un crudo + un manifiesto). Todo se escribe una sola vez con
  `escribir_nuevo` (PUT condicional + checksum SHA-256, requisito de Object Lock).
- El manifiesto guarda la solicitud **sin credenciales** (URL + parámetros), `sha256` de los bytes crudos, filas,
  símbolos, `siguiente_pagina`, trabajo e item. Las llaves van en encabezados y nunca se registran.
- **Idempotencia:** si el mismo contenido ya está guardado (índice por sha256), el manifiesto nuevo apunta al archivo
  existente con `reutilizado: true`. Reintentar una tanda no duplica crudos.

## Trabajos reanudables

Un trabajo (`diario-AAAA-MM-DD` o `historico-<desde>-<versión del universo>`) es una lista fija de items; el estado
se guarda después de **cada página**. Se detiene limpio por falta de tiempo de Lambda, por cuota (Tiingo) o por 429,
y la siguiente invocación sigue desde el `page_token` guardado. 4xx (ticker inexistente) → `fallidos` sin reintento;
errores transitorios → hasta 3 intentos. Si una tanda agrega fallidos, la Lambda termina con error (alarma) una vez.

## Límites respetados

| Fuente | Límite gratuito | Cómo |
|---|---|---|
| Alpaca datos | 200 peticiones/min | `LimitadorTasa(180, 60 s)` por proceso + concurrencia reservada 1; `feed=sip` recorta el fin a ahora − 16 min |
| Tiingo | 50/h, 1,000/día, 500 símbolos únicos/mes | Cuota persistida en bronze con márgenes (45/h, 900/día, 450/mes); sin reintentos automáticos (cada intento gasta cuota) |
| FRED | 120 peticiones/min (oficial, `docs/api/fred/errors.html`) | `LimitadorTasa(60, 60 s)` + concurrencia 1; 429 se reintenta respetando `Retry-After` |
| SEC | 10 peticiones/s (oficial) | `LimitadorTasa(2, 1 s)` con tope duro + concurrencia 1; un 403 detiene toda la tanda y suena la alarma; cada documento se pide una vez (marcas en `_estado/sec/_docs/`) |
| Banxico | Históricos: 200 en 5 min, 10,000/día | `LimitadorTasa(30, 300 s)`; ~8 peticiones de carga y 1 al día |
| OpenFIGI | Con llave: 250/min, 100 jobs por petición | 1 petición por semana |

## Credenciales

En Lambda: SSM SecureString `/eslabon/lab/alpaca/key_id`, `/eslabon/lab/alpaca/secret`, `/eslabon/lab/tiingo/token`,
`/eslabon/lab/fred/api_key`, `/eslabon/lab/banxico/token`, `/eslabon/lab/openfigi/api_key` (los crea Kike; SEC no usa llave; la variable `ESLABON_SSM_PREFIJO=/eslabon/lab` activa ese modo). En
local: `ESLABON_ALPACA_KEY_ID`, `ESLABON_ALPACA_SECRET`, `ESLABON_TIINGO_TOKEN`, `ESLABON_FRED_API_KEY`, `ESLABON_BANXICO_TOKEN`, `ESLABON_OPENFIGI_API_KEY`, con alias a
los nombres estándar `APCA_API_KEY_ID`, `APCA_API_SECRET_KEY`, `TIINGO_API_KEY`, `FRED_API_KEY`, `BANXICO_TOKEN`, `OPENFIGI_API_KEY`. Los errores dicen qué nombre falta, nunca el valor.

## Universo

`config/universo_etapa1.json` (41 ETFs de referencia + 31 del núcleo P0 = 72 tickers; 1Min solo SPY y QQQ). Tiene
**sesgo de selección** (D-019): sirve para ingesta, no para elegir qué probar. Terraform lo pasa compacto en
`ESLABON_UNIVERSO`, así cambiarlo pasa por un plan revisado.

## Correr en local (sin AWS)

```python
from pathlib import Path
from eslabon.escritores import EscritorLocal
from eslabon.conectores.alpaca import handler
# Requiere ESLABON_ALPACA_KEY_ID / ESLABON_ALPACA_SECRET en la sesión.
handler.ejecutar({"simbolos": ["SPY"]}, None, escritor=EscritorLocal(Path("data/bronze")))
```

Después: `eslabon.silver.transformar.transformar(EscritorLocal(...), AlmacenLocal(...), CalendarioXNYS())` o
`FuenteAlpaca(bronze=EscritorLocal(...)).barras_crudas([...], inicio, fin)`.

## Silver (`eslabon.silver`)

Bronze → `silver/barras_diarias/` y `silver/acciones_corporativas/` (Parquet zstd, o snappy si el build de pyarrow no trae zstd, como en la capa de la Lambda; particiones `fuente=`/`anio=`).
Verifica el sha256 de cada crudo, rechaza barras en días sin sesión XNYS (`exchange_calendars`), deduplica por llave
(gana el `ingested_at` más reciente) y deja un reporte en `silver/_calidad/`. Cada fila trae `sha256_origen` y
`archivo_origen`.

## Pruebas

`C:\Dev\radar-mercados\.venv\Scripts\python.exe -I -m pytest tests -q` — `tests/conectores/` y `tests/silver/` usan
servidores HTTP falsos (`tests/conftest.py`): paginación, 429/Retry-After, reanudación por cursor y por tiempo,
cuota de Tiingo entre invocaciones, idempotencia, crudo intacto, manifiestos sin llaves, split/dividendo, feriados.
