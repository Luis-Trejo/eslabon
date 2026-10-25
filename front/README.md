# Eslabón · centro de mando (front)

Centro de mando **local** de Eslabón: vistas de trading de **solo lectura** para que Kike aprenda viendo, con el Aula
(F13) explicando cada vista y la Bitácora (F14) guardando lo que él observa. Paper primero, **sin dinero real**.

> **Precios REALES al cierre diario; lo demás, SIMULADO.** Con la exportación de `scripts/front/exportar.py`, el
> universo (72 tickers de la etapa 1), las velas, el mapa de calor, la vigilancia, la ficha, la correlación entre capas
> y la macro son **reales, en USD, al cierre del día de corte** (no tiempo real). Señales, posiciones, riesgo, kill
> switch, laboratorio, grafo, eventos, conocimiento y operación siguen **simulados**. Cada panel lleva su etiqueta
> (`✓ real` / `◆ SIMULADO`) y el banner lo resume. Sin exportación, todo cae al simulado (índice base 100) con aviso.

## Cómo correrlo

```powershell
.venv\Scripts\python.exe scripts\front\exportar.py   # datos reales → front/public/datos/ (Athena solo SELECT, perfil default)
npm --prefix front install        # solo la primera vez
npm --prefix front run dev        # http://127.0.0.1:5180/  (solo escucha en 127.0.0.1); muro: http://127.0.0.1:5180/#muro
npm --prefix front run test       # vitest (incluye la prueba sinOrdenes)
npm --prefix front run build      # tsc + vite build → front/dist
npm --prefix front run mocks      # regenera front/public/mock/ (determinista, sin red)
```

Puerto fijo **5180** (`vite.config.ts`, `strictPort`); `preview` en 5181. Sin fuentes, CDNs ni telemetría: nada sale a
internet.

## Vistas y teclas

| Tecla | Vista | Qué es |
|---|---|---|
| 1 | Mercado | Universo por anillo y capa, nivel y variación, velas del ticker activo |
| 2 | Mapa de calor | Treemap por capa estilo Finviz: tamaño = √liquidez, color = variación del día; clic → ficha |
| 3 | Ficha y gráfica | Gráfica rica (velas + volumen + MA20/50/200 + marcas de señales + fuerza relativa vs SPY y vs el ETF de su capa) y ficha (capa, anillo, SIC, liquidez, rango 52 semanas, volumen vs promedio, clientes/proveedores del grafo, eventos, hipótesis, decisiones) |
| 4 | Vigilancia | Tu lista con mini-gráficas (localStorage `eslabon.vigilancia.v1`) |
| 5 | Qué movió hoy | Eventos del día → quién reaccionó → por qué camino (arista, misma capa, ETF) y rezagados; propagación en el grafo |
| 6 | Grafo de la cadena | Columnas por capa (proveedor → comprador), zoom/pan, clic = cadena aguas arriba (azul) y abajo (cian), fecha de corte point-in-time, propagación de un evento |
| 7 | Correlación entre capas | Matriz de correlación de índices por capa (20/60/120/250 sesiones) |
| 8 | Señales y decisiones | Lo que pidió cada estrategia y lo que dejó pasar el gestor de riesgo |
| 9 | Posiciones vs SPY | Cartera paper (simulada) contra SPY, base 100 |
| 0 | Riesgo | Exposición vs topes, drawdown, correlación vs SMH, kill switch (simulado, con motivo) |
| L | Laboratorio | Hipótesis, N de intentos y "Sharpe mínimo por suerte"; sin corridas = "sin corrida" |
| O | Datos y operación | Pipelines y gasto vs tope de 50 USD/mes |
| C | Conocimiento | "¿Qué se sabía de X el día T?" |
| B | Bitácora de Kike | Observaciones → candidatas a hipótesis; exporta JSON |
| **M** | **Modo muro** | Composición 32:9 (ver abajo). M o Esc para salir |
| A | Aula | Abre/cierra el Aula (en el muro: pausa/reanuda la rotación de la guía) |

La **cinta de precios** corre arriba en todas las vistas (se pausa con el mouse; clic → ficha). El **ticker activo** es
compartido: mapa, cinta, vigilancia, grafo y eventos lo cambian; la ruta lo guarda (`#ficha/NVDA`, `#muro/TSM`).

### Aula guía (F13) y Bitácora (F14)

Cada vista trae: **qué muestra · por qué importa · qué medimos (ganancia y riesgo) · qué te sugiero observar a ti**, más
"cómo leerlo", "de dónde sale" y los **números en pantalla con su dato de origen** (cada vista los publica con
`useCitas`). Cada sugerencia tiene un botón **anotar** que abre la bitácora rápida con la observación y el ticker
precargados; la nota se guarda en el mismo almacén que la vista Bitácora (`localStorage`, `eslabon.bitacora.v1`).
Textos en `src/aula/textos.ts`.

## Modo muro (`#muro`)

Pensado para el Samsung Odyssey Neo G9 57" (7680×2160, 32:9); también se ve bien a 5120×1440 (escalado 150 % de
Windows) y se reacomoda a 16:9 (2560×1440). Sin scroll de página:

```
┌ banner: precios reales al cierre de AAAA-MM-DD · qué es simulado · sin dinero real ────────────┐
├ barra: marca · fuente · datos al AAAA-MM-DD (cierre) · cuadre · ticker · macro · reloj · Salir ─┤
├ cinta de precios ─────────────────────────────────────────────────────────────────────────────┤
│ Mapa de calor  │ Gráfica rica del ticker activo         │ Ficha          │ Riesgo compacto      │
│ (núcleo)       │ velas+vol+MA+señales                    │ (capa, rango,  ├──────────────────────┤
├────────────────┤ ─────────────────────────────           │  relaciones,   │ Grafo · propagación  │
│ Vigilancia     │ fuerza relativa vs SPY / ETF de capa    │  eventos, hip.)├──────────────────────┤
│ (mini-gráficas)│                                         │                │ Qué movió hoy        │
├────────────────┴─────────────────────────────────────────┴────────────────┴──────────────────────┤
│ Aula guía: qué estás viendo · por qué importa · qué medimos · cómo leerlo · qué observar tú [anotar] │ Bitácora │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- La guía explica el panel sobre el que pasas el mouse (se marca en ámbar); sin interacción por 30 s, rota cada 25 s.
- Clic en el mapa o la vigilancia = ticker activo: cambian gráfica, ficha y grafo (si está en el grafo se resalta su
  cadena; si no, la propagación del evento elegido en "Qué movió hoy").
- **Ley de escala** (la del HUD): todo va en `rem` y la raíz crece con el alto de la ventana
  (`html{font-size:clamp(13px,.9vh,24px)}`; en el muro `clamp(13px,1.15vh,30px)`): ~25 px de base a 2160 de alto,
  ~16.5 px a 1440. Con `max-aspect-ratio: 12/5` la ficha baja debajo de la gráfica.

## Estilo (tema HUD de JARVIS)

Tokens copiados de `C:\Dev\_jarvis\hud\index.html` (`--fondo #04060b`, `--panel`, `--borde #16233c`, `--cian #38e8d0`,
`--azul`, `--ambar`, `--verde`, `--rojo`, `--mono` Cascadia Code/Consolas, `--sans` Segoe UI), etiquetas mono en
mayúsculas espaciadas, `barrido` en cabeceras (por `transform`) y `contorno` cónico animado (`@property --angulo`) solo
en piezas chicas (navegación activa, guía). Lecciones del HUD que se respetan: nada de `backdrop-filter` ni contornos
animados en paneles grandes (parpadean a 7680 px). `prefers-reduced-motion` apaga las animaciones. Las gráficas de
trading usan los colores estándar (verde/rojo de TradingView) y la atribución de lightweight-charts queda visible.

## Cómo se integra al HUD de JARVIS

El muro es una página autónoma: `http://127.0.0.1:5180/#muro` (o `#muro/NVDA`). Se integra con el mismo patrón que el
HUD ya usa para `ninos.html` y `codigo.html` (capa a pantalla completa con iframe):

```html
<div id="eslabon-capa"><iframe id="eslabon-marco" title="Eslabón · muro"></iframe></div>
<style>
  #eslabon-capa{position:fixed;inset:0;z-index:410;background:#04060b;display:none}
  #eslabon-capa.abierta{display:block}
  #eslabon-capa iframe{width:100%;height:100%;border:0;display:block} /* ancho y alto explícitos */
</style>
<script>
  function abrirEslabon(){ $('#eslabon-marco').src='http://127.0.0.1:5180/#muro'; $('#eslabon-capa').classList.add('abierta'); }
  function cerrarEslabon(){ $('#eslabon-capa').classList.remove('abierta'); $('#eslabon-marco').src='about:blank'; }
  addEventListener('message', e => { if (e.data === 'eslabon:cerrar') cerrarEslabon(); });
</script>
```

- Dentro de un iframe, **Esc / M / "Salir del muro"** no navegan: mandan `postMessage('eslabon:cerrar')` al HUD.
- Al cerrar, cargar `about:blank` para que deje de pedir datos (igual que el modo programador).
- Si el HUD pinta un grafo 3D detrás, pausarlo mientras el muro está abierto (lección de `codigo.html`).
- Componentes desacoplados para incrustarlos sueltos más adelante: `MapaCalorCuerpo`, `GraficaActiva`/`GraficaRica`,
  `FichaEmpresa`, `ListaVigilancia`, `GrafoCadena`, `TarjetaEvento`, `RiesgoCompacto`, `Cinta` (todos reciben datos del
  `ClienteEslabon` vía `ProveedorEslabon`).
- En producción el HUD leerá el front servido desde S3 + CloudFront (ARQUITECTURA-NUBE §12) o el `estado.json` de
  solo lectura; la URL local es solo para el laboratorio.

## Datos reales al cierre: `ClienteArchivos` y el exportador

`scripts/front/exportar.py` consulta Athena (**solo SELECT**, perfil `default`, workgroup `eslabon`) y escribe en
`front/public/datos/` (**no va a git**: está en `.gitignore`) con la forma exacta de `src/datos/tipos.ts`:

| Archivo | Qué trae |
|---|---|
| `universo.json` | 72 tickers de `config/universo_etapa1.json` (41 ETFs = anillo contexto, 31 núcleo P0), último cierre, variaciones 1d/1s/1m/3m/12m, liquidez (promedio 20 sesiones) |
| `velas/<T>.json` | OHLCV diario en USD **ajustado por splits** (tiingo + alpaca + manual, solo fecha ex ≤ corte), sin barras dudosas; Alpaca desde 2016, Tiingo antes solo donde `config/liberacion_historia.json` lo libera. Últimos 3 años por defecto (`--anios N`) |
| `capas.json` | índices equiponderados por capa del núcleo (base 100, rebalanceo diario) |
| `macro.json` | DGS10, DGS2, T10Y2Y, VIXCLS, DTWEXBGS (último valor vigente de FRED) |
| `meta.json` | fecha de corte, hora de exportación, fuentes, **cuadres** y bytes escaneados en Athena |

**Cuadres** (en `meta.json`, en consola y en el chip "cuadre" del front): cierres Alpaca vs Tiingo de la última sesión
(filas, % a < 0.5 %, dif. máx.), tickers con dato en la última sesión (72), ningún precio de una barra dudosa, precio
del universo = último cierre de sus velas, y que en cada fecha ex de split el rendimiento ajustado quede < 25 %. Si
falla uno crítico **no se publica** (queda lo anterior; detalle en `data/front/ultimo_fallido.json`). Informativos:
saltos ≥ 25 % y mechas imposibles. **Extremos erróneos** (`extremo_erroneo` aprobados en
`config/correcciones_precios.json`, p. ej. C-007: Alpaca NVDA 2024-06-10 máximo 195.95 vs 123.10 en Tiingo con
apertura, mínimo y cierre idénticos): la barra se usa (el cierre es bueno) y el extremo se toma de la otra fuente si su
cierre cuadra (< 0.5 %) y el valor es posible; si no, se recorta al cuerpo y queda como aviso. Nunca se inventa un
precio; lo aplicado queda en `meta.json` → `correcciones.extremosAplicados` y en la nota de las velas. Costo: ~3 MB
escaneados por corrida (6 consultas; Athena cobra mínimo 10 MB por consulta → ~0.0003 USD).

`ClienteArchivos` lee esos JSON (`fetch` a `/datos/*.json`, valida la forma y que `meta.simulado = false`). Lo que aún
no tiene datos reales lo delega en `ClienteSimulado` y lo devuelve con **`meta.simulado = true`**; en la gráfica, las
señales simuladas **no se pintan** sobre precios reales.

Elección del cliente (`src/datos/index.ts`, `resolverCliente`):

- sin `VITE_FUENTE` o `VITE_FUENTE=archivos` → datos reales si existe `/datos/meta.json`; si no, `ClienteSimulado`
  con aviso visible en el banner;
- `VITE_FUENTE=simulado` → siempre el simulado; `VITE_FUENTE=api` + `VITE_API_BASE` → `ClienteApi`.

### Actualización diaria

`scripts/front/actualizar.ps1` corre el exportador con el `.venv` del repo y deja log en `data/front/actualizar.log`.
El front relee `meta.json` cada **5 minutos** y **recarga solo** cuando cambia la fecha de corte; el muro muestra
"datos al AAAA-MM-DD (cierre)".

Para registrarlo como tarea programada de Windows (lunes a viernes, 21:30 hora de CDMX, después de la ingesta
nocturna; corre con tu usuario para usar el perfil `default` de AWS). **Lo registra Kike**, una sola vez:

```powershell
schtasks /Create /TN "Eslabon\ActualizarFront" /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 21:30 /F /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\Dev\radar-mercados\scripts\front\actualizar.ps1"
schtasks /Run /TN "Eslabon\ActualizarFront"      # prueba inmediata; luego revisa data\front\actualizar.log
schtasks /Delete /TN "Eslabon\ActualizarFront" /F # para quitarla
```

(La hora es la del reloj de la PC, que está en CDMX. Si la PC está apagada a esa hora, la corrida se pierde ese día;
para que corra al prender, en el Programador de tareas marca "Ejecutar la tarea lo antes posible si se omitió".)

## Modo en vivo (D-033): relay local del feed IEX

Encima del tablero al cierre, una capa **opcional** superpone el precio y el % del día **en vivo** en la cinta, la
vigilancia, la barra del muro y la **vela del día** de la gráfica, con la etiqueta discreta **"EN VIVO · IEX (≈4 % del
volumen) · HH:MM:SS ET"**. Si el relay no está corriendo o el mercado está cerrado, el tablero se ve **exactamente**
igual que al cierre (lo vigilan las pruebas). Lo vivo solo se pinta sobre precios reales (nunca sobre el simulado) y
solo si el dato es de un día posterior al último cierre oficial exportado; el % se mide contra ese cierre oficial.

```powershell
# Todo junto (relay + front de Vite en otra ventana):
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\vivo\arrancar.ps1
# o por separado:
.venv\Scripts\python.exe scripts\vivo\relay.py            # IEX en vivo
.venv\Scripts\python.exe scripts\vivo\relay.py --prueba   # stream de prueba v2/test (FAKEPACA), funciona 24/7
npm --prefix front run dev                                   # http://127.0.0.1:5180/#muro
```

**Cómo funciona.** `src/eslabon/vivo/relay.py` abre **una sola** conexión al WebSocket IEX gratis (el plan permite 1)
con los **30 símbolos** de `config/vivo.json` (`trades` + `bars`; tope del plan, se valida al arrancar) y pide un
snapshot REST `feed=iex` cada **60 s** para los otros 42 tickers y la vela del día de todos. Reparte a las pestañas por
WebSocket en `127.0.0.1:8765` con lotes cada ~500 ms y cola acotada. Reconexión con backoff y jitter (1…60 s); 405
(símbolos de más) recorta la lista y pasa los sobrantes a REST; 406 (otra conexión con la misma cuenta: cierra el otro
relay o script) espera 5 min y a la tercera deja el stream y sigue con REST; 401/402/409 paran el stream sin bucle. En
el `title` de la etiqueta se ven los mensajes/s y la hora del último dato.

**Seguridad.** Las llaves salen de las variables de entorno o de SSM `/eslabon/lab/alpaca/*` (perfil `default`) y solo
viven en el proceso del relay; el navegador nunca las ve. Cualquier página abierta en el navegador podría intentar un
WebSocket a localhost, así que el relay: escucha solo en 127.0.0.1; rechaza en el handshake (403) si el `Host` no es
local (DNS rebinding) o si el `Origin` no es este front (127.0.0.1/localhost en 5180, o 5181 de `vite preview`); exige
un **token aleatorio por arranque** en el primer mensaje (si no, cierra con 4401); y no acepta comandos (cualquier
mensaje distinto de `ping` cierra con 4400; no existe código de órdenes). **Cómo llega el token:** el relay lo escribe
en `data/vivo/relay.json` (fuera de git y fuera de `public/`, así nunca termina en `dist/`; se borra al salir) y el
servidor de Vite lo entrega en `/__vivo/sesion` solo a su mismo origen (Host local, `Sec-Fetch-Site: same-origin`, sin
`Origin` ajeno, sin caché). Elegí esto en vez de un archivo en `public/` (se copiaría a `dist/` y lo podría leer
cualquier proceso que sirva esa carpeta) o de un proxy de Vite que inyecte el token (entonces cualquier página que
llegue al proxy quedaría autenticada y solo nos protegería el `Origin`): así hay dos defensas independientes, `Origin`
y token, y el token nunca está en el bundle ni en la URL.

**Horario (plan gratis, IEX).** Preapertura 8:00-9:30 ET (**6:00-7:30 CDMX**), regular 9:30-16:00 ET (**7:30-14:00
CDMX**), poscierre 16:00-17:00 ET (**14:00-15:00 CDMX**), lunes a viernes. Fuera de eso no hay datos y el tablero queda
al cierre. La vela del día se dibuja con la sesión regular; en preapertura solo cambia el precio.

**Límites.** IEX es una sola bolsa (≈4 % del volumen): el precio es indicativo (en los tickers poco operados el último
trade puede tener minutos) y el volumen no se compara con el diario (la vela en vivo va sin volumen). El cierre bueno
es el oficial de la exportación nocturna. Los datos en vivo **no son datos del modelo**: no tocan bronze ni silver.

**Cuadre (honesto).** El relay guarda el último precio IEX hasta las 16:00 ET y el cierre de la vela diaria IEX en
`data/vivo/cierre_iex_<dia>.json` (fuera de git). Al día siguiente:
`.venv\Scripts\python.exe scripts\vivo\cuadre_vivo.py --dia AAAA-MM-DD` compara contra el cierre oficial de silver
por ticker (`--snapshot` lo arma con un snapshot REST si el relay no corrió). 2026-10-23: 72 tickers, 98.6 % a
< 0.1 %, mediana 0.019 %, máximo 0.13 % (ARTY).

**Términos.** Uso personal y no profesional: no compartir la pantalla en vivo, no publicar el tablero, no redistribuir
ni guardar el stream (acuerdos de NYSE/Nasdaq que publica el proveedor; ver `docs/investigacion/20-datos-en-vivo-gratis.md`).

**Pruebas.** `tests/vivo/` (relay contra un servidor falso: Origin, Host y token inválidos, sin comandos, 405, 406,
402, reconexión con backoff, lotes, cola acotada, snapshots) y `src/vivo/*.test.*` (sin relay = idéntico al cierre,
etiqueta visible, nada simulado mezclado, sin órdenes, middleware de sesión). Pruebas cortas contra el servicio real:
`.venv\Scripts\python.exe scripts\vivo\pruebas_alpaca.py` (solo lectura, no imprime llaves).

## Datos simulados: `ClienteSimulado` y `ClienteApi`

Todo pasa por `ClienteEslabon` (`src/datos/cliente.ts`), de solo lectura salvo el kill switch (con motivo y bitácora).
**No existe ningún método ni control para comprar, vender u ordenar**; la prueba `src/pruebas/sinOrdenes.test.tsx`
lo verifica en el contrato, en el código fuente y en los controles de **todas** las vistas y del muro.

- `ClienteSimulado` lee `public/mock/*.json` (generados por `scripts/generar-mocks.mjs`, semilla fija).
- `ClienteApi` (`VITE_FUENTE=api` + `VITE_API_BASE=https://…`) tiene cada ruta documentada y hoy responde
  `NoImplementado`.

### Pendientes para conectar a AWS

1. Endpoints (API Gateway HTTP + Lambda): `GET /universo`, `/velas/{ticker}`, `/grafo`, `/senales` (con `marcas`),
   `/posiciones`, `/riesgo`, `/laboratorio`, `/capas`, `/eventos`, `/operacion`, `/conocimiento`, y
   `POST /riesgo/kill-switch`. Formas en `src/datos/tipos.ts`.
2. ~~Con datos reales: `unidadPrecio`/`unidad = 'usd'`~~ Hecho con `ClienteArchivos` (la UI muestra USD y quita la
   marca de agua "ÍNDICE BASE 100"); en AWS, el mismo contrato desde `GET /universo` y `/velas/{ticker}`.
3. `/eventos` con reacciones medidas (retorno anormal vs mercado y capa) y su ventana +1…+5.
4. Laboratorio: `corrida` con id y fecha del registro de experimentos; solo entonces se pintan Sharpe, DSR, PBO y
   veredicto.
5. Cognito (token en memoria), validar la forma de cada respuesta y mostrar texto externo como dato, nunca HTML.
6. Bitácora y vigilancia: hoy en `localStorage`; después, tabla en DynamoDB para no perderlas entre equipos.
