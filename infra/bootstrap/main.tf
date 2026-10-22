# Bootstrap de Eslabón: crea SOLO el bucket del estado remoto de Terraform.
#
# El estado de este bootstrap es local (infra/bootstrap/terraform.tfstate, ignorado por git):
# es un solo bucket y se puede reimportar con `terraform import` si se pierde.

terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  profile             = "default"
  region              = "us-east-1"
  allowed_account_ids = ["881953411486"]

  default_tags {
    tags = {
      proyecto       = "eslabon"
      entorno        = "lab"
      gestionado_por = "terraform"
      repo           = "radar-mercados"
      responsable    = "kike"
    }
  }
}

data "aws_caller_identity" "actual" {}

locals {
  bucket_estado = "eslabon-tfstate-${data.aws_caller_identity.actual.account_id}"
}

resource "aws_s3_bucket" "estado" {
  bucket = local.bucket_estado

  tags = {
    flujo = "plataforma"
  }

  # El estado remoto no se borra por accidente: para destruirlo hay que quitar esto a mano.
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_ownership_controls" "estado" {
  bucket = aws_s3_bucket.estado.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_versioning" "estado" {
  bucket = aws_s3_bucket.estado.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "estado" {
  bucket = aws_s3_bucket.estado.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256" # SSE-S3, sin costo de KMS
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "estado" {
  bucket = aws_s3_bucket.estado.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Las versiones viejas del estado (y los .tflock huérfanos) se limpian a los 90 días.
resource "aws_s3_bucket_lifecycle_configuration" "estado" {
  bucket = aws_s3_bucket.estado.id

  rule {
    id     = "limpiar-versiones-viejas"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days           = 90
      newer_noncurrent_versions = 10
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }

  depends_on = [aws_s3_bucket_versioning.estado]
}

data "aws_iam_policy_document" "estado_tls" {
  statement {
    sid     = "SoloTLS"
    effect  = "Deny"
    actions = ["s3:*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    resources = [
      aws_s3_bucket.estado.arn,
      "${aws_s3_bucket.estado.arn}/*",
    ]

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "estado" {
  bucket = aws_s3_bucket.estado.id
  policy = data.aws_iam_policy_document.estado_tls.json

  depends_on = [aws_s3_bucket_public_access_block.estado]
}

output "bucket_estado" {
  description = "Bucket del estado remoto (úsalo en infra/lab/versions.tf)."
  value       = aws_s3_bucket.estado.bucket
}
