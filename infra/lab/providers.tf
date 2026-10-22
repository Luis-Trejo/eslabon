# SOLO la cuenta 881953411486 (perfil default de AWS CLI, usuario KikeAdmin). Si por error el
# perfil apunta a otra cuenta (p. ej. de un cliente), Terraform se niega a continuar.
provider "aws" {
  profile             = "default"
  region              = "us-east-1"
  allowed_account_ids = ["881953411486"]

  default_tags {
    tags = local.etiquetas_base
  }
}
