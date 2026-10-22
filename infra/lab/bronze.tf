# Bronze: lo que llegó, tal cual, inmutable por política (ARQUITECTURA-NUBE §3 y §7).
#
# Llaves:
#   bronze/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z.<ext>                   crudo
#   bronze/_manifiestos/<fuente>/<dataset>/fecha=AAAA-MM-DD/<HHMMSS>Z.<ok|error>.json
# Un manifiesto por observación: cada objeto se escribe una sola vez (PUT condicional
# If-None-Match), sin escrituras concurrentes al mismo objeto.

resource "aws_s3_bucket" "bronze" {
  bucket = local.bucket_bronze

  # Object Lock solo se puede activar al crear el bucket.
  object_lock_enabled = true

  # Con Object Lock, `terraform destroy` falla mientras haya objetos retenidos (ver
  # infra/README.md, "Destruir"). Además se protege contra borrado accidental del recurso:
  # bronze tiene datos que no se pueden volver a bajar (Taiwán).
  force_destroy = false

  tags = {
    flujo = "bronze"
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_ownership_controls" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_versioning" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  versioning_configuration {
    status = "Enabled" # obligatorio con Object Lock
  }
}

resource "aws_s3_bucket_object_lock_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  rule {
    default_retention {
      mode = "GOVERNANCE"
      days = var.retencion_bronze_dias
    }
  }

  depends_on = [aws_s3_bucket_versioning.bronze]
}

resource "aws_s3_bucket_server_side_encryption_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256" # SSE-S3: gratis, sin llaves de cliente
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Ciclo de vida (ver costo en infra/README.md):
# - Las versiones actuales se quedan en Standard: son pocos MB y se leen seguido.
# - Las versiones NO actuales (solo aparecen si algo se sobrescribe o se marca como borrado, cosa
#   que el código no hace) bajan a Glacier Instant Retrieval a los 30 días y a Deep Archive a los
#   180. Solo objetos > 128 KB: abajo de eso Glacier cobra como si pesaran 128 KB (IR) o
#   agrega ~40 KB de sobrecarga (Deep Archive) y la transición cuesta más de lo que ahorra.
# - Nunca expiran: bronze no pierde historia.
resource "aws_s3_bucket_lifecycle_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  rule {
    id     = "versiones-no-actuales-a-glacier"
    status = "Enabled"

    filter {
      object_size_greater_than = 131072
    }

    noncurrent_version_transition {
      noncurrent_days = 30
      storage_class   = "GLACIER_IR"
    }

    noncurrent_version_transition {
      noncurrent_days = 180
      storage_class   = "DEEP_ARCHIVE"
    }
  }

  rule {
    id     = "abortar-multipart-incompletos"
    status = "Enabled"

    filter {}

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }

  depends_on = [aws_s3_bucket_versioning.bronze]
}

data "aws_iam_policy_document" "bronze" {
  statement {
    sid     = "SoloTLS"
    effect  = "Deny"
    actions = ["s3:*"]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    resources = [
      aws_s3_bucket.bronze.arn,
      "${aws_s3_bucket.bronze.arn}/*",
    ]

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }

  # Los roles de cómputo de Eslabón nunca borran ni saltan la retención, aunque alguien les
  # agregue permisos de más por error. Kike (KikeAdmin) conserva la vía de emergencia.
  statement {
    sid    = "RolesDeComputoNoBorran"
    effect = "Deny"
    actions = [
      "s3:DeleteObject",
      "s3:DeleteObjectVersion",
      "s3:BypassGovernanceRetention",
      "s3:PutObjectRetention",
      "s3:PutObjectLegalHold",
      "s3:PutLifecycleConfiguration",
      "s3:PutBucketObjectLockConfiguration",
    ]

    principals {
      type        = "AWS"
      identifiers = ["*"]
    }

    resources = [
      aws_s3_bucket.bronze.arn,
      "${aws_s3_bucket.bronze.arn}/*",
    ]

    condition {
      test     = "ArnLike"
      variable = "aws:PrincipalArn"
      values   = local.arns_roles_eslabon
    }
  }
}

resource "aws_s3_bucket_policy" "bronze" {
  bucket = aws_s3_bucket.bronze.id
  policy = data.aws_iam_policy_document.bronze.json

  depends_on = [aws_s3_bucket_public_access_block.bronze]
}
