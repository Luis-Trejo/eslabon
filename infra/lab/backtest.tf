# Etapa 1 — rol de backtests (preparado; hoy los backtests corren en la PC de Kike asumiendo este rol, mañana en
# Fargate/Lambda). Es el ÚNICO rol que puede escribir el registro de intentos (hueco H-2 de docs/PERSISTENCIA.md):
#
#   s3://eslabon-bronze-881953411486/registry/intentos/familia=<f>/fecha=AAAA-MM-DD/<HHMMSS>Z_<hash12>.json
#
# Append-only: el código escribe con PUT If-None-Match y checksum SHA-256 (Object Lock GOVERNANCE de bronze), y la
# política del bucket ya le niega borrar o saltar la retención (patrón eslabon-backtest-* en arns_roles_eslabon).
# Lee silver (y Athena) para correr; no lee secretos ni escribe datos de bronze.

data "aws_iam_policy_document" "confianza_backtest" {
  statement {
    sid     = "CuentaPropia"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = ["arn:${local.particion}:iam::${local.cuenta}:root"]
    }
  }

  statement {
    sid     = "ComputoFuturo"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com", "lambda.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.cuenta]
    }
  }
}

resource "aws_iam_role" "backtest" {
  name                  = "${local.prefijo}-backtest-rol"
  description           = "Corre backtests de Eslabón: lee silver y escribe el registro de intentos (append-only)."
  assume_role_policy    = data.aws_iam_policy_document.confianza_backtest.json
  max_session_duration  = 3600
  force_detach_policies = true
  tags                  = { flujo = "laboratorio" }
}

data "aws_iam_policy_document" "backtest" {
  statement {
    sid       = "EscribeRegistroDeIntentos"
    actions   = ["s3:PutObject", "s3:GetObject"]
    resources = ["${aws_s3_bucket.bronze.arn}/registry/intentos/*"]
  }

  statement {
    sid       = "ListaRegistro"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.bronze.arn]

    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["registry/intentos/*"]
    }
  }

  statement {
    sid       = "LeeSilver"
    actions   = ["s3:GetObject", "s3:ListBucket"]
    resources = [aws_s3_bucket.silver.arn, "${aws_s3_bucket.silver.arn}/silver/*"]
  }

  statement {
    sid       = "ResultadosAthena"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:AbortMultipartUpload", "s3:GetBucketLocation"]
    resources = [aws_s3_bucket.silver.arn, "${aws_s3_bucket.silver.arn}/athena/resultados/*"]
  }

  statement {
    sid = "AthenaWorkgroupEslabon"
    actions = [
      "athena:StartQueryExecution", "athena:GetQueryExecution", "athena:GetQueryResults",
      "athena:StopQueryExecution", "athena:GetWorkGroup",
    ]
    resources = [aws_athena_workgroup.eslabon.arn]
  }

  statement {
    sid     = "CatalogoEslabon"
    actions = ["glue:GetDatabase", "glue:GetTable", "glue:GetTables", "glue:GetPartitions"]
    resources = [
      "arn:${local.particion}:glue:${local.region}:${local.cuenta}:catalog",
      aws_glue_catalog_database.eslabon.arn,
      "arn:${local.particion}:glue:${local.region}:${local.cuenta}:table/${aws_glue_catalog_database.eslabon.name}/*",
    ]
  }
}

resource "aws_iam_role_policy" "backtest" {
  name   = "registro-y-lectura"
  role   = aws_iam_role.backtest.id
  policy = data.aws_iam_policy_document.backtest.json
}

resource "aws_ssm_parameter" "registro_intentos" {
  name        = "/eslabon/lab/registro/intentos"
  description = "Destino del registro de intentos (ESLABON_REGISTRO_INTENTOS)."
  type        = "String"
  value       = "s3://${aws_s3_bucket.bronze.bucket}/registry/intentos/"
  tags        = { flujo = "laboratorio" }
}
