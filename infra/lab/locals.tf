data "aws_caller_identity" "actual" {}
data "aws_region" "actual" {}
data "aws_partition" "actual" {}

locals {
  prefijo   = "eslabon"
  cuenta    = data.aws_caller_identity.actual.account_id
  region    = data.aws_region.actual.region
  particion = data.aws_partition.actual.partition

  # Etiquetas en TODO (default_tags). `proyecto` es la etiqueta de asignación de costos que filtra
  # el presupuesto: hay que activarla en Billing (ver infra/README.md).
  etiquetas_base = {
    proyecto       = "eslabon"
    entorno        = "lab"
    gestionado_por = "terraform"
    repo           = "radar-mercados"
    responsable    = "kike"
  }

  bucket_bronze = "${local.prefijo}-bronze-${local.cuenta}"
}
