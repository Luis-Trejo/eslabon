# Ruta /eslabon/ en SSM Parameter Store (Standard = sin costo). Reservada para configuración y, más
# adelante, secretos SecureString (llaves paper de Alpaca, etc.). En la etapa 0 NO hay secretos:
# solo parámetros públicos de descubrimiento para que scripts y agentes encuentren los recursos.
#
# Convención: /eslabon/<entorno>/<componente>/<nombre>; secretos en /eslabon/<entorno>/secretos/...

resource "aws_ssm_parameter" "bucket_bronze" {
  name        = "/eslabon/lab/bronze/bucket"
  description = "Bucket de bronze de Eslabón."
  type        = "String"
  value       = aws_s3_bucket.bronze.bucket
  tags        = { flujo = "plataforma" }
}

resource "aws_ssm_parameter" "topico_alertas" {
  name        = "/eslabon/lab/alertas/sns_topic_arn"
  description = "Tópico SNS de alertas operativas de Eslabón."
  type        = "String"
  value       = aws_sns_topic.alertas.arn
  tags        = { flujo = "operacion" }
}
