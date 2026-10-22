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

## Próximo paso

Revisar el plan de Terraform de la etapa 0 (lo prepara un agente) y aplicarlo; luego subir a S3 bronze los datos
locales de Taiwán y activar la etiqueta de costos `proyecto`.

## Plan nocturno (2026-10-22)

| # | Tarea | Estado |
|---|---|---|
| 1 | Sistema de continuidad (CLAUDE.md, NORTE, DECISIONES, PROGRESS) y repos (CodeCommit + GitHub) | Hecho |
| 2 | Terraform etapa 0 (presupuesto + freno acotado, bronze inmutable, Lambda de Taiwán) → revisar plan → apply | En curso (agente) |
| 3 | Catálogo único de endpoints (`docs/CATALOGO-ENDPOINTS.md`) | En curso (agente) |
| 4 | Investigación de arquitecturas recursivas de agentes (14a auto-mejora, 14b continuidad, 14c bucle cuant) → síntesis con Fable → `docs/MOTOR-DE-MEJORA.md` | En curso (3 agentes) |
| 5 | Aplicar D-019 (propuestas de la revisión) a FUNCIONAL, PLAN, ARQUITECTURA-NUBE, FUENTES-Y-HORIZONTES | En curso (agente) |
| 6 | Migrar datos locales de Taiwán a S3 bronze; verificar la Lambda; activar etiqueta de costos | Después del apply |
| 7 | Diagramas de arquitectura (Mermaid en `docs/diagramas/`) | Pendiente |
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

- **Pendientes de Kike:** P-08 correo SEC; llaves gratuitas como variables `RADAR_*` (o SSM); preguntar a Alpaca por
  México (`support@alpaca.markets`, borrador en la conversación del 2026-10-21); decidir si abrir/fondear IBKR; OK para
  datos de pago cuando la fase 2 lo pida; 12 preguntas al contador (antes de la fase 2, D-019); bajar a mano las 7
  empresas IR de Taiwán.
- Varias cifras de IBKR salen de extractos oficiales (su sitio bloqueó la descarga): revalidar antes de abrir cuenta.
- DuckDB 2.0.0 salió el 2026-10-21: se fija 1.5.x hasta 1-2 parches.
- EE.UU. pasa a 23/5 desde el 6-dic-2026 (sujeto a los SIP): definir sesión explícita en las barras diarias.
- El archivo local de Taiwán corre solo con la sesión de Windows iniciada; se retira cuando la Lambda esté verificada.
