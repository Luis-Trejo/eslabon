# Persistencia del conocimiento — mapa completo

> Versión 1 · 2026-10-22 · Responde a Kike: "asegúrate de que no omitimos ninguna capa que nos pudiera romper los años
> de conocimiento". Cada capa con dónde vive, cómo se respalda, cómo se recupera y su riesgo. Se revisa en cada consejo
> de revisión (F15) y cuando se agrega una capa nueva.

## Principio

**Nada importante vive solo en una sesión de chat ni solo en la PC.** Todo lo que se aprende termina en una de estas
capas, con fecha, fuente y dueño. Lo derivable se regenera; lo original se protege dos veces.

## Las capas

| # | Capa | Qué guarda | Dónde vive | Respaldo | Cómo se recupera | Estado |
|---|---|---|---|---|---|---|
| 1 | **Rumbo** | Objetivo y reglas duras | `docs/NORTE.md` (git) | CodeCommit + GitHub | `git clone` | ✅ |
| 2 | **Decisiones** | Cada decisión numerada, nunca se borra | `docs/DECISIONES.md` (git) | CodeCommit + GitHub | `git clone` | ✅ |
| 3 | **Estado** | Dónde estamos y siguiente paso | `PROGRESS.md`, `estado/rebanadas.json` (git) | CodeCommit + GitHub | Hook `SessionStart` → `scripts/estado/arranque.ps1` | ✅ |
| 4 | **Diseño e investigación** | Funcional, arquitectura, fuentes, 14+ notas con cientos de fuentes | `docs/` (git) | CodeCommit + GitHub | `git clone` | ✅ |
| 5 | **Lecciones** | Lo aprendido, ligado a su evidencia, con vigencia | `docs/LECCIONES.md` (git); después tabla `silver.lecciones` | CodeCommit + GitHub | Lectura / búsqueda | ✅ creado hoy |
| 6 | **Código e infraestructura** | Conectores, riesgo, validación, backtest, front, Terraform | `src/`, `front/`, `infra/` (git) | CodeCommit + GitHub | `git clone` + `terraform apply` | ✅ |
| 7 | **Estado de Terraform** | Qué recursos existen | S3 `eslabon-tfstate-881953411486` (versionado) | Versiones de S3 | `terraform init` | ✅ |
| 8 | **Dato crudo (bronze)** | Lo que llegó de cada fuente, tal cual, con manifiesto | S3 `eslabon-bronze-881953411486` (versionado + Object Lock 30 d) | Versiones; **falta copia fuera de AWS** | Lectura directa | ⚠️ hueco H-1 |
| 9 | **Dato curado y servido (silver/gold)** | Tablas limpias, features, señales | S3 (Parquet / Iceberg a validar) | **No se respalda: se regenera desde bronze + código** | Re-correr transformaciones | ✅ por diseño |
| 10 | **Registro de experimentos e intentos** | Cada corrida, gane o pierda (cuenta para el Deflated Sharpe) | Hoy: JSONL local configurable (`src/eslabon/validacion/registro.py`). Código listo (2026-10-22) para `s3://eslabon-bronze-881953411486/registry/intentos/` (un objeto por corrida, PUT condicional + SHA-256; `ESLABON_REGISTRO_INTENTOS`) y rol `eslabon-backtest-rol` en `infra/lab/backtest.tf`, **sin aplicar** | Bronze (versionado + Object Lock) cuando se aplique la etapa 1 | `reconstruir_conteo_por_familia` | 🟡 hueco H-2: falta aplicar |
| 11 | **Pre-registros de hipótesis** | La hipótesis antes de ver datos, inmutable | `docs/hipotesis/pre-registros/` (git, con hash en el registro) | CodeCommit + GitHub | `git clone` | ⏳ se crea con la primera |
| 12 | **Bitácora de Kike (F14)** | Tus observaciones con fecha | Hoy: `localStorage` del navegador | **Ninguno**: si se limpia el navegador, se pierde | — | 🔴 hueco H-3 |
| 13 | **Archivo provisional local** | Taiwán diario en la PC | `data/archivo/taiwan/` | Migrado a bronze el 2026-10-22 | Desde bronze | ⏳ retirar tarea local |
| 14 | **Llaves** | Alpaca, Tiingo, etc. | SSM Parameter Store (SecureString) | **No se respaldan a propósito**: se regeneran en el proveedor | Regenerar | ✅ |
| 15 | **Índice vectorial (futuro)** | Búsqueda semántica de docs, decisiones, lecciones | S3 Vectors | **Se regenera** desde las capas 1-5, 8 y 10 | Re-indexar | ⏳ etapa 4 |
| 16 | **Estado vivo (futuro)** | Precios del día, posiciones, kill switch | DynamoDB | Efímero: se vuelca a bronze al cierre | Desde bronze | ⏳ etapa 3 |
| 17 | **Modelos entrenados (futuro)** | Artefactos de ML | S3 + ficha en el registro (capa 10) | Versiones de S3; reproducibles con snapshot + commit + semilla | Re-entrenar | ⏳ |
| 18 | **Memoria personal de Claude** | Preferencias de Kike, detalles de la máquina | Directorio de memoria del usuario (solo esta PC) | Lo importante está duplicado en el repo | — | ✅ (no crítica) |
| 19 | **Conversaciones** | Lo hablado en cada chat | Transcripciones locales de Claude Code (se borran a los 30 días por defecto) | **No se respaldan**: lo decidido debe pasar a la capa 2 | — | ⚠️ hueco H-4 |

## Huecos y su corrección

| Hueco | Riesgo | Corrección | Cuándo |
|---|---|---|---|
| **H-1** Bronze solo en una cuenta y una región de AWS | Un error de cuenta o un borrado con permisos de admin | Copia mensual a otro proveedor (Backblaze B2 o Cloudflare R2, < 1 USD/mes) | Etapa 1-2 |
| **H-2** Registro de experimentos local | Perder el conteo de intentos invalida el Deflated Sharpe de todo lo que venga | Mover a `s3://…/registry/` append-only, versionado y con Object Lock; una línea por corrida con hash de configuración, snapshot de datos y commit | **Antes de la primera corrida real** (etapa 1) |
| **H-3** Bitácora en el navegador | Perder tus observaciones | Ya: exportar a `estado/bitacora/AAAA-MM.json` en git cada semana. Etapa 3: guardar por la API en DynamoDB + bronze | Ya / etapa 3 |
| **H-4** Decisiones habladas que no se registran | Que una sesión futura no sepa algo que acordamos | Ritual de cierre + hook `Stop` + revisar `DECISIONES.md` al final de cada sesión. Opcional: subir `cleanupPeriodDays` en la configuración de usuario para conservar transcripciones más tiempo | Ya |

## Reglas que protegen los años de conocimiento

1. **Solo crece:** decisiones, lecciones, registro de intentos y bronze nunca se borran ni se sobrescriben; se agregan
   versiones nuevas que reemplazan a las anteriores.
2. **Doble fecha:** todo dato y toda lección dice cuándo pasó y cuándo se supo.
3. **Evidencia o nada:** una lección sin experimento o fuente que la sostenga no entra.
4. **Lo derivado no se respalda, se regenera:** silver, gold, índices y vectores se reconstruyen desde lo original y
   el código. Así el respaldo se queda chico y barato.
5. **Dos remotos para todo lo de git** (CodeCommit + GitHub) y versiones + bloqueo para lo de S3.
6. **Revisión periódica de este mapa** en cada consejo de revisión (F15).
