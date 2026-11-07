# PROGRESS — Eslabón

> Protocolo: se lee al inicio de cada sesión (después de `docs/NORTE.md`) y se actualiza al cerrar cada paso. Las
> secciones **Estado actual** y **Próximo paso** son cortas y siempre vigentes; el historial va en **Done**.

## Estado actual (2026-10-23, 08:00 CDMX)

- Diseño completo (fase 0) y arquitectura AWS serverless **desplegada**: etapa 0 (D-021) y etapa 1 aplicadas por Kike.
- **Datos reales en la nube:** bronze con Taiwán diario (Lambda 08:00/20:00), Alpaca y Tiingo diarios de 72 tickers
  (41 ETFs + 31 núcleo P0) y 1 minuto de SPY/QQQ, todo desde 2016-01-04. Llaves en SSM (`/eslabon/lab/*`).
- **Silver construido** (`eslabon-silver-881953411486`): ~180 mil barras diarias por fuente, 0 rechazos, 1 hueco
  (VST 2016-11-25 en Tiingo). Athena (workgroup `eslabon`, tope 1 GB) consulta todo. Alpaca vs Tiingo coinciden en el
  99.7 % de los cierres (L-013, L-014).
- Programaciones diarias de Alpaca, Tiingo y silver **apagadas** (`DISABLED`) hasta que Kike apruebe prenderlas.
- Código: 175 pruebas en verde (riesgo, validación, backtest, conectores, silver). Front local con modo muro en
  http://127.0.0.1:5180/#muro, aún con datos simulados.
- Continuidad: hooks activos (D-022), `docs/LECCIONES.md`, `docs/PERSISTENCIA.md`. Alertas a tmle0506@gmail.com.
- Pendientes de Kike: P-08 correo SEC, P-10 topes de tokens, P-11 freno del archivador; borrar
  `~/.aws/notas-pegadas-*.txt` y `~/.aws/credentials.respaldo-*` (contienen llaves en texto plano).

- **Mesa de analistas (D-024):** corre con suscripciones. Codex CLI 0.164.0 instalado en `.herramientas/` (ya con
  sesión de ChatGPT Plus); GPT-6 Astra `xhigh` probado de punta a punta (`src/eslabon/mesa/`, primera tarjeta en
  `hipotesis/candidatas/2026-10-23/`). Subagentes de Claude en `.claude/agents/`. Gemini fuera del v0 (P-13).
  Suite: 183 pruebas en verde.

- **Ronda 1 de la mesa hecha** (2026-10-23): 3 tarjetas → escéptico descartó 2 y pidió reformular 1 (ventas de
  TSMC como sorpresa). Tarjeta para Kike en `hipotesis/candidatas/2026-10-23/TARJETA-KIKE.md`.

- **Front con datos reales al cierre** (2026-10-24): `scripts/front/exportar.py` (Athena → `front/public/datos/`, cuadres
  OK: 72/72, Alpaca=Tiingo 100 %, 0 barras dudosas; ~0.005 USD/mes); paneles de mercado/capas/mapa/macro reales, el
  resto etiquetado SIMULADO. ✔ D-033: modo en vivo integrado (relay `scripts/vivo/arrancar.ps1`, 3 pruebas
  Alpaca OK, seguridad Origin+token probada) y C-007 NVDA aplicada en el front. **Pendiente Kike:** tarea programada
  21:30 (`front/README.md`), apply `tfplan-extremos` (0/8/0: columnas tipo/campo en `barras_dudosas` + código de
  silver), **lunes 2026-10-26 6:00-15:00 CDMX primera prueba en vivo real**, martes `scripts/vivo/cuadre_vivo.py`;
  después, JARVIS integra el tablero al HUD (D-033).

- **2026-10-29:** tareas programadas registradas (`Eslabon\VivoMercado` 05:55 y `Eslabon\ActualizarFront` 21:30, L-V);
  tablero con cierres al 2026-10-28. Tiingo daba 403 desde el 26 por el **acento del User-Agent** (L-027), corregido
  en código; ✔ Tiingo 26-28 recuperado desde la PC (72/72; Alpaca=Tiingo 100 % los 3 días);
  tablero re-exportado. Silver fallaba desde el 24 por subir C-007 antes del código (L-028): en S3 hay versión temporal
  SIN C-007. ✔ Kike aplicó `tfplan-ua` (09:45); correcciones completas (C-001..C-007)
  subidas y silver reconstruido limpio (6 barras dudosas, 0 errores); Lambda de Tiingo probada desde AWS (SPY OK).
  ✔ 2026-11-01: llaves Banxico y OpenFIGI en SSM y probadas (FIX 18.7962 al 2026-10-30). Conectores SEC,
  Banxico y OpenFIGI integrados (369 pruebas). ✔ Kike aplicó `tfplan-conectores` (10:26, incluye D-034); pruebas chicas OK
  (Banxico, OpenFIGI, SEC con NVDA) y Banxico histórico 8/8. ✔ 2026-11-07: Kike aplicó `tfplan-sec` (`sec-historico` y
  `fred-diario` ENABLED), `DEXMXUS` cargado, push al día. **En curso:** carga histórica de SEC (~6 h, cada 20 min) →
  apagar `sec-historico` → silver y cuadres (`infra/README.md`, "SEC, Banxico y OpenFIGI") → prender lo diario. D-034: Taiwán fuera del freno (código listo; va en el mismo plan que los conectores, sin aplicar aún).
  Pendiente Kike: P-10/P-13, decisión holdings de ETFs (recomendado N-PORT). Archivos de Codex (`AGENTS.md`, `.codex/`)
  versionados, con prueba de espejo.

## Próximo paso

F01 **cerrada: no pasa** (L-019, `docs/hipotesis/F01-resultado.md`); van 2 familias (sin tope desde D-029; todo intento cuenta). Ritmo
(D-028): vigía diario + ronda lunes/miércoles/viernes + ejecución en fin de semana; **falta automatizarlo** (hoy la
mesa corre solo cuando hay una sesión de Claude Code abierta). Pendiente técnico: subir
los 4 registros de `data/f01/registro_intentos.jsonl` al registro en S3 (`registry/intentos/`, rol de backtest).
**Plan listo para Kike:** `infra/lab/tfplan-programaciones` (0 add, 9 change, 0 destroy: 3 schedules a ENABLED + 4
Lambdas reempaquetadas solo porque el zip incluye `mesa/` y `experimentos/`; conectores y silver sin cambios; 2
políticas se releen con el mismo contenido). Kike corre `terraform -chdir=infra/lab apply tfplan-programaciones`;
al día siguiente se cuadra que silver llegue a la última sesión en ambas fuentes. Carril de fuentes (D-029)
**integrado en main** (`4ecb404`): Tiingo pre-2016 y conector FRED/ALFRED con vintages, silver `macro_diaria`,
cuadres `scripts/cuadres/{pre2016,fred}.py` (sin correr: faltan datos). Orden: (1) ✔ 2026-10-23 13:26 CDMX Kike aplicó
`tfplan-programaciones` (7 cambios = 3 schedules ENABLED + 4 Lambdas; los 2 permisos resultaron sin cambio real);
**2026-10-24: cuadrar que silver llegue a 2026-10-23 en ambas fuentes**. ✔ FRED aplicado y cargado (9 series),
Tiingo 2000-2016 cargado (60 tickers), silver corrido. Cuadres 2026-10-23: DGS10 vs IEF ρ −0.966 PASA; curva 100 %
PASA; empalme 2016 100 % PASA; point-in-time FALLA (32 filas VIXCLS en feriados, L-021) → corrección en silver,
✔ Kike aplicó `tfplan-vix` (21:04 CDMX); silver reconstruido: **0 imposibles**, los 3 cuadres de FRED PASAN.
✔ Datos diarios automáticos funcionando: silver llega a 2026-10-23 en ambas fuentes (72/72 tickers el 22 y el 23;
Alpaca vs Tiingo 72/72 coinciden, dif. máx. 0.0 %). Pre-2016: 59 saltos revisados (`docs/investigacion/18`):
20 eventos reales, 1 split faltante (GOOGL 2014), 2 barras malas + 2 planas, 36 sin causa pero precio confirmado por
10-K; correcciones C-001..C-004 en `config/correcciones_precios.json` **como propuesta**; COHR pre-2022 = II-VI (L-024).
✔ D-031: Kike aprobó las 4 (correcciones aprobadas y subidas a `silver/_config/`; COHR anotado). ✔ 2026-10-24: Kike aplicó `tfplan-correcciones`;
silver reconstruido (1 split manual + 3 barras dudosas visibles en Athena); quedan 56 saltos = 20 reales + 36
confirmados por 10-K; los 9 saltos crudos de ETFs por split cuadran con su split registrado. Cuadre entre hermanos
(`scripts/cuadres/hermanos.py`, investigacion/19) → **D-032: ETFs liberados según `config/liberacion_historia.json`**;
C-005/C-006 aprobadas y subidas (6 correcciones en `silver/_config/`). ✔ `tfplan-nasdaq` aplicado; NASDAQ100 cargado (5 peticiones); silver
reconstruido (5 barras dudosas, 10 series, 0 imposibles). Cuadre QQQ vs NASDAQ100: niveles/semanas cuadran, diario
confiable desde 2005 (L-026, advertencia en `liberacion_historia.json`). Pasos viejos: (2) Kike crea la key de FRED y la guarda en SSM (`infra/README.md`, sección FRED);
(3) plan `tfplan-fred` + apply; (4) backfills y cuadres. Luego: C1.
En paralelo: plan para prender las programaciones diarias (silver solo llega a 2026-10-21) y primera corrida de C1.

## Plan nocturno (2026-10-22)

| # | Tarea | Estado |
|---|---|---|
| 1 | Sistema de continuidad (CLAUDE.md, NORTE, DECISIONES, PROGRESS) y repos (CodeCommit + GitHub) | Hecho |
| 2 | Terraform etapa 0 escrito y validado (commits `afcc19f`, `5373073`, `f270de7`, `580de9c`; 22 pruebas OK). Plan: bootstrap 7 + lab 31 recursos, ~0.25 USD/mes. **Apply bloqueado por el hook "NUNCA SIN KIKE [terraform]"** → pasos exactos en `infra/README.md` (P-12) | Listo para apply |
| 3 | Catálogo único de endpoints (`docs/CATALOGO-ENDPOINTS.md`: 96 filas, 26 P0 / 26 P1 / 30 P2 / 14 descartados) | Hecho |
| 4 | Investigación 14a/14b/14c → síntesis con Fable: `docs/MOTOR-DE-MEJORA.md`, `estado/rebanadas.json` (32 entregables), `scripts/estado/arranque.ps1` (≤ 3 KB) y `recordatorio-cierre.ps1` (commit `5ffd905`). Hooks propuestos en §5.4, **no aplicados** (P-09) | Hecho |
| 5 | Aplicar D-019 a FUNCIONAL, PLAN, ARQUITECTURA-NUBE, FUENTES-Y-HORIZONTES (commit `215de40`) | Hecho |
| 6 | Migrar datos locales de Taiwán a S3 bronze; verificar la Lambda; activar etiqueta de costos | Después del apply |
| 7 | Diagramas de arquitectura (`docs/diagramas/arquitectura.md`) | Hecho |
| 7b | Gestor de riesgo + módulo de validación (DSR, PBO, CPCV, Sharpe mínimo por intentos): commits `c3a3a56`, `de069a7`; 78 pruebas OK (10,000 casos de propiedades sin violar topes) | Hecho |
| 7c | Motor de backtest (ciclo diario, costos por broker y capital real, anti look-ahead auditado) + C1 + interfaz de datos: commits `4b46966`, `6061914`, `5191080`; suite completa 141 pruebas OK. Hallazgo: con 270 USD en IBKR, C1 no opera (54 USD por ETF no compran una acción entera) | Hecho |
| 7d | Centro de mando local (`front/`, Vite + React + TS, datos simulados; paneles §12 + Aula + Bitácora) | En curso (agente) |
| 8 | Spike de S3 Tables (Iceberg): escritura, time travel, costo | Pendiente |
| 9 | Conector de holdings de ETFs (universo point-in-time) si los términos lo permiten | Pendiente |

## Done

- 2026-10-23 · Ronda 1 de la mesa (semis, cuant, macro Astra, escéptico Fable) sobre el paquete semanal de silver
  (`scripts/mesa/paquete_semanal.py`); lecciones L-016 y L-017.

- 2026-10-23 · Mesa de analistas v0 por suscripciones (D-024): Codex CLI + Astra, subagentes de Claude, esquema de
  tarjeta, tope diario; investigación `docs/investigacion/16-clis-suscripciones.md`. Bedrock descartado (cuotas en 0).

- 2026-10-22 · CodeCommit `eslabon` creado (CodeCommit volvió a GA el 2025-11-24) y configurado como `origin` con el
  helper de credenciales del perfil `default`; GitHub `Luis-Trejo/eslabon` (privado) como espejo.
- 2026-10-22 · Sistema de continuidad: `CLAUDE.md`, `docs/NORTE.md`, `docs/DECISIONES.md` (D-001 a D-020).
- 2026-10-22 · `docs/ARQUITECTURA-NUBE.md`: requisitos, medallion ligero + camino caliente, 3 opciones con costos
  verificados, ADRs; capa ML, centro de mando, captura intradía y adaptadores de brokers. Precios en `investigacion/13`.
- 2026-10-22 · `docs/REVISION-INDEPENDIENTE.md` (red team con Fable, 26 hallazgos).
- 2026-10-22 · Universo v0 del ecosistema IA (`docs/universo-ia-v0.csv`, 184 tickers, 14 capas, SIC verificado) y
  notas `investigacion/10` (fuentes tesis IA), `11` (LLMs operando), `12` (ecosistema).
- 2026-10-22 · **Historia IR de 15 empresas de Taiwán**: 8 recuperadas (1,168 filas, validadas 24/24 contra la
  OpenAPI); 7 manuales por Kike (UMC, ASE, Alchip, Quanta, Wiwynn, Gigabyte, AVC). Detalle en `scripts/archivar/README.md`.
- 2026-10-21 · Archivador diario **provisional** de ingresos mensuales de Taiwán (TWSE `_L`/`_P`, TPEx `_O`/`_R`),
  tarea de Windows a las 08:00 y 20:00 CDMX; datos en `data/archivo/taiwan/`.
- 2026-10-21 · `docs/FUNCIONAL.md` (rueda, escenarios A/B, modelo de conocimiento, H-REG/H-IA, F13-F15),
  `docs/FUENTES-Y-HORIZONTES.md`, estudio `research/horizontes/`, notas `investigacion/08` y `09`.
- 2026-10-21 · Fase 0: `VISION`, `INVESTIGACION-MERCADOS`, `CONOCIMIENTO`, `ARQUITECTURA` (v1 local, antecedente),
  `PLAN`, notas `investigacion/01..07`.

## Notes

- **Unificar nombres de llaves:** `src/eslabon/datos/fuentes.py` lee `TIINGO_API_KEY` y `APCA_API_KEY_ID`/`APCA_API_SECRET_KEY`
  (nombres estándar de los SDK); la arquitectura v1 hablaba de `RADAR_*`. Propuesta: en la nube leer de SSM
  `/eslabon/lab/...`; en local, nombres `ESLABON_*` con respaldo a los estándar. Decidir antes de pedir las llaves a Kike.

- **Fechas:** lo marcado "2026-10-22" en DECISIONES, PROGRESS y documentos de esta noche ocurrió la **noche del
  2026-10-21 en CDMX** (ya 2026-10-22 en UTC). Desde aquí: fechas en hora de CDMX salvo que diga UTC.

- 2026-10-22: Kike aprobó commit y push; CodeCommit y GitHub quedaron en `286262b` (incluye el front). `git commit`,
  `git push` y `terraform apply` siguen pidiendo aprobación manual (ver CLAUDE.md §2). El apply de la etapa 0 sigue
  pendiente (P-12).
- Holdings de ETFs: BlackRock y SSGA permiten bajar para uso personal pero prohíben robots; archivarlos a diario es
  zona gris → **decisión de Kike** (o pedirles permiso). Global X permite ~4 meses por URL con fecha. N-PORT de la SEC
  (2019q4+) es la vía limpia para membresía histórica, pero depende de P-08 (correo para la SEC).

- **Pendientes de Kike:** P-08 correo SEC; llaves gratuitas como variables `RADAR_*` (o SSM); preguntar a Alpaca por
  México (`support@alpaca.markets`, borrador en la conversación del 2026-10-21); decidir si abrir/fondear IBKR; OK para
  datos de pago cuando la fase 2 lo pida; 12 preguntas al contador (antes de la fase 2, D-019); bajar a mano las 7
  empresas IR de Taiwán.
- Varias cifras de IBKR salen de extractos oficiales (su sitio bloqueó la descarga): revalidar antes de abrir cuenta.
- DuckDB 2.0.0 salió el 2026-10-21: se fija 1.5.x hasta 1-2 parches.
- EE.UU. pasa a 23/5 desde el 6-dic-2026 (sujeto a los SIP): definir sesión explícita en las barras diarias.
- El archivo local de Taiwán corre solo con la sesión de Windows iniciada; se retira cuando la Lambda esté verificada.
