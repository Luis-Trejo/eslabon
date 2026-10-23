# Flujo taiwan-ingresos: Lambda que archiva el reporte mensual de ingresos de TWSE/TPEx en bronze
# (versión nube de scripts/archivar/taiwan_ingresos.py). Código: src/eslabon/conectores/taiwan/.

locals {
  taiwan_nombre    = "${local.prefijo}-taiwan-archivador"
  taiwan_log_group = "/aws/lambda/${local.taiwan_nombre}"
  taiwan_etiquetas = { flujo = "taiwan-ingresos" }
}

# ------------------------------------------------------------------ empaquetado reproducible
# Zip de src/ (solo biblioteca estándar; boto3 viene en el runtime). archive_file normaliza el modo
# de los archivos para que el hash no cambie entre Windows y Linux. El zip queda en build/
# (ignorado por git).
data "archive_file" "taiwan" {
  type             = "zip"
  source_dir       = "${path.module}/../../src"
  output_path      = "${path.module}/build/taiwan-archivador.zip"
  output_file_mode = "0644"
  # Etapa 1: solo lo que usa el archivador (escritores + conectores/taiwan). Así los cambios en otros módulos ya no
  # redespliegan esta Lambda. (Este cambio provoca UNA actualización en sitio del código, con la misma lógica.)
  excludes = [
    "**/__pycache__/**",
    "**/*.pyc",
    "**/*.md",
    "eslabon/backtest/**",
    "eslabon/estrategias/**",
    "eslabon/riesgo/**",
    "eslabon/validacion/**",
    "eslabon/datos/**",
    "eslabon/silver/**",
    "eslabon/conectores/comun/**",
    "eslabon/conectores/alpaca/**",
    "eslabon/conectores/tiingo/**",
  ]
}

# ------------------------------------------------------------------ logs
resource "aws_cloudwatch_log_group" "taiwan" {
  name              = local.taiwan_log_group
  retention_in_days = var.retencion_logs_dias
  tags              = local.taiwan_etiquetas
}

# ------------------------------------------------------------------ rol de ejecución (mínimo)
data "aws_iam_policy_document" "confianza_lambda" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.cuenta]
    }
  }
}

resource "aws_iam_role" "taiwan" {
  name                 = "${local.taiwan_nombre}-rol"
  description          = "Ejecución de la Lambda del archivador de Taiwán (Eslabón)."
  assume_role_policy   = data.aws_iam_policy_document.confianza_lambda.json
  max_session_duration = 3600
  # Si el freno de gasto está adjunto, destroy igual puede borrar el rol.
  force_detach_policies = true
  tags                  = local.taiwan_etiquetas
}

data "aws_iam_policy_document" "taiwan" {
  statement {
    sid       = "Logs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.taiwan.arn}:*"]
  }

  statement {
    sid     = "EscribeYLeeBronzeTaiwan"
    actions = ["s3:PutObject", "s3:GetObject"]
    resources = [
      "${aws_s3_bucket.bronze.arn}/bronze/twse/*",
      "${aws_s3_bucket.bronze.arn}/bronze/tpex/*",
      "${aws_s3_bucket.bronze.arn}/bronze/_manifiestos/twse/*",
      "${aws_s3_bucket.bronze.arn}/bronze/_manifiestos/tpex/*",
    ]
  }

  # Sin condición de prefijo a propósito: con ListBucket S3 responde 404 (no 403) a un HEAD/GET de
  # una llave que no existe, que es lo que el escritor espera. El bucket solo tiene datos de Eslabón.
  statement {
    sid       = "ListaBronze"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.bronze.arn]
  }
}

resource "aws_iam_role_policy" "taiwan" {
  name   = "minimo-privilegio"
  role   = aws_iam_role.taiwan.id
  policy = data.aws_iam_policy_document.taiwan.json
}

# ------------------------------------------------------------------ función
resource "aws_lambda_function" "taiwan" {
  function_name = local.taiwan_nombre
  description   = "Archiva t187ap05_* de TWSE/TPEx en bronze (crudo gzip + manifiesto)."
  role          = aws_iam_role.taiwan.arn

  filename         = data.archive_file.taiwan.output_path
  source_code_hash = data.archive_file.taiwan.output_base64sha256
  handler          = "eslabon.conectores.taiwan.handler.handler"
  runtime          = "python3.12"
  architectures    = ["arm64"]
  memory_size      = 256
  timeout          = 120

  # Nunca dos corridas a la vez (y freno natural de gasto).
  reserved_concurrent_executions = 1

  environment {
    variables = {
      ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
    }
  }

  logging_config {
    log_format            = "JSON"
    log_group             = aws_cloudwatch_log_group.taiwan.name
    application_log_level = "INFO"
    system_log_level      = "WARN"
  }

  tags = local.taiwan_etiquetas

  depends_on = [aws_iam_role_policy.taiwan, aws_cloudwatch_log_group.taiwan]
}

# Invocación asíncrona (la usa Scheduler): 1 reintento de Lambda como máximo; el archivador es
# idempotente, así que reintentar no duplica datos.
resource "aws_lambda_function_event_invoke_config" "taiwan" {
  function_name                = aws_lambda_function.taiwan.function_name
  maximum_retry_attempts       = 1
  maximum_event_age_in_seconds = 3600
}

# ------------------------------------------------------------------ programación
resource "aws_scheduler_schedule_group" "eslabon" {
  name = local.prefijo
  tags = { flujo = "orquestacion" }
}

data "aws_iam_policy_document" "confianza_scheduler" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.cuenta]
    }
  }
}

resource "aws_iam_role" "scheduler" {
  name               = "${local.prefijo}-scheduler-rol"
  description        = "EventBridge Scheduler invoca las Lambdas de Eslabón."
  assume_role_policy = data.aws_iam_policy_document.confianza_scheduler.json
  # Si el freno de gasto está adjunto, destroy igual puede borrar el rol.
  force_detach_policies = true
  tags                  = { flujo = "orquestacion" }
}

data "aws_iam_policy_document" "scheduler" {
  statement {
    sid       = "InvocaLambdasEslabon"
    actions   = ["lambda:InvokeFunction"]
    resources = [aws_lambda_function.taiwan.arn, "${aws_lambda_function.taiwan.arn}:*"]
  }
}

resource "aws_iam_role_policy" "scheduler" {
  name   = "invoca-lambdas"
  role   = aws_iam_role.scheduler.id
  policy = data.aws_iam_policy_document.scheduler.json
}

resource "aws_scheduler_schedule" "taiwan" {
  name        = local.taiwan_nombre
  group_name  = aws_scheduler_schedule_group.eslabon.name
  description = "Archivador de Taiwán a las 08:00 y 20:00 hora de la Ciudad de México."

  schedule_expression          = var.horario_taiwan
  schedule_expression_timezone = "America/Mexico_City"
  state                        = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.taiwan.arn
    role_arn = aws_iam_role.scheduler.arn
    input    = jsonencode({ origen = "scheduler" })

    retry_policy {
      maximum_retry_attempts       = 2
      maximum_event_age_in_seconds = 3600
    }
  }
}

# ------------------------------------------------------------------ alarmas
resource "aws_cloudwatch_metric_alarm" "taiwan_errores" {
  alarm_name          = "${local.taiwan_nombre}-errores"
  alarm_description   = "La Lambda del archivador de Taiwán terminó con error (alguna fuente falló; ver manifiestos .error.json y logs)."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = aws_lambda_function.taiwan.function_name }
  statistic           = "Sum"
  period              = 3600
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alertas.arn]
  ok_actions          = [aws_sns_topic.alertas.arn]
  tags                = local.taiwan_etiquetas
}

# Si en 24 h no hubo ni una invocación, algo se rompió en la programación (o actuó el freno).
resource "aws_cloudwatch_metric_alarm" "taiwan_sin_corridas" {
  alarm_name          = "${local.taiwan_nombre}-sin-corridas"
  alarm_description   = "El archivador de Taiwán no corrió en 24 h (revisar EventBridge Scheduler o el freno de gasto)."
  namespace           = "AWS/Lambda"
  metric_name         = "Invocations"
  dimensions          = { FunctionName = aws_lambda_function.taiwan.function_name }
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = [aws_sns_topic.alertas.arn]
  tags                = local.taiwan_etiquetas
}
