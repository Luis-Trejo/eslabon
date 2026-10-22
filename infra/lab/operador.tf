# Rol `eslabon-operador`: identidad de bajo privilegio para operar Eslabón (agentes, scripts o una
# sesión de Kike con `aws sts assume-role`) sin usar KikeAdmin. Solo lee bronze, logs y métricas de
# Eslabón y puede disparar la Lambda a mano. Está sujeto al freno de gasto.
#
# Confianza: principales de esta misma cuenta que tengan permiso de sts:AssumeRole sobre él (hoy,
# solo administradores como KikeAdmin). Más adelante: GitHub Actions con OIDC (ADR-07).

data "aws_iam_policy_document" "confianza_operador" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = ["arn:${local.particion}:iam::${local.cuenta}:root"]
    }
  }
}

resource "aws_iam_role" "operador" {
  name                 = "${local.prefijo}-operador"
  description          = "Operación de bajo privilegio de Eslabón (lectura + invocar Lambdas)."
  assume_role_policy   = data.aws_iam_policy_document.confianza_operador.json
  max_session_duration = 3600
  # Si el freno de gasto está adjunto, destroy igual puede borrar el rol.
  force_detach_policies = true
  tags                  = { flujo = "operacion" }
}

data "aws_iam_policy_document" "operador" {
  statement {
    sid       = "LeeBronze"
    actions   = ["s3:GetObject", "s3:GetObjectVersion", "s3:ListBucket", "s3:ListBucketVersions"]
    resources = [aws_s3_bucket.bronze.arn, "${aws_s3_bucket.bronze.arn}/*"]
  }

  statement {
    sid       = "InvocaLambdasEslabon"
    actions   = ["lambda:InvokeFunction", "lambda:GetFunction"]
    resources = ["arn:${local.particion}:lambda:${local.region}:${local.cuenta}:function:${local.prefijo}-*"]
  }

  statement {
    sid = "LeeLogsEslabon"
    actions = [
      "logs:FilterLogEvents",
      "logs:GetLogEvents",
      "logs:DescribeLogStreams",
      "logs:StartQuery",
    ]
    resources = ["arn:${local.particion}:logs:${local.region}:${local.cuenta}:log-group:/aws/lambda/${local.prefijo}-*"]
  }

  statement {
    sid       = "ResultadosDeConsultasYMetricas"
    actions   = ["logs:GetQueryResults", "logs:DescribeLogGroups", "cloudwatch:GetMetricData", "cloudwatch:DescribeAlarms"]
    resources = ["*"] # estas acciones no admiten restricción por recurso
  }

  statement {
    sid       = "LeeParametrosEslabon"
    actions   = ["ssm:GetParameter", "ssm:GetParameters", "ssm:GetParametersByPath"]
    resources = ["arn:${local.particion}:ssm:${local.region}:${local.cuenta}:parameter/eslabon/*"]
  }
}

resource "aws_iam_role_policy" "operador" {
  name   = "lectura-y-operacion"
  role   = aws_iam_role.operador.id
  policy = data.aws_iam_policy_document.operador.json
}
