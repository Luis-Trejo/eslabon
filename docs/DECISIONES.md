# Registro de decisiones — Eslabón

> Una línea por decisión, la más reciente arriba. Formato: `D-NNN · fecha · quién · decisión · por qué · documento`.
> Las **propuestas** (aún sin OK de Kike) van en la sección de abajo; cuando Kike decide, se mueven arriba con su
> número. Nunca se borra una decisión: si cambia, se agrega otra que la reemplaza y se marca "reemplazada por D-xxx".

## Decisiones

| # | Fecha | Quién | Decisión | Por qué | Dónde |
|---|---|---|---|---|---|
| D-029 | 2026-10-23 | Kike | **Sin tope fijo de familias** (reemplaza el "24 al año" de D-028 y el "≤ 12" de D-019): todo intento cuenta en N y la barra de DSR sube sola; ritmo máx. 2 pruebas/semana (atención de Kike); máx. **3 estrategias a la vez en paper** (el cuello real). Se abre un **carril de fuentes** paralelo al de hipótesis: el límite son los datos; más historia baja la barra (100 intentos: Sharpe ≥ 1.92 con 4.75 años, 1.32 con 10, 0.93 con 20) y cada fuente nueva se gana su lugar con una prueba de información incremental (D-003) | El 24 era arbitrario; lo que protege es contar intentos y tener más datos independientes | FLUJO-OPERACION, CONOCIMIENTO |
| D-028 | 2026-10-23 | Kike | Ritmo de la mesa y presupuesto: **vigía diario** ligero (cuando haya datos frescos; marca eventos y anomalías, sin Astra); **ronda completa lunes, miércoles y viernes**; Kike decide cuando haya candidata en "probar" (máx. 2 por semana); las aprobadas se **ejecutan el fin de semana**. Presupuesto de familias sube de 12 a **24 al año** (reemplaza ese punto de D-019); todas las variantes cuentan en N y la barra de DSR se recalcula sola (N = 96 → Sharpe ≥ 1.91 con 4.75 años). A paper solo va lo que pase la barra completa | Correr la mesa casi no cuesta; el freno real es la suerte (barra de DSR) y el tiempo de paper | EQUIPO-ANALISTAS §5, FLUJO-OPERACION |
| D-027 | 2026-10-23 | Kike (delegó la 1 al agente) | F01: (1) los 18 meses 2016-01..2017-06 con guía en NT$ quedan **fuera** (sin enmienda 2; solo afectan entrenamiento); (2) hora oficial = `ACCEPTANCE-DATETIME` del encabezado `.hdr.sgml` de EDGAR (hora del Este según la especificación de la SEC). Además: **cuadrar siempre** todo dato o cálculo (NORTE, CLAUDE.md §7) | Exactitud verificable; el veredicto sale de validación, que no cambia | pre-registros/F01, F01-datos |
| D-026 | 2026-10-23 | Kike | Correo de contacto para el User-Agent de SEC EDGAR: **tmle0506@gmail.com** (resuelve P-08; Kike pidió que se le recuerde). F01 toma comunicados y guías de los 6-K de TSMC en EDGAR (`F01-enmienda-1.md`, solo cambia la fuente; no cuenta como intento). Nada de cambiar IP ni RPA para evadir el bloqueo de tsmc.com | tsmc.com bloqueó la IP de la casa de Kike; EDGAR es oficial y trae hora de recepción | config/sec.json, pre-registros/F01-enmienda-1 |
| D-025 | 2026-10-23 | Kike | Primera familia de hipótesis del año (**F01**): sorpresa del ingreso mensual de TSMC contra su guía trimestral → SOXX contra SPY a 21 sesiones, en la versión reformulada por el escéptico. Pre-registro firmado; la familia nula del cuant cuenta como F00 | Única candidata de la ronda 1 con dato físico fechado y no publicada | docs/hipotesis/pre-registros/F01 |
| D-024 | 2026-10-23 | Kike | La mesa de analistas corre con las **suscripciones que ya paga**, no por API: Claude Code (Personal 2) coordina y corre los roles de Claude como subagentes (`.claude/agents/`: semis y cuant Sonnet, escéptico Fable); el analista macro va por **Codex CLI con ChatGPT Plus**: GPT-6 Astra esfuerzo `xhigh` 1-2 veces al día, `max` para la segunda visión semanal, tope 3 llamadas/día, respaldo GPT-6.1 Sol `high`; nunca `ultra`. CLIs instaladas solo en el proyecto (`.herramientas/`). Bedrock queda fuera (cuotas en 0) | Aprovechar lo ya pagado; Bedrock restringido en la cuenta | EQUIPO-ANALISTAS §6, investigacion/16 |
| D-023 | 2026-10-22 | Kike | Se aprueba el **equipo de analistas** multi-modelo (roles, tarjetas de hipótesis, escéptico, Kike decide 1×semana). Modelos, proveedores (API vs suscripciones) y topes de costo se deciden el 2026-10-23 | Kike no tiene tiempo de observar el mercado; diversidad de proveedores | EQUIPO-ANALISTAS |
| D-022 | 2026-10-22 | Kike | Hooks de continuidad activos en `.claude/settings.json` (`SessionStart` → `arranque.ps1`, también tras compactar; `Stop` → `recordatorio-cierre.ps1`), registro de lecciones (`docs/LECCIONES.md`) y mapa de persistencia (`docs/PERSISTENCIA.md`) con sus huecos H-1 a H-4 (resuelve P-09). Se arranca con el conocimiento existente (investigación + literatura + conocimiento del modelo verificado con fuente); lo nuevo es el modelo propio | Que el conocimiento no se degrade entre sesiones durante años | PERSISTENCIA, LECCIONES |
| D-021 | 2026-10-22 | Kike | Aplicada la etapa 0 en AWS (bootstrap 7 + lab 31 recursos) y activada la etiqueta de costos `proyecto` (resuelve P-12). Lambda de Taiwán probada; datos locales migrados a `bronze/_migracion_local/taiwan/` | Respaldo fuera de la PC y primer pipeline en la nube | infra/README |
| D-020 | 2026-10-22 | Agente (bajo D-018) | Delta (Taiwán): no se repiten descargas automáticas del subdominio sin `robots.txt`; lo ya bajado se conserva solo para uso personal | Respetar la intención del sitio aunque no haya regla escrita | scripts/archivar/README |
| D-019 | 2026-10-22 | Agente (bajo D-018; **Kike puede revertir**) | Se adoptan P-01 a P-06: tesis refutables con recencia como hiperparámetro; universo point-in-time mecánico y archivo de holdings de ETFs; presupuesto de ≤ 12 familias de hipótesis/año con DSR como filtro y paper como veredicto, holdout por familia; tope de exposición por tema + interruptor de burbuja; kill-test de B en backtest antes de la capa en vivo (SPY/QQQ enteros, cierre a las 15:45); esquema de anillos núcleo / periferia / contexto | Hallazgos de severidad alta de la revisión independiente; sin ellos el método no es defendible | REVISION-INDEPENDIENTE, FUNCIONAL, PLAN |
| D-018 | 2026-10-22 | Kike | Trabajo autónomo nocturno: el agente avanza sin pedir permisos dentro de las reglas duras (nada de dinero ni órdenes reales) | Kike duerme 7 h y quiere aprovechar los tokens | — |
| D-017 | 2026-10-22 | Kike | **CodeCommit `eslabon` es el remoto principal (`origin`)**; GitHub queda como espejo (`github`). Sin pipelines por ahora | Nativo para pipelines futuros; pipelines hoy serían lentos | CLAUDE.md §2 |
| D-016 | 2026-10-22 | Kike | Repo privado en GitHub `Luis-Trejo/eslabon` como respaldo del estado (reemplazado como principal por D-017) | Que el estado sobreviva a la PC y a las sesiones | — |
| D-015 | 2026-10-22 | Kike | El front (centro de mando) corre **local** en la PC de Kike; los endpoints y datos viven en AWS | Rapidez de uso; costo | ARQUITECTURA-NUBE §12 |
| D-014 | 2026-10-22 | Kike | Capacidades F13 aula/tutor (solo lectura), F14 bitácora de Kike, F15 consejo de revisión con varios modelos | Que Kike aprenda y su intuición entre por la misma puerta; revisiones independientes periódicas | FUNCIONAL §3 |
| D-013 | 2026-10-22 | Kike | Nombre del proyecto: **Eslabón** (`proyecto=eslabon`); desplegar en la cuenta AWS 881953411486 (perfil `default`), con presupuesto por etiqueta y frenos acotados a roles de Eslabón | Cuenta compartida con otros proyectos de Kike | ARQUITECTURA-NUBE §6-7 |
| D-012 | 2026-10-22 | Kike | **Arquitectura opción 1: AWS serverless** (S3 bronze + Iceberg/S3 Tables a validar, Lambda, Step Functions, DynamoDB, Fargate en horario, S3 Vectors), más capa ML, centro de mando y adaptadores de brokers | Costo ~7-32 USD/mes, escala sin rediseño, Kike domina AWS | ARQUITECTURA-NUBE |
| D-011 | 2026-10-22 | Kike | Ir a la nube (no local) | Disco C 98 % lleno, RAM justa | ARQUITECTURA-NUBE §1 |
| D-010 | 2026-10-22 | Kike | Revisión independiente con Fable (red team) | Reducir sesgo de confirmación | REVISION-INDEPENDIENTE |
| D-009 | 2026-10-22 | Kike | Recuperar historia IR de 15 empresas de Taiwán (8 recuperadas; 7 manuales) | La OpenAPI solo da el mes vigente | scripts/archivar/README |
| D-008 | 2026-10-21 | Kike | Archivador diario provisional de ingresos mensuales de Taiwán | Cada día sin guardar se pierde | scripts/archivar |
| D-007 | 2026-10-21 | Kike | Foco: ecosistema de la IA por capas (14 capas, universo v0 de 184), no solo semis | Donde se cree que hay más movimiento y menos cobertura | investigacion/12, universo-ia-v0.csv |
| D-006 | 2026-10-21 | Kike | Tesis H-IA (cadena de la IA) como hipótesis hija de H-REG | Visión de Kike sobre la "burbuja de la IA" | FUNCIONAL §6.4 |
| D-005 | 2026-10-21 | Kike | Diseño funcional: una sola rueda semanal; rebanadas verticales | Orden para iterar ágil | FUNCIONAL |
| D-004 | 2026-10-21 | Kike | Dos escenarios en paralelo: A diario/días-semanas y B intradía | Validar la intuición de corto plazo sin apostarle todo | PLAN, FUENTES-Y-HORIZONTES |
| D-003 | 2026-10-21 | Kike | Capa de conocimiento: cada fuente se gana su lugar fuera de muestra | Costo contra señal | CONOCIMIENTO |
| D-002 | 2026-10-21 | Agente (fase 0) | Broker primario IBKR; Alpaca para paper y posible dinero chico (México por confirmar) | Única evidencia oficial de aceptar MX: IBKR | INVESTIGACION-MERCADOS |
| D-001 | 2026-10-21 | Kike | Reglas duras y `docs/` como fuente de verdad | Brief | NORTE, VISION |

## Propuestas pendientes de OK de Kike

| # | Propuesta | De dónde | Estado |
|---|---|---|---|
| P-01 a P-06 | — | — | Adoptadas en D-019 |
| P-07 | — | — | Resuelta en D-020 |
| P-09 | — | — | Resuelta en D-022 (hooks); `rebanadas.json` queda como plan vigente |
| P-11 | Sacar el rol del archivador de Taiwán de los roles que frena el presupuesto (cuesta centavos; un día sin archivar no se recupera) — recomendación del agente: **sí** | infra/README | Pendiente de Kike |
| P-12 | — | — | Resuelta en D-021 |
| P-10 | Topes de tokens/costo por periodo del motor de mejora (§4) | MOTOR-DE-MEJORA | Pendiente de Kike |
| P-13 | Gemini fuera del v0 de la mesa: desde 2026-06-18 Gemini CLI ya no acepta cuentas personales de Google y Antigravity CLI prohíbe envolverlo en agentes de terceros con planes de consumo (riesgo de suspensión). Alternativa: API key de AI Studio (pago por uso, centavos, key en SSM) — recomendación del agente: **fuera del v0** | investigacion/16 | Pendiente de Kike |
| P-08 | — | — | Resuelta en D-026 (tmle0506@gmail.com) |
