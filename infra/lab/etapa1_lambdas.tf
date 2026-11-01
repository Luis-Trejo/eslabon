# Etapa 1 — Lambdas de datos: conectores de Alpaca, Tiingo, FRED, SEC, Banxico y OpenFIGI (bronze) y transformador a silver.
# Código: src/eslabon/conectores/{comun,alpaca,tiingo,fred,sec,banxico,openfigi}/ y src/eslabon/silver/. Ver infra/README.md.
#
# Empaquetado (medido el 2026-10-22):
# - Código: un zip de src/ SIN backtest/estrategias/riesgo/validacion/datos/taiwan (~0.1 MB). Los conectores solo
#   usan biblioteca estándar + boto3 del runtime.
# - Silver necesita pyarrow + pandas (para exchange_calendars). Se usa la capa ADMINISTRADA "AWS SDK for pandas"
#   (pandas 3.0.5, numpy 2.5.1, pyarrow 24.0.0; 55.7 MB zip / 191.7 MB descomprimida) + una capa propia con
#   exchange_calendars y sus dependencias puras (1.6 MB, scripts/empaquetar/capa_silver.py). Total ~194 MB < 250 MB.
# - DuckDB 1.5.6 (arm64) pesa 19.5 MB zip / 55.2 MB descomprimido: junto con la capa administrada quedaría en
#   ~247 MB, sin margen. Por eso silver escribe con pyarrow y DuckDB se usa en la PC/laboratorio para leer silver.
#   Si algún día se necesita DuckDB en Lambda: imagen de contenedor (10 GB) en ECR.

locals {
  universo_cfg = jsondecode(file("${path.module}/../../config/universo_etapa1.json"))
  universo_compacto = jsonencode({
    version         = local.universo_cfg.version
    historico_desde = local.universo_cfg.historico_desde
    diario          = distinct(flatten([for g in ["etf_referencia", "nucleo_p0"] : [for x in local.universo_cfg.grupos[g] : upper(x.ticker)]]))
    minuto          = [for t in local.universo_cfg.minuto : upper(t)]
  })

  ssm_prefijo = "/eslabon/lab"
  ssm_alpaca = [
    "arn:${local.particion}:ssm:${local.region}:${local.cuenta}:parameter${local.ssm_prefijo}/alpaca/key_id",
    "arn:${local.particion}:ssm:${local.region}:${local.cuenta}:parameter${local.ssm_prefijo}/alpaca/secret",
  ]
  ssm_tiingo = [
    "arn:${local.particion}:ssm:${local.region}:${local.cuenta}:parameter${local.ssm_prefijo}/tiingo/token",
  ]
  ssm_fred = [
    "arn:${local.particion}:ssm:${local.region}:${local.cuenta}:parameter${local.ssm_prefijo}/fred/api_key",
  ]

  # Series de FRED (config/fred_series.json): el conector las recibe en ESLABON_FRED_SERIES y la tabla de Glue
  # macro_diaria las usa como enum de partition projection. Cambiar la lista pasa por un plan revisado.
  fred_cfg      = jsondecode(file("${path.module}/../../config/fred_series.json"))
  fred_series   = [for s in local.fred_cfg.series : s.id]
  fred_compacto = jsonencode({ version = local.fred_cfg.version, series = local.fred_series })
  ssm_banxico = [
    "arn:${local.particion}:ssm:${local.region}:${local.cuenta}:parameter${local.ssm_prefijo}/banxico/token",
  ]
  ssm_openfigi = [
    "arn:${local.particion}:ssm:${local.region}:${local.cuenta}:parameter${local.ssm_prefijo}/openfigi/api_key",
  ]
  # SEC no usa llave: su lista vacía deja el rol sin permisos de SSM ni de KMS.
  conectores_ssm = {
    alpaca   = local.ssm_alpaca
    tiingo   = local.ssm_tiingo
    fred     = local.ssm_fred
    sec      = []
    banxico  = local.ssm_banxico
    openfigi = local.ssm_openfigi
  }

  # SEC: User-Agent exacto y tope de tasa de config/sec.json (D-026); solo las acciones del núcleo P0 (los ETFs no aplican).
  sec_cfg      = jsondecode(file("${path.module}/../../config/sec.json"))
  sec_compacto = jsonencode({ user_agent = local.sec_cfg.user_agent, peticiones_por_segundo = local.sec_cfg.peticiones_por_segundo })
  nucleo_p0    = [for x in local.universo_cfg.grupos["nucleo_p0"] : upper(x.ticker)]
  sec_tickers = jsonencode({
    version         = local.universo_cfg.version
    historico_desde = local.universo_cfg.historico_desde
    tickers         = local.nucleo_p0
  })
  banxico_series = ["SF43718", "SF60653"] # src/eslabon/conectores/banxico/conector.py (SERIES)

  etapa1 = {
    alpaca = {
      nombre      = "${local.prefijo}-alpaca-conector"
      descripcion = "Alpaca: barras 1Day/1Min crudas (adjustment=raw) y acciones corporativas a bronze."
      handler     = "eslabon.conectores.alpaca.handler.handler"
      memoria     = 256
      timeout     = 900
      flujo       = "precios-alpaca"
      capas       = []
      entorno = {
        ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
        ESLABON_SSM_PREFIJO   = local.ssm_prefijo
        ESLABON_UNIVERSO      = local.universo_compacto
        ESLABON_ALPACA_FEED   = var.alpaca_feed
      }
    }
    tiingo = {
      nombre      = "${local.prefijo}-tiingo-conector"
      descripcion = "Tiingo EOD: precios crudos + divCash/splitFactor a bronze (cuota 45/h persistida)."
      handler     = "eslabon.conectores.tiingo.handler.handler"
      memoria     = 256
      timeout     = 900
      flujo       = "precios-tiingo"
      capas       = []
      entorno = {
        ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
        ESLABON_SSM_PREFIJO   = local.ssm_prefijo
        ESLABON_UNIVERSO      = local.universo_compacto
      }
    }
    fred = {
      nombre      = "${local.prefijo}-fred-conector"
      descripcion = "FRED/ALFRED: series macro diarias con vintages point-in-time a bronze (60 peticiones/min)."
      handler     = "eslabon.conectores.fred.handler.handler"
      memoria     = 256
      timeout     = 900
      flujo       = "macro-fred"
      capas       = []
      entorno = {
        ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
        ESLABON_SSM_PREFIJO   = local.ssm_prefijo
        ESLABON_FRED_SERIES   = local.fred_compacto
      }
    }
    sec = {
      nombre      = "${local.prefijo}-sec-conector"
      descripcion = "SEC EDGAR: submissions, encabezados, Form 4 y companyfacts a bronze (2 peticiones/s, sin llave)."
      handler     = "eslabon.conectores.sec.handler.handler"
      memoria     = 512 # companyfacts pesa hasta ~5 MB de JSON (MSFT, 2026-11-01)
      timeout     = 900
      flujo       = "sec"
      capas       = []
      entorno = {
        ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
        ESLABON_SEC_CONFIG    = local.sec_compacto
        ESLABON_SEC_TICKERS   = local.sec_tickers
      }
    }
    banxico = {
      nombre      = "${local.prefijo}-banxico-conector"
      descripcion = "Banxico SIE: FIX (SF43718) y para pagos (SF60653) a bronze; token en encabezado Bmx-Token."
      handler     = "eslabon.conectores.banxico.handler.handler"
      memoria     = 256
      timeout     = 300
      flujo       = "macro-banxico"
      capas       = []
      entorno = {
        ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
        ESLABON_SSM_PREFIJO   = local.ssm_prefijo
      }
    }
    openfigi = {
      nombre      = "${local.prefijo}-openfigi-conector"
      descripcion = "OpenFIGI: foto semanal de ticker a FIGI y ShareClassFIGI a bronze (detecta cambios de identidad, L-024)."
      handler     = "eslabon.conectores.openfigi.handler.handler"
      memoria     = 256
      timeout     = 300
      flujo       = "identidad"
      capas       = []
      entorno = {
        ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
        ESLABON_SSM_PREFIJO   = local.ssm_prefijo
        ESLABON_UNIVERSO      = local.universo_compacto
      }
    }
    silver = {
      nombre      = "${local.prefijo}-silver-transformador"
      descripcion = "Bronze -> silver Parquet (barras, acciones corporativas, macro_diaria, sec_*, identidad_valores)."
      handler     = "eslabon.silver.handler.handler"
      memoria     = 1024
      timeout     = 900
      flujo       = "silver"
      capas       = [var.capa_awssdkpandas_arn, aws_lambda_layer_version.silver_deps.arn]
      entorno = {
        ESLABON_BUCKET_BRONZE = aws_s3_bucket.bronze.bucket
        ESLABON_BUCKET_SILVER = aws_s3_bucket.silver.bucket
      }
    }
  }
}

# ------------------------------------------------------------------ empaquetado
data "archive_file" "etapa1" {
  type             = "zip"
  source_dir       = "${path.module}/../../src"
  output_path      = "${path.module}/build/eslabon-etapa1.zip"
  output_file_mode = "0644"
  excludes = [
    "**/__pycache__/**",
    "**/*.pyc",
    "**/*.md",
    "eslabon/backtest/**",
    "eslabon/estrategias/**",
    "eslabon/riesgo/**",
    "eslabon/validacion/**",
    "eslabon/datos/**",
    "eslabon/conectores/taiwan/**",
  ]
}

# La carpeta la crea scripts/empaquetar/capa_silver.py (correr antes de plan).
data "archive_file" "capa_silver" {
  type             = "zip"
  source_dir       = "${path.module}/build/capa-silver"
  output_path      = "${path.module}/build/capa-silver.zip"
  output_file_mode = "0644"
}

resource "aws_lambda_layer_version" "silver_deps" {
  layer_name               = "${local.prefijo}-silver-deps"
  description              = "exchange_calendars 4.13.2 + pyluach, korean_lunar_calendar, toolz, tzdata (sin pandas/numpy)."
  filename                 = data.archive_file.capa_silver.output_path
  source_code_hash         = data.archive_file.capa_silver.output_base64sha256
  compatible_runtimes      = ["python3.12"]
  compatible_architectures = ["arm64"]
}

# ------------------------------------------------------------------ logs
resource "aws_cloudwatch_log_group" "etapa1" {
  for_each          = local.etapa1
  name              = "/aws/lambda/${each.value.nombre}"
  retention_in_days = var.retencion_logs_dias
  tags              = { flujo = each.value.flujo }
}

# ------------------------------------------------------------------ roles (uno por Lambda, mínimo privilegio)
resource "aws_iam_role" "etapa1" {
  for_each              = local.etapa1
  name                  = "${each.value.nombre}-rol"
  description           = "Ejecución de ${each.value.nombre} (Eslabón, etapa 1)."
  assume_role_policy    = data.aws_iam_policy_document.confianza_lambda.json
  max_session_duration  = 3600
  force_detach_policies = true # si el freno está adjunto, destroy igual puede borrar el rol
  tags                  = { flujo = each.value.flujo }
}

# Escritura en bronze SOLO a los prefijos de cada fuente; lectura de lo mismo (índice, estado, manifiestos).
data "aws_iam_policy_document" "conector" {
  for_each = local.conectores_ssm

  statement {
    sid       = "Logs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.etapa1[each.key].arn}:*"]
  }

  statement {
    sid     = "EscribeYLeeBronzeDeSuFuente"
    actions = ["s3:PutObject", "s3:GetObject"]
    resources = [
      "${aws_s3_bucket.bronze.arn}/bronze/${each.key}/*",
      "${aws_s3_bucket.bronze.arn}/bronze/_manifiestos/${each.key}/*",
      "${aws_s3_bucket.bronze.arn}/bronze/_contenido/${each.key}/*",
      "${aws_s3_bucket.bronze.arn}/bronze/_estado/${each.key}/*",
    ]
  }

  # Sin condición de prefijo: con ListBucket, S3 responde 404 (no 403) a un GET de una llave inexistente, que es lo
  # que esperan el escritor y el índice por contenido. El bucket solo tiene datos de Eslabón.
  statement {
    sid       = "ListaBronze"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.bronze.arn]
  }

  # Credenciales: SOLO sus parámetros SecureString (los crea Kike; Terraform no conoce los valores). SEC no tiene.
  dynamic "statement" {
    for_each = length(each.value) > 0 ? [each.value] : []
    content {
      sid       = "LeeSusParametros"
      actions   = ["ssm:GetParameters", "ssm:GetParameter"]
      resources = statement.value
    }
  }

  # SecureString con la llave administrada aws/ssm: descifrar solo vía SSM y solo esos parámetros.
  dynamic "statement" {
    for_each = length(each.value) > 0 ? [each.value] : []
    content {
      sid       = "DescifraSoloViaSSM"
      actions   = ["kms:Decrypt"]
      resources = ["*"]

      condition {
        test     = "StringEquals"
        variable = "kms:ViaService"
        values   = ["ssm.${local.region}.amazonaws.com"]
      }

      condition {
        test     = "StringEquals"
        variable = "kms:EncryptionContext:PARAMETER_ARN"
        values   = statement.value
      }
    }
  }
}

resource "aws_iam_role_policy" "conector" {
  for_each = data.aws_iam_policy_document.conector
  name     = "minimo-privilegio"
  role     = aws_iam_role.etapa1[each.key].id
  policy   = each.value.json
}

data "aws_iam_policy_document" "silver_transformador" {
  statement {
    sid       = "Logs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.etapa1["silver"].arn}:*"]
  }

  statement {
    sid     = "LeeBronzeDeSusFuentes"
    actions = ["s3:GetObject"]
    resources = flatten([for f in ["alpaca", "tiingo", "fred", "sec", "banxico", "openfigi"] : [
      "${aws_s3_bucket.bronze.arn}/bronze/${f}/*",
      "${aws_s3_bucket.bronze.arn}/bronze/_manifiestos/${f}/*",
    ]])
  }

  statement {
    sid       = "ListaBuckets"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.bronze.arn, aws_s3_bucket.silver.arn]
  }

  statement {
    sid       = "EscribeSilver"
    actions   = ["s3:PutObject", "s3:GetObject"]
    resources = ["${aws_s3_bucket.silver.arn}/silver/*"]
  }
}

resource "aws_iam_role_policy" "silver_transformador" {
  name   = "minimo-privilegio"
  role   = aws_iam_role.etapa1["silver"].id
  policy = data.aws_iam_policy_document.silver_transformador.json
}

# ------------------------------------------------------------------ funciones
resource "aws_lambda_function" "etapa1" {
  for_each      = local.etapa1
  function_name = each.value.nombre
  description   = each.value.descripcion
  role          = aws_iam_role.etapa1[each.key].arn

  filename         = data.archive_file.etapa1.output_path
  source_code_hash = data.archive_file.etapa1.output_base64sha256
  handler          = each.value.handler
  runtime          = "python3.12"
  architectures    = ["arm64"]
  memory_size      = each.value.memoria
  timeout          = each.value.timeout
  layers           = each.value.capas

  # Nunca dos corridas a la vez: el estado de los trabajos y la cuota de Tiingo asumen un solo escritor.
  reserved_concurrent_executions = 1

  environment {
    variables = each.value.entorno
  }

  logging_config {
    log_format            = "JSON"
    log_group             = aws_cloudwatch_log_group.etapa1[each.key].name
    application_log_level = "INFO"
    system_log_level      = "WARN"
  }

  tags = { flujo = each.value.flujo }

  depends_on = [aws_iam_role_policy.conector, aws_iam_role_policy.silver_transformador, aws_cloudwatch_log_group.etapa1]
}

resource "aws_lambda_function_event_invoke_config" "etapa1" {
  for_each                     = local.etapa1
  function_name                = aws_lambda_function.etapa1[each.key].function_name
  maximum_retry_attempts       = 1 # idempotentes: reintentar no duplica
  maximum_event_age_in_seconds = 3600
}

# ------------------------------------------------------------------ alarmas
resource "aws_cloudwatch_metric_alarm" "etapa1_errores" {
  for_each            = local.etapa1
  alarm_name          = "${each.value.nombre}-errores"
  alarm_description   = "${each.value.nombre} terminó con error (items fallidos, crudo alterado o falla inesperada; ver logs y manifiestos .error.json / silver/_calidad)."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = aws_lambda_function.etapa1[each.key].function_name }
  statistic           = "Sum"
  period              = 3600
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alertas.arn]
  ok_actions          = [aws_sns_topic.alertas.arn]
  tags                = { flujo = each.value.flujo }
}
