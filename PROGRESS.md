# PROGRESS — Eslabón

> Protocolo: se lee al inicio de cada sesión (después de `docs/NORTE.md`) y se actualiza al cerrar cada paso. Las
> secciones **Estado actual** y **Próximo paso** son cortas y siempre vigentes; el historial va en **Done**.

## Estado actual (2026-10-22, noche)

- Fase 0 terminada; arquitectura **AWS serverless aprobada** (D-012); proyecto nombrado **Eslabón** (D-013).
- Repo: `origin` = CodeCommit `eslabon` (cuenta 881953411486), espejo privado en GitHub (D-017).
- Continuidad: `CLAUDE.md` + `docs/NORTE.md` + `docs/DECISIONES.md` + este archivo.
- Kike duerme; **trabajo autónomo nocturno autorizado** (D-018) dentro de las reglas duras.
- Datos propios hoy: archivo diario de Taiwán (local, tarea de Windows) + historia IR de 8 empresas (local). Aún sin
  respaldo en la nube (se resuelve con la etapa 0).
- Bloqueos que solo Kike resuelve: correo para el User-Agent de la SEC (P-08), llaves gratuitas (Tiingo, Alpaca paper,
  Banxico, OpenFIGI, Telegram), respuesta de Alpaca sobre México, contador.

**Actualización 2026-10-22 tarde:** etapa 0 aplicada en AWS por Kike (D-021): bucket de estado, presupuesto de 50 USD
por etiqueta con freno, bronze con Object Lock, Lambda `eslabon-taiwan-archivador` programada 08:00/20:00 CDMX y
probada (4 fuentes, 0 fallas), etiqueta de costos activa. Datos locales de Taiwán (248 archivos, 60.7 MB) en
`s3://eslabon-bronze-881953411486/bronze/_migracion_local/taiwan/`. **Falta:** Kike confirma la suscripción SNS en su
correo; correr unos días local + Lambda en paralelo y luego retirar la tarea local. Front local corriendo en
http://127.0.0.1:5180/ (puerto configurado en `front/vite.config.ts`).

**Correo de alertas (2026-10-22):** Kike pidió las alertas en **tmle0506@gmail.com**. Suscripción SNS creada a mano
(pendiente de confirmar). Las alertas de AWS Budgets siguen en kikeaws0506 hasta el próximo apply: usar siempre
`-var "correo_alertas=tmle0506@gmail.com"` en `terraform plan` de `infra/lab`.

## Próximo paso

Al iniciar sesión, corre `powershell -NoProfile -File scripts/estado/arranque.ps1` para ver el estado. Luego: revisar el plan de Terraform de la etapa 0 (lo prepara un agente) y aplicarlo; luego subir a S3 bronze los datos
locales de Taiwán y activar la etiqueta de costos `proyecto`.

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
