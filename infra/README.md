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
