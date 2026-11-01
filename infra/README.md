# Infraestructura de Eslabón — etapa 0 (Terraform)

Alta: 2026-10-22. Implementa la etapa 0 de la opción 1 (AWS serverless) de
[`docs/ARQUITECTURA-NUBE.md`](../docs/ARQUITECTURA-NUBE.md) §5: Terraform, control de gasto, bronze inmutable y el
archivador de Taiwán en Lambda.

**Cuenta:** SOLO `881953411486` (perfil `default` de AWS CLI, usuario KikeAdmin, `us-east-1`). El provider tiene
`allowed_account_ids`: si el perfil apuntara a otra cuenta, Terraform se niega. La cuenta es **compartida** con otros
proyectos de Kike (Arqia, club…): aquí nada es global salvo lo que se marca como *account-wide* abajo, y no hay SCP
ni denegaciones globales.

## Qué crea

| Carpeta | Recurso | Para qué |
|---|---|---|
| `bootstrap/` (estado local) | S3 `eslabon-tfstate-881953411486` + versionado, SSE-S3, bloqueo público, política solo-TLS, limpieza de versiones viejas a 90 días | Estado remoto de `lab/`. Bloqueo nativo de S3 (`use_lockfile`), sin DynamoDB |
| `lab/presupuesto.tf` | Budget `eslabon-mensual-50usd` filtrado por `user:proyecto$eslabon`; correo al 50/80/100 % real y 100 % pronosticado | Aviso de gasto |
| `lab/presupuesto.tf` | Budget Action al **120 %** real (`APPLY_IAM_POLICY`, automática) + política `eslabon-freno-gasto` (Deny `*`) + rol `eslabon-budgets-freno-rol` | Freno: adjunta la denegación SOLO a `eslabon-taiwan-archivador-rol`, `eslabon-scheduler-rol` y `eslabon-operador` |
| `lab/alertas.tf` | SNS `eslabon-alertas` + suscripción por correo | Destino de las alarmas de CloudWatch |
| `lab/bronze.tf` | S3 `eslabon-bronze-881953411486`: versionado, **Object Lock GOVERNANCE 30 días** por defecto, SSE-S3 con bucket key, bloqueo público, solo-TLS, deny de borrado/retención para los roles de cómputo, lifecycle | Capa bronze inmutable |
| `lab/taiwan.tf` | Lambda `eslabon-taiwan-archivador` (Python 3.12, arm64, 256 MB, 2 min, sin VPC, concurrencia reservada 1), log group 14 días, rol mínimo, EventBridge Scheduler (grupo `eslabon`, 08:00 y 20:00 `America/Mexico_City`), alarmas de errores y de "sin corridas en 24 h" → SNS | Archivador de Taiwán en la nube |
| `lab/operador.tf` | Rol `eslabon-operador` | Operar sin KikeAdmin: lee bronze/logs/métricas/SSM de Eslabón e invoca sus Lambdas. Sujeto al freno |
| `lab/ssm.tf` | `/eslabon/lab/bronze/bucket`, `/eslabon/lab/alertas/sns_topic_arn` (String, no secretos) | Ruta `/eslabon/` reservada; secretos irán en `/eslabon/<entorno>/secretos/...` |

Todo lleva `proyecto=eslabon`, `entorno=lab`, `gestionado_por=terraform`, `repo=radar-mercados`,
`responsable=kike` (`default_tags`) y `flujo=<nombre>` por recurso (`control-gasto`, `bronze`, `taiwan-ingresos`,
`orquestacion`, `operacion`, `plataforma`).

**Fuera de la etapa 0, a propósito:** Athena (etapa 1), VPC, NAT, EC2, OpenSearch, KMS de cliente, Secrets Manager.

### Código de la Lambda

`src/eslabon/conectores/taiwan/` (`archivador.py` = lógica, `handler.py` = Lambda) y `src/eslabon/escritores.py`
(`EscritorLocal` para pruebas, `EscritorS3` en Lambda). Es la misma lógica de `scripts/archivar/taiwan_ingresos.py`
(mismas 4 fuentes, reintentos, validación, sha256, idempotencia por día, detección de cambio) con el almacén
inyectado. Solo biblioteca estándar; boto3 viene en el runtime.

Llaves en bronze:

```
bronze/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z.json.gz                    crudo gzip; metadata sha256 (de los bytes crudos), filas, url
bronze/_manifiestos/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z.<ok|error>.json  un manifiesto por observación
```

`<fuente>/<dataset>` = `twse/t187ap05_L`, `twse/t187ap05_P`, `tpex/t187ap05_O`, `tpex/t187ap05_R`.

- **Un manifiesto por observación** (no un `manifiesto-AAAA-MM.jsonl`): en S3 no hay "append"; un JSONL mensual
  obligaría a leer-modificar-escribir el mismo objeto (riesgo de pisarse y una versión retenida nueva por corrida).
  Así cada objeto se escribe una sola vez con `PUT If-None-Match: *` (S3 rechaza si ya existe) y checksum SHA-256
  (obligatorio con Object Lock). Si dos escrituras caen en el mismo segundo, sufijo `_1`.
- **Detección de cambio:** el último `.ok.json` se encuentra con un LIST por mes hacia atrás (hasta 36 meses) y se
  compara su `sha256`. Si el contenido es igual y ya hay copia ese día, no se guarda otra (queda el manifiesto con
  `reutilizado: true`).
- Si alguna fuente falla, la función termina con excepción **después** de escribir todos los manifiestos → métrica
  `Errors` → alarma → SNS. Reintentos: 2 de Scheduler y 1 de Lambda asíncrona; son seguros porque es idempotente.
- La Lambda usa `TIMEOUT_S = 20` y 2 reintentos (el provisional usa 60 y 3) y no empieza ni reintenta una descarga
  si ya no le alcanza el tiempo.

Pruebas (sin red ni AWS, escritor y cliente S3 falsos):

```powershell
C:\Dev\radar-mercados\.venv\Scripts\python.exe -I -m unittest discover -s C:\Dev\radar-mercados\tests
```

### Empaquetado

`data "archive_file" "taiwan"` comprime `src/` en `infra/lab/build/taiwan-archivador.zip` (ignorado por git) en cada
`plan`, sin `__pycache__`, con modo de archivo fijo (`0644`) y fechas fijas: el zip es reproducible (mismo sha256 en
builds repetidos, verificado). Si el código no cambia, `source_code_hash` no cambia y la Lambda no se redepliega.
Ojo: si git convierte fines de línea (CRLF/LF) en otra máquina, el hash cambiará aunque el código sea el mismo.

## Costo mensual estimado (precios de [`docs/investigacion/13`](../docs/investigacion/13-precios-nube.md))

| Concepto | Cálculo | USD/mes |
|---|---|---|
| S3 bronze, almacenamiento | ~0.25-0.5 MB/día → < 0.2 GB el primer año × 0.023 | < 0.01 |
| S3 bronze, peticiones | 60 corridas × 4 fuentes × (2 PUT + 1-2 LIST) ≈ 1,000 × 0.005/1,000; GET despreciable | < 0.01 |
| S3 estado de Terraform | KB | ≈ 0 |
| Lambda arm64 | 60 × ~10 s × 0.25 GB = 150 GB-s (gratis hasta 400,000) | 0 |
| EventBridge Scheduler | 60 invocaciones (gratis hasta 14 M) | 0 |
| CloudWatch Logs | ~1 MB/mes × 0.50/GB, retención 14 días | < 0.01 |
| CloudWatch alarmas | 2 × 0.10 (las 10 gratis son por cuenta y probablemente ya las usan otros proyectos) | 0.20 |
| SNS correo | < 1,000 correos (gratis) | 0 |
| Budgets + acción | Budgets gratis; las acciones son gratis en los **primeros 2 budgets con acciones** de la cuenta. Hoy hay 1 (de otro proyecto): este sería el 2.º | 0 (si fuera el 3.º: 0.10/día ≈ 3.00) |
| SSM Standard, IAM, SSE-S3 | sin cargo | 0 |
| **Total** | | **≈ 0.20-0.25** (peor caso ≈ 3.25) |

### Ciclo de vida de bronze: ¿conviene Glacier?

Se pidió mandar versiones no actuales a Glacier Instant/IA a los 30 días y a Deep Archive a los 180. Evaluación:

- El código **nunca sobrescribe ni borra**, así que casi no habrá versiones no actuales: la regla es un seguro para
  accidentes, no un ahorro.
- Los objetos de Taiwán pesan ~60 KB en gzip. Glacier Instant Retrieval cobra **mínimo 128 KB** por objeto y 90 días
  mínimos; Deep Archive agrega ~40 KB de sobrecarga por objeto y 180 días mínimos; cada transición cuesta (0.02-0.05
  USD por 1,000). Para un objeto de 60 KB: en Standard cuesta ~0.0000014 USD/mes; la transición sola tarda más de un
  año en pagarse. **Mover objetos chicos sale más caro que dejarlos.**
- Por eso la regla está implementada como se pidió (30 días → `GLACIER_IR`, 180 → `DEEP_ARCHIVE`, nunca expira)
  pero **solo para objetos > 128 KB** (`object_size_greater_than = 131072`). Hoy no aplica a nada y no cuesta nada;
  servirá cuando lleguen crudos grandes (barras intradía en Parquet, PDFs).
- Las versiones actuales se quedan en Standard (con 0.2 GB/año el ahorro de cualquier otra clase es de centavos al
  año; ver la nota de Intelligent-Tiering en `investigacion/13` §1.1).

## Cómo aplicar (paso a paso)

Requisitos: Terraform ≥ 1.10 (hay 1.15.6), AWS CLI v2 con el perfil `default` = cuenta 881953411486.
Comprobar antes de todo:

```powershell
aws sts get-caller-identity --profile default --query Account --output text   # debe decir 881953411486
```

1. **Bootstrap (bucket del estado)** — estado local en `infra/bootstrap/terraform.tfstate` (ignorado por git; si se
   pierde, `terraform import aws_s3_bucket.estado eslabon-tfstate-881953411486` y demás):

   ```powershell
   terraform -chdir=infra/bootstrap init
   terraform -chdir=infra/bootstrap plan -out=tfplan      # 7 recursos
   terraform -chdir=infra/bootstrap apply tfplan
   ```

2. **Correo de alertas**: copia `infra/lab/terraform.tfvars.example` a `infra/lab/terraform.tfvars` (NO se versiona)
   con tu correo, o pásalo con `-var "correo_alertas=..."` en cada comando. No tiene valor por defecto a propósito.

3. **Lab**:

   ```powershell
   terraform -chdir=infra/lab init -reconfigure           # -reconfigure: el plan de revisión usó un backend local temporal
   terraform -chdir=infra/lab plan -out=tfplan            # 31 recursos
   terraform -chdir=infra/lab apply tfplan
   ```

4. **Confirmar el correo de SNS**: AWS manda "AWS Notification - Subscription Confirmation" a `correo_alertas`; hasta
   hacer clic, las alarmas no llegan. (Los avisos de Budgets no necesitan confirmación.)

5. **Activar la etiqueta de asignación de costos `proyecto`** (*account-wide*, ver abajo). Sin esto, el presupuesto
   filtrado por etiqueta **ve 0 USD** y ni las alertas ni el freno se disparan:

   ```powershell
   aws ce list-cost-allocation-tags --tag-keys proyecto --profile default --region us-east-1
   aws ce update-cost-allocation-tags-status --cost-allocation-tags-status TagKey=proyecto,Status=Active --profile default --region us-east-1
   ```

   O en la consola: Billing and Cost Management → Cost allocation tags → `proyecto` → Activate. Al 2026-10-22 la
   llave `proyecto` ya aparece en la cuenta como `Inactive` (la usan otros recursos), así que se puede activar de
   inmediato. Después de activarla, el gasto etiquetado tarda **hasta 24 h** en aparecer en Cost Explorer/Budgets, y
   solo cuenta desde la activación (no es retroactivo).

6. **Probar la Lambda a mano** (también apaga la alarma "sin corridas", que nace en ALARM porque aún no hay
   invocaciones):

   ```powershell
   aws lambda invoke --function-name eslabon-taiwan-archivador --payload "{}" --cli-binary-format raw-in-base64-out --profile default --region us-east-1 salida.json
   aws s3 ls s3://eslabon-bronze-881953411486/bronze/ --recursive --profile default --region us-east-1
   ```

   Si TWSE o TPEx bloquean las IP de AWS (pasa con algunos sitios), la invocación falla con HTTP 403 o sin respuesta y
   los manifiestos quedan como `.error.json`: en ese caso seguir con el archivador local y decidir alternativa.

7. **Convivencia con el archivador local**: la tarea `\radar-mercados\archivar-taiwan` de la PC sigue corriendo. Dejar
   ambos unos días, comparar sha256, y después (con OK de Kike) migrar `data/archivo/taiwan/` a bronze con un script
   aparte (mismas llaves; el manifiesto JSONL local se convierte a un manifiesto por observación) y retirar la tarea.

## Lo que es *account-wide* (y por qué)

| Qué | Por qué | Efecto en otros proyectos |
|---|---|---|
| Activar la etiqueta de costos `proyecto` | AWS Budgets solo filtra por etiquetas activadas en Billing; es la única forma de acotar el presupuesto y el freno a Eslabón en una cuenta compartida | Ninguno sobre permisos ni costo; solo hace visible `proyecto` en Cost Explorer y reportes para todos los recursos que la tengan |
| Contar como 2.º "budget con acciones" | Las acciones de Budgets son gratis solo en los primeros 2 por cuenta | Si otro proyecto agrega un 3.º, uno de ellos costará 0.10 USD/día |

Nada más es global: no hay SCP, ni denegaciones a usuarios, ni cambios a recursos que no empiecen con `eslabon`.

## Freno de gasto: cómo funciona y cómo quitarlo

- Al pasar el **120 %** del presupuesto (gasto real de recursos con `proyecto=eslabon`), Budgets asume
  `eslabon-budgets-freno-rol` y adjunta `eslabon-freno-gasto` (Deny `*`) a los 3 roles de Eslabón. La Lambda deja de
  poder escribir y Scheduler ya no puede invocarla. KikeAdmin y los roles de otros proyectos **no** se tocan.
- El rol de Budgets solo puede `iam:AttachRolePolicy`/`DetachRolePolicy` de **esa** política (condición
  `iam:PolicyARN`) sobre **esos** roles. Al agregar roles nuevos (Step Functions, Fargate), sumarlos a
  `local.roles_frenables` en `presupuesto.tf`.
- Quitar el freno: consola de Budgets → `eslabon-mensual-50usd` → Actions → *Reverse*, o
  `aws budgets execute-budget-action --account-id 881953411486 --budget-name eslabon-mensual-50usd --action-id <id> --execution-type REVERSE_BUDGET_ACTION --profile default`.
- Limitaciones (de AWS, no del código): Budgets actualiza el gasto unas 3 veces al día y con hasta ~24 h de retraso,
  así que el freno **no es instantáneo**; el filtro por etiqueta no ve costos sin etiqueta (los schedules de
  EventBridge no admiten etiquetas; impuestos y transferencia no se atribuyen). Para la etapa 0 eso es centavos.
- **Decisión pendiente para Kike:** el freno también detiene el archivador de Taiwán, cuyos días no se pueden
  recuperar. Cuesta centavos, así que una opción es sacarlo de `roles_frenables` y frenar solo lo caro que venga
  después (Fargate, Bedrock, GPU).

## Cómo destruir

`bootstrap/` y el bucket bronze tienen `prevent_destroy = true`: `terraform destroy` se niega a propósito (bronze
guarda datos que no se pueden volver a bajar).

- **Destruir todo menos bronze:** sacar bronze del estado y luego destruir el resto (el bucket queda vivo y fuera de
  Terraform; se puede reimportar):

  ```powershell
  terraform -chdir=infra/lab state rm aws_s3_bucket.bronze aws_s3_bucket_versioning.bronze aws_s3_bucket_object_lock_configuration.bronze aws_s3_bucket_server_side_encryption_configuration.bronze aws_s3_bucket_public_access_block.bronze aws_s3_bucket_ownership_controls.bronze aws_s3_bucket_lifecycle_configuration.bronze aws_s3_bucket_policy.bronze
  terraform -chdir=infra/lab destroy
  ```

- **Destruir también bronze (se pierde la historia):** Object Lock GOVERNANCE impide borrar cada versión durante 30
  días desde que se escribió, y el bucket no se puede borrar si tiene versiones. Opciones: (a) esperar 30 días desde la
  última escritura (después de pausar el schedule) y borrar las versiones; o (b) borrar ya con
  `s3:BypassGovernanceRetention` (KikeAdmin lo tiene como administrador; los roles de Eslabón lo tienen negado):
  `aws s3api delete-object --bucket eslabon-bronze-881953411486 --key <llave> --version-id <id> --bypass-governance-retention`
  para cada versión y marcador de borrado. Luego quitar `prevent_destroy` de `bronze.tf` y correr `destroy`.
- **Estado:** al final, `bootstrap/` igual: vaciar el bucket de estado (versiones incluidas), quitar
  `prevent_destroy` y `terraform -chdir=infra/bootstrap destroy`.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Object Lock: no se puede borrar nada de bronze por 30 días; `destroy` falla con objetos | Es el objetivo (inmutabilidad). `prevent_destroy` + procedimiento de arriba |
| Cuenta compartida (ARQUITECTURA-NUBE §7 recomendaba una cuenta aislada) | Freno acotado a roles `eslabon-*`, `allowed_account_ids`, prefijo `eslabon-` en todo; nada global salvo la etiqueta |
| El presupuesto no ve gasto hasta activar la etiqueta y esperar ~24 h | Paso 5; mientras tanto el gasto esperado es < 1 USD |
| TWSE/TPEx podrían bloquear IP de nube | Paso 6; el archivador local sigue de respaldo hasta validar |
| El freno detiene también el archivador (pérdida de días de Taiwán) | Decisión pendiente (arriba) |
| Alarma "sin corridas" en ALARM al nacer | Invocar a mano tras el apply (paso 6) |
| El correo queda en el estado de Terraform (la variable es `sensitive` en pantalla, no en el estado) | Estado cifrado, privado, solo-TLS; nunca en git |
| Retención por defecto con PUT sin checksum falla | El escritor siempre manda `ChecksumAlgorithm=SHA256` |
| boto3 del runtime sin `IfNoneMatch` | El escritor cae a HEAD + PUT (seguro con concurrencia 1) |

---

# Etapa 1 — datos de precios (Alpaca, Tiingo), silver, Athena y spike de S3 Tables

Alta: 2026-10-22. **Escrita y planeada, NO aplicada.** Implementa la etapa 1 de `docs/ARQUITECTURA-NUBE.md` §5:
ingesta diaria y carga histórica de barras crudas + acciones corporativas, silver mínimo en Parquet, Athena y el
spike de S3 Tables. Más el registro de intentos en bronze (hueco H-2 de `docs/PERSISTENCIA.md`).

## Qué crea (plan `tfplan-etapa1`: 41 por agregar, 6 cambios en sitio, 1 reemplazo)

| Archivo | Recurso | Para qué |
|---|---|---|
| `silver.tf` | S3 `eslabon-silver-881953411486` (versionado, SSE-S3, bloqueo público, solo-TLS; versiones viejas expiran a 30 días; `athena/resultados/` a 7 días; `spike/` a 30) + SSM `/eslabon/lab/silver/bucket` | Silver (derivado, se reescribe) fuera del bucket con Object Lock |
| `etapa1_lambdas.tf` | Lambdas `eslabon-alpaca-conector`, `eslabon-tiingo-conector` (256 MB, 15 min) y `eslabon-silver-transformador` (1 GB, 15 min, capas AWS SDK for pandas + `eslabon-silver-deps`); arm64, sin VPC, concurrencia reservada 1, logs 14 días, un rol mínimo por Lambda, alarma de errores → SNS | Ingesta y transformación |
| `etapa1_programaciones.tf` | Rol `eslabon-scheduler-etapa1-rol` + 4 programaciones en el grupo `eslabon`, **todas `DISABLED`** | Ver horarios abajo |
| `athena.tf` | Workgroup `eslabon` (tope **1 GB por consulta**, resultados en `s3://eslabon-silver-…/athena/resultados/`, configuración forzada) + Glue database `eslabon` + tablas `barras_diarias` y `acciones_corporativas` con **partition projection** (`fuente` enum, `anio` 1990-2040), sin crawlers | Consultas SQL sobre silver |
| `backtest.tf` | Rol `eslabon-backtest-rol` (asumible desde la cuenta, ECS o Lambda) + SSM `/eslabon/lab/registro/intentos` | **Único** rol que escribe `registry/intentos/` del bucket bronze (append-only); lee silver y usa Athena |
| `spike_s3tables.tf` | Table bucket `eslabon-spike-tablas` + namespace `eslabon_spike` detrás de `habilitar_spike_s3tables = false` | No se crea por defecto |

Permisos (mínimo privilegio): cada conector escribe/lee SOLO `bronze/<fuente>/`, `bronze/_manifiestos/<fuente>/`,
`bronze/_contenido/<fuente>/` y `bronze/_estado/<fuente>/`; lee SOLO sus parámetros SSM (`/eslabon/lab/alpaca/key_id`,
`/eslabon/lab/alpaca/secret` o `/eslabon/lab/tiingo/token`) y descifra con `kms:Decrypt` condicionado a
`kms:ViaService = ssm` y al ARN de esos parámetros. Silver lee los prefijos de precios de bronze y escribe solo
`silver/` del bucket silver. Ningún rol de cómputo puede borrar en bronze (política del bucket).

**Cambios a recursos existentes** (revisados en el plan; lo único que se destruye es la suscripción vieja):

| Recurso | Cambio | Por qué |
|---|---|---|
| `aws_budgets_budget_action.freno` + `aws_iam_role_policy.budgets_freno` | +5 roles en `roles_frenables` | El freno también detiene la etapa 1 |
| `aws_s3_bucket_policy.bronze` | +4 patrones en "RolesDeComputoNoBorran" (`alpaca-*`, `tiingo-*`, `silver-*`, `backtest-*`) | Los roles nuevos tampoco pueden borrar ni saltar la retención |
| `aws_budgets_budget.mensual` | Correo de las notificaciones → `tmle0506@gmail.com` | Pedido de Kike (PROGRESS) |
| `aws_sns_topic_subscription.alertas_correo` | **Reemplazo** (destroy + create): cambiar `endpoint` obliga a recrear | Mismo cambio de correo. Se borra la suscripción vieja (kikeaws0506, nunca confirmada). Kike ya creó una a mano a tmle0506: SNS regresa la misma si el correo coincide; si quedan dos, borrar la manual |
| `aws_lambda_function.taiwan` | Solo `source_code_hash` | El zip de Taiwán ahora excluye los módulos que no usa (misma lógica); desde aquí, cambios en otros módulos ya no lo redespliegan |
| `aws_iam_role_policy.scheduler` | Aparece como "known after apply" | Artefacto: su documento depende de la Lambda de Taiwán, que cambia; el contenido resultante es idéntico |

## Horarios (America/New_York, lunes a viernes; nacen apagados)

| Programación | Cuándo | Qué |
|---|---|---|
| `eslabon-alpaca-diario` | 18:30 | Barras 1Day de las últimas ~2 semanas (captura correcciones), 1Min de SPY/QQQ del día, acciones corporativas de −10 a +90 días |
| `eslabon-tiingo-diario` | 18:40, 19:40, 20:40 | ~72 tickers en tandas de ≤ 45 (cuota por hora); la 3.ª normalmente no gasta nada |
| `eslabon-fred-diario` | 18:15 | FRED: 11 series, últimos 30 días tal como se conocen hoy (`estado_programacion_fred`, ver "FRED y precios antes de 2016") |
| `eslabon-banxico-diario` | 18:20 | FIX de los últimos 10 días (`estado_programacion_banxico`, ver "SEC, Banxico y OpenFIGI") |
| `eslabon-openfigi-semanal` | Lunes 18:25 | Foto de identidad de los 72 tickers + GOOG (`estado_programacion_openfigi`) |
| `eslabon-sec-diario` | 22:30 | Submissions y documentos nuevos de la última semana (`estado_programacion_sec`); silver lo toma al día siguiente |
| `eslabon-sec-historico` | cada 20 min | Solo durante la carga histórica de SEC (`estado_backfill_sec`) |
| `eslabon-silver-diario` | 21:00 | Bronze → silver incremental (precios y `macro_diaria`) |
| `eslabon-tiingo-historico` | cada 65 min | Solo durante la carga histórica (`estado_backfill_tiingo`) |

## Costo mensual estimado (precios de `docs/investigacion/13`)

| Concepto | Cálculo | USD/mes |
|---|---|---|
| S3 almacenamiento | Histórico ~60-80 MB gzip (casi todo 1Min de SPY/QQQ) + ~3 MB/mes; silver < 50 MB | < 0.01 |
| S3 peticiones | ~400 PUT/día de Tiingo (dato + índice + manifiesto + estado + cuota) + Alpaca/silver ≈ 10 k PUT/mes × 0.005/1k + GET/LIST | ≈ 0.05-0.08 |
| Lambda | ~3,000 GB-s/mes (gratis hasta 400 k GB-s, compartidos con la cuenta; si ya se usan: × 0.0000133) | 0-0.04 |
| CloudWatch | 3 alarmas × 0.10 + logs < 10 MB | ≈ 0.31 |
| Athena | Mínimo 10 MB por consulta (0.00005 USD); tope 1 GB = 0.005 USD | ≈ 0 |
| Glue Data Catalog, Scheduler, SSM Standard SecureString, llave `aws/ssm` | Dentro de gratuitos | 0 |
| **Total etapa 1** | | **≈ 0.40-0.45** (con la etapa 0: ≈ 0.65-0.70) |

Carga histórica (una vez): ~600 peticiones a Alpaca y ~72 a Tiingo, ~2,500 PUT → < 0.02 USD.

## Empaquetado (medido el 2026-10-22)

| Pieza | Tamaño | Cómo |
|---|---|---|
| Código (`build/eslabon-etapa1.zip`) | 38 KB | `archive_file` de `src/` sin backtest/estrategias/riesgo/validacion/datos/taiwan; modo y fechas fijas (reproducible) |
| Capa propia `eslabon-silver-deps` | 0.67 MB zip / 1.6 MB | `scripts/empaquetar/capa_silver.py`: wheels `py3-none-any` para arm64/cp312 con versiones y **hashes fijos** (`requirements-capa-silver.txt`), sin `.pyc`, sin `bin/` ni `RECORD` |
| Capa administrada AWS SDK for pandas v31 | 55.7 MB zip / 191.7 MB | pandas 3.0.5, numpy 2.5.1, pyarrow 24.0.0 (la mantiene AWS) |
| DuckDB 1.5.6 arm64 (descartado en Lambda) | 19.5 MB / 55.2 MB | Con la capa administrada quedaría en ~247 MB de 250: sin margen. Silver escribe con pyarrow; DuckDB se usa en la PC |

**Antes de `plan` en otra máquina** hay que correr `.venv\Scripts\python.exe -I scripts\empaquetar\capa_silver.py`
(si falta `build/capa-silver/`, el plan falla con error claro).

## Pasos para Kike (en orden)

1. **Revisar el plan** (ya generado): `terraform -chdir=infra/lab show tfplan-etapa1` (resumen arriba).
2. **Aplicarlo** con tu OK (a los agentes los frena el hook): el comando de apply de Terraform sobre `tfplan-etapa1`
   en `infra/lab`, igual que en la etapa 0.
3. **Cargar las llaves en SSM** (tú, nunca un agente; no quedan en el historial de PowerShell):

   ```powershell
   function Poner-Secreto($nombre) {
     $s = Read-Host "Valor para $nombre" -AsSecureString
     $v = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
     aws ssm put-parameter --name $nombre --type SecureString --value $v --overwrite --profile default --region us-east-1 | Out-Null
     Remove-Variable v
   }
   Poner-Secreto /eslabon/lab/alpaca/key_id      # llaves de la cuenta PAPER de Alpaca
   Poner-Secreto /eslabon/lab/alpaca/secret
   Poner-Secreto /eslabon/lab/tiingo/token
   aws ssm describe-parameters --parameter-filters "Key=Name,Option=BeginsWith,Values=/eslabon/lab/" --profile default --region us-east-1 --query "Parameters[].[Name,Type]" --output table
   ```

4. **Prueba chica** (1 símbolo, modo diario):

   ```powershell
   aws lambda invoke --function-name eslabon-alpaca-conector --payload '{\"simbolos\":[\"SPY\"]}' --cli-binary-format raw-in-base64-out --profile default --region us-east-1 salida.json; Get-Content salida.json
   aws lambda invoke --function-name eslabon-tiingo-conector --payload '{\"simbolos\":[\"SPY\"]}' --cli-binary-format raw-in-base64-out --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

5. **Carga histórica** (de `historico_desde` = 2016-01-01 hasta ayer; tiempos abajo). Alpaca: invocar hasta que la
   respuesta diga `"completo": true` (cada invocación sigue donde quedó):

   ```powershell
   aws lambda invoke --function-name eslabon-alpaca-conector --payload '{\"modo\":\"historico\"}' --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

   Tiingo: lo mismo con `eslabon-tiingo-conector`, dos veces separadas por **más de una hora** (o prender
   `-var "estado_backfill_tiingo=ENABLED"` y apagarlo cuando el log diga completo).
6. **Silver**: invocar `eslabon-silver-transformador` con `{"reconstruir":true}` y revisar el reporte en
   `s3://eslabon-silver-881953411486/silver/_calidad/` (rechazos por día sin sesión, huecos por ticker, errores).
7. **Athena** (workgroup `eslabon`):
   `SELECT fuente, count(*), min(fecha), max(fecha) FROM eslabon.barras_diarias GROUP BY fuente;` y comparar
   `acciones_corporativas` de Alpaca contra Tiingo (segunda fuente de ajustes).
8. **Prender las programaciones**: `terraform -chdir=infra/lab plan -var "correo_alertas=tmle0506@gmail.com" -var "estado_programaciones_etapa1=ENABLED" -out=tfplan`
   → revisar (solo cambian 3 schedules) → aplicar.
9. **Registro de intentos** (H-2): para backtests, asumir `eslabon-backtest-rol` y definir
   `ESLABON_REGISTRO_INTENTOS=s3://eslabon-bronze-881953411486/registry/intentos/`
   (`RegistroIntentos.desde_entorno()`); el N por familia se rehace con `reconstruir_conteo_por_familia`.

## Carga histórica: tandas y tiempos con los límites gratuitos

| Fuente | Límite | Volumen (72 tickers, 2016-01-01 → ayer) | Tandas | Tiempo |
|---|---|---|---|---|
| Alpaca 1Day | 200/min (usamos 180) | ~196 k barras / 10,000 por página ≈ 20 páginas | 1 invocación | < 1 min |
| Alpaca acciones corporativas | ídem | 2 trozos de 40 símbolos, pocas páginas | ídem | segundos |
| Alpaca 1Min SPY+QQQ (SIP; incluye pre y post mercado) | ídem | ~2 × 2,700 sesiones × ~900 barras ≈ 4.9 M barras ≈ 490 páginas | 1-2 invocaciones de 15 min (reanuda por `page_token`) | ~10-20 min (el cuello es la descarga, no el límite) |
| Tiingo EOD | **50/h, 1,000/día, 500 símbolos/mes** (usamos 45/h, 900/día, 450/mes) | 72 peticiones (1 por ticker con todo el rango) | 2 tandas (45 + 27) | **~1 h 05 min** |

La cuota de Tiingo vive en `bronze/_estado/tiingo/_cuota/` (marcas de las últimas 24 h y símbolos del mes), así que
se respeta aunque se invoque a mano. Los 72 símbolos usan el 15 % de los 500 únicos del mes; el diario usa los mismos.

## Spike de S3 Tables (Iceberg contra Parquet + manifiesto)

Procedimiento: (1) `plan` con `-var "habilitar_spike_s3tables=true"` y aplicarlo con tu OK; (2) instalar
`pyiceberg[pyarrow]` en el `.venv`; (3) `scripts/spike/s3tables_prueba.py --confirmar --table-bucket-arn …` (escribe 3
commits, lee el snapshot 1, mide objetos y costo; reporte en `data/spike/`); (4) leer el mismo snapshot desde Athena y
DuckDB (`iceberg_scan`); (5) `--borrar-tabla` y volver a `habilitar_spike_s3tables=false`. Costo < 0.10 USD.

**Criterio de decisión** (se registra en `docs/DECISIONES.md` junto con el reporte):

| Pregunta | Iceberg/S3 Tables si… | Parquet + manifiesto si… |
|---|---|---|
| Time travel | pyiceberg, Athena y DuckDB leen el mismo snapshot | Alguno falla o exige trucos |
| Costo a 3 años | objetos monitoreados + compactación < 2 USD/mes | Se dispara por archivos chicos (escrituras diarias) |
| Escritura desde Lambda | pyiceberg + pyarrow caben (< 250 MB) o la imagen de contenedor no complica | No caben y la imagen no vale la pena |
| Operación | Compactación administrada sin intervención | Hay que mantener snapshots a mano |

Mientras tanto, silver ya es reproducible sin Iceberg: cada fila trae `sha256_origen`/`archivo_origen`, bronze
guarda todas las observaciones y el bucket silver es versionado.

## Riesgos de la etapa 1

| Riesgo | Mitigación |
|---|---|
| Forma de respuesta de Alpaca/Tiingo distinta a la documentada | El conector valida y deja `.error.json` sin perder el crudo bueno; las pruebas usan las formas documentadas (catálogo V22). La primera corrida es la prueba chica (paso 4) |
| Aviso de límite de Tiingo con HTTP 200 (forma NO VERIFICADA) | Si el cuerpo trae `detail` con "allocation/limit" se trata como 429 y la tanda se detiene |
| Universo con sesgo de selección (D-019) | Marcado en `config/universo_etapa1.json`; sirve para ingesta, no para elegir qué probar |
| Tickers inexistentes en una fuente (p. ej. SKHY en Tiingo) | Quedan en `fallidos` del estado + alarma una sola vez; se corrigen en el universo con fecha |
| SIP gratis no deja pedir los últimos 15 min | El fin de cada rango se recorta a "ahora − 16 min"; la corrida es a las 18:30 |
| Silver reescribe Parquet por año | Bucket versionado (30 días) y regenerable desde bronze (`reconstruir`) |
| La capa administrada cambia de versión | ARN fijo en `capa_awssdkpandas_arn` (v31); subirla es un cambio revisado |
| El freno ahora también detiene la ingesta diaria | Igual que Taiwán (P-11), pero los días de precios sí se recuperan con la carga incremental |

## FRED y precios antes de 2016 (carril de fuentes, D-029)

Alta: 2026-10-23. **Escrito y validado (`terraform validate` OK), NO planeado ni aplicado.** Detalle de la fuente en
[`docs/investigacion/17-fred.md`](../docs/investigacion/17-fred.md).

### Qué cambia en Terraform

| Archivo | Recurso | Para qué |
|---|---|---|
| `etapa1_lambdas.tf` | Lambda `eslabon-fred-conector` (256 MB, 15 min, arm64, concurrencia 1) como una entrada más de `local.etapa1`: log group, rol `eslabon-fred-conector-rol`, política mínima (escribe/lee solo `bronze/fred/`, `_manifiestos/fred/`, `_contenido/fred/`, `_estado/fred/`; lee solo `/eslabon/lab/fred/api_key`; `kms:Decrypt` solo vía SSM y solo ese ARN), alarma de errores → SNS | Ingesta macro |
| `etapa1_lambdas.tf` | Silver lee además `bronze/fred/*` y `bronze/_manifiestos/fred/*` | Tabla `macro_diaria` |
| `etapa1_programaciones.tf` | `eslabon-fred-diario`, 18:15 ET L-V, **`DISABLED`** (`var.estado_programacion_fred`) | Foto diaria |
| `athena.tf` | Tabla Glue `macro_diaria` con partition projection (`serie` enum de `config/fred_series.json`) | SQL sobre macro |
| `presupuesto.tf` | +1 rol en `roles_frenables` y patrón `eslabon-fred-*` en `arns_roles_eslabon` (la política de bronze también le niega borrar) | El freno también lo detiene |

Plan esperado (estimado, NO corrido): ~8 por agregar (Lambda, rol, política, log group, invoke config, alarma,
schedule, tabla Glue) y cambios en sitio en: código de las 3 Lambdas de etapa 1 (zip nuevo), política de silver,
política del scheduler de etapa 1, política del bucket bronze, acción y política del freno. **Nada se destruye**; si el
plan muestra un destroy, no aplicar y avisar.

Costo: **≈ 0.11 USD/mes** (casi todo es la alarma; ver `17-fred.md` §6). La carga pre-2016 de Tiingo usa la cuota
gratuita que ya existe (sin costo de API) y < 0.02 USD de S3.

### Pasos para Kike (en orden)

1. **Crear la llave de FRED** (gratis): entra a <https://fredaccount.stlouisfed.org/login>, crea tu cuenta, ve a
   *API Keys* → *Request API Key*, describe el uso ("investigación personal, sin publicación") y copia la llave
   (32 caracteres en minúsculas).
2. **Guardarla en SSM tú mismo** (nunca un agente; no queda en el historial). Con la función `Poner-Secreto` de la
   etapa 1 (paso 3 de arriba):

   ```powershell
   Poner-Secreto /eslabon/lab/fred/api_key
   ```

   o directo (te pide el valor sin mostrarlo):

   ```powershell
   $s = Read-Host "Llave de FRED" -AsSecureString
   $v = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
   aws ssm put-parameter --name /eslabon/lab/fred/api_key --type SecureString --value $v --overwrite --profile default --region us-east-1 | Out-Null
   Remove-Variable v, s
   aws ssm describe-parameters --parameter-filters "Key=Name,Values=/eslabon/lab/fred/api_key" --profile default --region us-east-1 --query "Parameters[].[Name,Type]" --output table
   ```

3. **Plan y apply** (con tu OK; antes, `scripts\empaquetar\capa_silver.py` si `build/capa-silver/` no existe):

   ```powershell
   terraform -chdir=infra/lab plan -var "correo_alertas=tmle0506@gmail.com" -out=tfplan-fred
   terraform -chdir=infra/lab show tfplan-fred   # revisar: ~8 por agregar, nada destruido
   ```

   y aplicar `tfplan-fred` como en las etapas anteriores.
4. **Prueba chica de FRED** (1 serie, foto de hoy):

   ```powershell
   aws lambda invoke --function-name eslabon-fred-conector --payload '{\"series\":[\"DGS10\"]}' --cli-binary-format raw-in-base64-out --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

5. **Carga histórica de FRED** (todas las series, todos los vintages; ~20-100 peticiones, cabe en una invocación;
   si la respuesta no dice `"completo": true`, repetir y sigue donde quedó):

   ```powershell
   aws lambda invoke --function-name eslabon-fred-conector --payload '{\"modo\":\"historico\"}' --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

6. **Carga de precios antes de 2016 (Tiingo).** Primero saca la lista de tickers que ya existían en enero de 2016 (los
   que empezaron después no tienen nada antes y solo gastarían cuota):

   ```powershell
   C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\pre2016.py --lista-backfill
   ```

   Imprime el evento (`{"modo":"historico","desde":"2000-01-01","hasta":"2016-01-29","simbolos":[...]}`). Guárdalo
   en `evento.json` e invoca dos veces separadas por **más de una hora** (45 peticiones/h; ~72 tickers = 2 tandas),
   **fuera de 18:40-20:40 ET** para no competir con el diario (comparten la cuota guardada en
   `bronze/_estado/tiingo/_cuota/`):

   ```powershell
   aws lambda invoke --function-name eslabon-tiingo-conector --payload file://evento.json --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

   Sin `simbolos`, el payload `{"modo":"historico","desde":"2000-01-01","hasta":"2016-01-29"}` pide los 72; los que no
   existían pueden quedar como fallidos (404) y disparar la alarma una vez: es esperado.
7. **Silver**: invocar `eslabon-silver-transformador` con `{}` (incremental: entran los años 2000-2015 de Tiingo y
   `macro_diaria`). Revisar `s3://eslabon-silver-881953411486/silver/_calidad/`: en el de precios,
   `cobertura_fuentes.periodos_fuente_unica` debe listar 2000-2015 como solo Tiingo; en el `_macro.json`,
   `imposibles` debe ser 0 y `series_con_revisiones` dice cuáles se revisan.
8. **Cuadres** (solo SELECT en Athena):

   ```powershell
   C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\pre2016.py
   C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\fred.py
   ```

   Criterios: empalme ene-2016 Tiingo vs Alpaca >= 99 % de cierres < 0.5 % (como L-014); saltos > 25 % pre-2016 se
   revisan a mano (L-016, no se borran solos); DGS10 vs IEF con correlación <= -0.70; T10Y2Y vs DGS10 - DGS2 >= 95 %
   con |dif| <= 0.02; 0 filas point-in-time imposibles. Reportes en `data/cuadres/` (no van a git).
9. **Prender el diario de FRED** cuando los cuadres pasen:
   `terraform -chdir=infra/lab plan -var "correo_alertas=tmle0506@gmail.com" -var "estado_programaciones_etapa1=ENABLED" -var "estado_programacion_fred=ENABLED" -out=tfplan`
   → revisar (solo cambia el schedule) → aplicar.

### Advertencias

- **Sesgo de selección (L-010):** extender hacia atrás el universo de HOY agrava el sesgo en acciones individuales
  (sabemos quién sobrevivió y ganó). Los ETFs de referencia (SPY, sectores, TLT, IEF, HYG...) son la parte sana de la
  historia 2000-2015; para acciones individuales sirve solo como contexto, nunca para elegir qué probar.
- **Fuente única antes de 2016:** Alpaca empieza en 2016; esas barras no están cuadradas contra otra fuente (lo dice
  el reporte de calidad). SMCI fuera de Nasdaq (L-013) y episodios parecidos pueden esconderse ahí.
- **ICE BofA y Cboe tienen copyright:** uso interno; esas cifras no salen de la cuenta ni van a otros proveedores.
- **FRED a las 4:16 pm ET:** un valor con `realtime_start = D` no se conocía al cierre de D; para señales al cierre
  usar el vintage de D-1.

## SEC, Banxico y OpenFIGI (D-029)

Alta: 2026-11-01. **Escrito y validado (`terraform validate` OK), NO planeado ni aplicado.** Fuentes, conteos y reglas
point-in-time en [`docs/investigacion/21-sec-banxico-openfigi.md`](../docs/investigacion/21-sec-banxico-openfigi.md).

### Qué cambia en Terraform

| Archivo | Recurso | Para qué |
|---|---|---|
| `etapa1_lambdas.tf` | 3 entradas más en `local.etapa1`: `eslabon-sec-conector` (512 MB, 15 min), `eslabon-banxico-conector` y `eslabon-openfigi-conector` (256 MB, 5 min), arm64, concurrencia 1. Cada una: log group, rol propio, política mínima (solo su prefijo de bronze y su parámetro SSM; SEC sin SSM ni KMS), alarma de errores → SNS | Ingesta |
| `etapa1_lambdas.tf` | Silver lee además `bronze/{sec,banxico,openfigi}/*` y sus manifiestos | Tablas nuevas |
| `etapa1_programaciones.tf` | `sec-diario`, `sec-historico`, `banxico-diario`, `openfigi-semanal`, todas **`DISABLED`** | Programación |
| `athena.tf` | Tablas `sec_filings`, `sec_hechos_xbrl`, `sec_form4` (proyección por `ticker`) e `identidad_valores`; `macro_diaria` suma `DEXMXUS`, `SF43718` y `SF60653` a su enum | SQL |
| `presupuesto.tf` | +3 roles en `roles_frenables` y 3 patrones en `arns_roles_eslabon` | El freno también los detiene |

Plan esperado (estimado, NO corrido): ~**26 por agregar** (3 × Lambda, rol, política, log group, invoke config, alarma = 18; 4
schedules; 4 tablas Glue), y cambios en sitio en: código de todas las Lambdas de etapa 1 (zip nuevo), entorno de FRED
(`fred-v3`), tabla `macro_diaria`, política de silver y del scheduler, bucket bronze, acción y política del freno. **Nada se destruye**;
si el plan muestra un destroy, no aplicar y avisar.

Costo: **≈ 0.35-0.40 USD/mes** + **≈ 0.55-0.70 USD una sola vez**.

### Pasos para Kike (en orden)

El orden importa: primero el código (el `apply`), después invocar (L-028). Las llaves ya están en SSM y probadas
(`/eslabon/lab/banxico/token`, `/eslabon/lab/openfigi/api_key`, 2026-11-01); SEC no usa llave.

1. **Plan y apply** (con tu OK; antes, `scripts\empaquetar\capa_silver.py` si `build/capa-silver/` no existe):

   ```powershell
   terraform -chdir=infra/lab plan -var "correo_alertas=tmle0506@gmail.com" -out=tfplan-fuentes
   terraform -chdir=infra/lab show tfplan-fuentes   # revisar: nada destruido, schedules nuevos en DISABLED
   ```

   Si ya tienes prendidas programaciones de etapa 1 o FRED, repite aquí sus `-var` para no apagarlas. Aplicar `tfplan-fuentes`
   como en las etapas anteriores.
2. **Pruebas chicas** (una petición o pocas; revisa `"completo": true` y `"fallidos": {}`). Banxico confirma la forma de respuesta:

   ```powershell
   aws lambda invoke --function-name eslabon-banxico-conector --payload '{}' --cli-binary-format raw-in-base64-out --profile default --region us-east-1 salida.json; Get-Content salida.json
   aws lambda invoke --function-name eslabon-openfigi-conector --payload '{}' --cli-binary-format raw-in-base64-out --profile default --region us-east-1 salida.json; Get-Content salida.json
   aws lambda invoke --function-name eslabon-sec-conector --payload '{\"simbolos\":[\"NVDA\"]}' --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

3. **Cargas históricas chicas** (Banxico ~8 peticiones; `DEXMXUS` de FRED para el cuadre, ~2-4 peticiones; OpenFIGI no tiene histórico):

   ```powershell
   aws lambda invoke --function-name eslabon-banxico-conector --payload '{\"modo\":\"historico\"}' --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   aws lambda invoke --function-name eslabon-fred-conector --payload '{\"modo\":\"historico\",\"series\":[\"DEXMXUS\"]}' --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

4. **Carga histórica de SEC** (25,771 peticiones a 2/s, ~19 tandas, **~6 horas**, sin intervención):

   ```powershell
   terraform -chdir=infra/lab plan -var "correo_alertas=tmle0506@gmail.com" -var "estado_backfill_sec=ENABLED" -out=tfplan-sec   # + tus otros -var; solo cambia un schedule
   ```

   Aplicar. Revisar avance con el log de `eslabon-sec-conector`; cuando diga `"completo": true`, **apagarlo** con el mismo plan
   sin ese `-var`. Si suena la alarma por un 403 de la SEC, el schedule sigue pidiendo 1 petición por tanda: apágalo y avisa; no se
   insiste, no se cambia IP. Alternativa a mano: invocar 19 veces con `{\"modo\":\"historico\"}`.
5. **Silver** (`sec` tarda varias invocaciones la primera vez; repite hasta `"pendientes": []`):

   ```powershell
   aws lambda invoke --function-name eslabon-silver-transformador --payload '{\"tablas\":[\"macro\",\"banxico\",\"identidad\"]}' --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   aws lambda invoke --function-name eslabon-silver-transformador --payload '{\"tablas\":[\"sec\"]}' --cli-binary-format raw-in-base64-out --cli-read-timeout 960 --profile default --region us-east-1 salida.json; Get-Content salida.json
   ```

6. **Cuadres** (solo SELECT en Athena):

   ```powershell
   C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\identidad.py
   C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\banxico.py
   C:\Dev\radar-mercados\.venv\Scripts\python.exe -I scripts\cuadres\sec.py
   ```

   Criterios: 72 de 72 mapeados o motivo por cada faltante; COHR = CIK 820318 con filings previos a 2022-07 como II-VI; GOOGL y GOOG
   con ShareClassFIGI distintos; FIX vs DEXMXUS >= 98 % con |dif| <= 1 %; para pagos = FIX de 2 días hábiles antes >= 99 %; FIX
   nunca conocido el mismo día; XBRL vs 10-K de NVDA y MSFT con diferencia 0; Form 4 sin presentación antes de la operación (cada caso
   se revisa a mano, L-016, no se borra); `filed` = fecha del filing. Reportes en `data/cuadres/` (no van a git).
7. **Prender lo diario** cuando los cuadres pasen:

   ```powershell
   terraform -chdir=infra/lab plan -var "correo_alertas=tmle0506@gmail.com" -var "estado_programacion_sec=ENABLED" -var "estado_programacion_banxico=ENABLED" -var "estado_programacion_openfigi=ENABLED" -out=tfplan   # + tus otros -var
   ```

   Revisar (solo cambian 3 schedules) → aplicar.

### Advertencias

- **`acceptanceDateTime` del JSON no se usa** (L-029). Para un backtest: `conocido_desde`.
- **Solo las 31 acciones del núcleo** en SEC; los 41 ETFs no. SEC cubre filings desde 2016-01-01 en Form 4 y encabezados; lo anterior se puede pedir con `{\"modo\":\"historico\",\"desde\":\"AAAA-MM-DD\"}`.
- **`identidad_valores` no sabe del pasado** (`valid_from` = primera foto). Para el pasado: `nombre_en_filing` en `sec_filings`.
- **TSM sin Form 4 antes de 2026-03-24:** ausencia de datos, no ausencia de operaciones.
- **FIX:** `realtime_start` = DOF (P-14, pendiente de Kike). Si se cambia: `REGLA_PUBLICACION` y `{\"reconstruir\":true,\"tablas\":[\"banxico\"]}`.
- **Silver diario tarda más:** SEC va al final y corta a tiempo; si deja `pendientes`, la corrida del día siguiente sigue.
- **Sesgo de selección (L-010):** el universo se armó en 2026; los Form 4 y XBRL de estas empresas no sirven para elegir qué probar.
