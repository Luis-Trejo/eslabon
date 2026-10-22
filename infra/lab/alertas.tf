# Tópico de alertas operativas (alarmas de CloudWatch). Los avisos de presupuesto van directo por
# correo desde Budgets para no duplicar mensajes.
#
# Sin cifrado KMS a propósito: CloudWatch no puede publicar en un tópico cifrado con la llave
# administrada por AWS (alias/aws/sns) y una llave de cliente cuesta 1 USD/mes. El tópico solo
# lleva avisos de alarma, no datos.

resource "aws_sns_topic" "alertas" {
  name = "${local.prefijo}-alertas"

  tags = {
    flujo = "operacion"
  }
}

data "aws_iam_policy_document" "alertas" {
  statement {
    sid     = "CloudWatchPublica"
    effect  = "Allow"
    actions = ["sns:Publish"]

    principals {
      type        = "Service"
      identifiers = ["cloudwatch.amazonaws.com"]
    }

    resources = [aws_sns_topic.alertas.arn]

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.cuenta]
    }
  }

  statement {
    sid     = "SoloTLS"
    effect  = "Deny"
    actions = ["sns:Publish"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    resources = [aws_sns_topic.alertas.arn]

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_sns_topic_policy" "alertas" {
  arn    = aws_sns_topic.alertas.arn
  policy = data.aws_iam_policy_document.alertas.json
}

# La suscripción queda "PendingConfirmation" hasta que Kike haga clic en el correo de AWS.
resource "aws_sns_topic_subscription" "alertas_correo" {
  topic_arn = aws_sns_topic.alertas.arn
  protocol  = "email"
  endpoint  = var.correo_alertas
}
