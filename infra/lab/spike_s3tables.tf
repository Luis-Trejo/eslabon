# Spike de S3 Tables (Iceberg administrado) — ARQUITECTURA-NUBE §4.1/§5 etapa 1 y D-012 ("Iceberg/S3 Tables a
# validar"). NO se crea por defecto: -var "habilitar_spike_s3tables=true" en un plan aparte, correr
# scripts/spike/s3tables_prueba.py, decidir y volver a false (destroy del table bucket; antes borrar tablas).
#
# Costo esperado del spike (precios de docs/investigacion/13): < 0.10 USD (MB de datos, decenas de objetos).

resource "aws_s3tables_table_bucket" "spike" {
  count = var.habilitar_spike_s3tables ? 1 : 0
  name  = "${local.prefijo}-spike-tablas"
}

resource "aws_s3tables_namespace" "spike" {
  count            = var.habilitar_spike_s3tables ? 1 : 0
  namespace        = "eslabon_spike"
  table_bucket_arn = aws_s3tables_table_bucket.spike[0].arn
}

output "spike_s3tables_bucket_arn" {
  description = "ARN del table bucket del spike (vacío si está apagado). Es el `warehouse` del catálogo REST."
  value       = var.habilitar_spike_s3tables ? aws_s3tables_table_bucket.spike[0].arn : ""
}
