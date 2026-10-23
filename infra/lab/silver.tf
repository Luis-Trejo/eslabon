# Etapa 1 — bucket de silver (derivado) y resultados de Athena.
#
# Silver va en un bucket aparte, SIN Object Lock: es derivado de bronze y se reescribe (Parquet por partición). Si
# viviera en el bucket de bronze, cada reescritura dejaría versiones retenidas 30 días que nadie puede borrar, y
# Athena escribiría sus resultados en un bucket que exige checksum en cada PUT. Aquí:
#   silver/...                      tablas Parquet (las regenera eslabon-silver-transformador)
#   athena/resultados/              resultados de consultas (expiran a los 7 días)
#   spike/                          pruebas del spike de S3 Tables (expiran a los 30 días)
# Versionado como red de seguridad; las versiones viejas expiran a los 30 días (silver se regenera desde bronze).

locals {
  bucket_silver = "${local.prefijo}-silver-${local.cuenta}"
}

resource "aws_s3_bucket" "silver" {
  bucket        = local.bucket_silver
  force_destroy = false
  tags          = { flujo = "silver" }
}

resource "aws_s3_bucket_ownership_controls" "silver" {
  bucket = aws_s3_bucket.silver.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_versioning" "silver" {
  bucket = aws_s3_bucket.silver.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "silver" {
  bucket = aws_s3_bucket.silver.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "silver" {
  bucket = aws_s3_bucket.silver.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "silver" {
  bucket = aws_s3_bucket.silver.id

  rule {
    id     = "versiones-viejas-expiran"
    status = "Enabled"
    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 30
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }

  rule {
    id     = "resultados-athena-7-dias"
    status = "Enabled"

    filter {
      prefix = "athena/resultados/"
    }

    expiration {
      days = 7
    }

    noncurrent_version_expiration {
      noncurrent_days = 1
    }
  }

  rule {
    id     = "spike-30-dias"
    status = "Enabled"

    filter {
      prefix = "spike/"
    }

    expiration {
      days = 30
    }

    noncurrent_version_expiration {
      noncurrent_days = 1
    }
  }

  depends_on = [aws_s3_bucket_versioning.silver]
}

data "aws_iam_policy_document" "silver" {
  statement {
    sid     = "SoloTLS"
    effect  = "Deny"
    actions = ["s3:*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    resources = [aws_s3_bucket.silver.arn, "${aws_s3_bucket.silver.arn}/*"]

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "silver" {
  bucket     = aws_s3_bucket.silver.id
  policy     = data.aws_iam_policy_document.silver.json
  depends_on = [aws_s3_bucket_public_access_block.silver]
}

resource "aws_ssm_parameter" "bucket_silver" {
  name        = "/eslabon/lab/silver/bucket"
  description = "Bucket de silver (Parquet derivado) y resultados de Athena de Eslabón."
  type        = "String"
  value       = aws_s3_bucket.silver.bucket
  tags        = { flujo = "plataforma" }
}
