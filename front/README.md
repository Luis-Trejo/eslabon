# Eslabón · centro de mando (front)

Centro de mando **local** de Eslabón: vistas de trading de **solo lectura** para que Kike aprenda viendo, con el Aula
(F13) explicando cada vista y la Bitácora (F14) guardando lo que él observa. Paper primero, **sin dinero real**.

> **Hoy todo es SIMULADO.** Las series son un **índice base 100** (100 = primera sesión de la serie), no precios en USD;
> los eventos, señales, posiciones y riesgo son inventados para diseñar la UI. El laboratorio dice "sin corrida" en
> Sharpe, DSR, PBO y veredicto porque no hay corridas reales registradas. Un banner lo recuerda en todas las vistas.

## Cómo correrlo

```powershell
npm --prefix front install        # solo la primera vez
npm --prefix front run dev        # http://127.0.0.1:5180/  (solo escucha en 127.0.0.1)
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
┌ banner SIMULADO ──────────────────────────────────────────────────────────────────────────────┐
├ barra: marca · fuente · ticker activo · reloj CDMX/ET · Salir del muro ────────────────────────┤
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

## Datos: `ClienteSimulado` y `ClienteApi`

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
2. Con datos reales: `unidadPrecio`/`unidad = 'usd'` → la UI muestra USD y quita la marca de agua "ÍNDICE BASE 100".
3. `/eventos` con reacciones medidas (retorno anormal vs mercado y capa) y su ventana +1…+5.
4. Laboratorio: `corrida` con id y fecha del registro de experimentos; solo entonces se pintan Sharpe, DSR, PBO y
   veredicto.
5. Cognito (token en memoria), validar la forma de cada respuesta y mostrar texto externo como dato, nunca HTML.
6. Bitácora y vigilancia: hoy en `localStorage`; después, tabla en DynamoDB para no perderlas entre equipos.
