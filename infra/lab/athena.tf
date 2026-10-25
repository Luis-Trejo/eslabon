# Etapa 1 — Athena + Glue Data Catalog sobre silver (sin crawlers: las tablas se declaran aquí con partition
# projection, así no hay que "descubrir" particiones ni pagar crawlers).
#
# Ojo: la tabla depende del esquema de src/eslabon/silver/transformar.py; si cambia el esquema, cambiar aquí.

resource "aws_athena_workgroup" "eslabon" {
  name          = local.prefijo
  description   = "Consultas de Eslabón sobre silver, con tope de bytes escaneados por consulta."
  force_destroy = true # solo borra el historial de consultas; los resultados viven en S3 (expiran a 7 días)

  configuration {
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true
    bytes_scanned_cutoff_per_query     = var.athena_tope_bytes_por_consulta

    engine_version {
      selected_engine_version = "AUTO"
    }

    result_configuration {
      output_location = "s3://${aws_s3_bucket.silver.bucket}/athena/resultados/"

      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }

  tags = { flujo = "consultas" }
}

resource "aws_glue_catalog_database" "eslabon" {
  name        = local.prefijo
  description = "Catálogo de Eslabón (silver). Tablas con partition projection; sin crawlers."
  tags        = { flujo = "consultas" }
}

locals {
  proyeccion_silver = {
    "projection.enabled"       = "true"
    "projection.fuente.type"   = "enum"
    "projection.fuente.values" = "alpaca,tiingo,manual" # manual = correcciones con evidencia (D-031)
    "projection.anio.type"     = "integer"
    "projection.anio.range"    = "1990,2040"
    "classification"           = "parquet"
    "parquet.compression"      = "ZSTD"
  }

  columnas_procedencia = [
    { nombre = "ingested_at", tipo = "timestamp", comentario = "Cuándo se observó en la fuente (UTC)" },
    { nombre = "sha256_origen", tipo = "string", comentario = "sha256 del crudo de bronze" },
    { nombre = "archivo_origen", tipo = "string", comentario = "Llave del crudo en bronze" },
  ]

  tablas_silver = {
    barras_diarias = {
      descripcion = "Barras diarias CRUDAS (sin ajuste) por ticker y sesión XNYS. Llave: ticker + fecha."
      columnas = concat([
        { nombre = "ticker", tipo = "string", comentario = "Ticker canónico (punto para clases)" },
        { nombre = "fecha", tipo = "date", comentario = "Fecha de sesión (ET)" },
        { nombre = "apertura", tipo = "double", comentario = "" },
        { nombre = "maximo", tipo = "double", comentario = "" },
        { nombre = "minimo", tipo = "double", comentario = "" },
        { nombre = "cierre", tipo = "double", comentario = "" },
        { nombre = "volumen", tipo = "bigint", comentario = "" },
        { nombre = "num_operaciones", tipo = "bigint", comentario = "Solo Alpaca" },
        { nombre = "vwap", tipo = "double", comentario = "Solo Alpaca" },
      ], local.columnas_procedencia)
    }
    acciones_corporativas = {
      descripcion = "Splits y dividendos por fecha ex. Llave: ticker + fecha_ex + tipo."
      columnas = concat([
        { nombre = "ticker", tipo = "string", comentario = "" },
        { nombre = "fecha_ex", tipo = "date", comentario = "" },
        { nombre = "tipo", tipo = "string", comentario = "split | split_inverso | dividendo | otros de Alpaca" },
        { nombre = "factor_split", tipo = "double", comentario = "Acciones nuevas por cada vieja (1 = sin split)" },
        { nombre = "dividendo", tipo = "double", comentario = "Efectivo por acción (0 = sin dividendo)" },
        { nombre = "fecha_registro", tipo = "date", comentario = "" },
        { nombre = "fecha_pago", tipo = "date", comentario = "" },
        { nombre = "id_fuente", tipo = "string", comentario = "" },
        { nombre = "detalle", tipo = "string", comentario = "Registro crudo (JSON) de la fuente" },
        { nombre = "fecha_ex_es_sesion", tipo = "boolean", comentario = "" },
      ], local.columnas_procedencia)
    }
    barras_dudosas = {
      descripcion = "Barras que la fuente trae con un precio imposible (config/correcciones_precios.json). El precio no se toca: quien calcule rendimientos salta las de tipo cierre_erroneo; las extremo_erroneo solo afectan maximo/minimo."
      columnas = concat([
        { nombre = "ticker", tipo = "string", comentario = "" },
        { nombre = "fecha", tipo = "date", comentario = "Sesión de la barra dudosa" },
        { nombre = "motivo", tipo = "string", comentario = "" },
        { nombre = "id_correccion", tipo = "string", comentario = "C-NNN en config/correcciones_precios.json" },
        { nombre = "evidencia", tipo = "string", comentario = "JSON con URL y fecha" },
        { nombre = "registrado", tipo = "date", comentario = "" },
        { nombre = "tipo", tipo = "string", comentario = "cierre_erroneo (se salta la barra) | extremo_erroneo (cierre bueno; solo maximo/minimo malo)" },
        { nombre = "campo", tipo = "string", comentario = "extremo_erroneo: maximo | minimo; nulo en cierre_erroneo" },
      ], local.columnas_procedencia)
    }
  }
}

resource "aws_glue_catalog_table" "silver" {
  for_each      = local.tablas_silver
  name          = each.key
  database_name = aws_glue_catalog_database.eslabon.name
  description   = each.value.descripcion
  table_type    = "EXTERNAL_TABLE"

  parameters = merge(local.proyeccion_silver, {
    "EXTERNAL"                  = "TRUE"
    "storage.location.template" = "s3://${aws_s3_bucket.silver.bucket}/silver/${each.key}/fuente=$${fuente}/anio=$${anio}/"
  })

  partition_keys {
    name = "fuente"
    type = "string"
  }

  partition_keys {
    name = "anio"
    type = "int"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.silver.bucket}/silver/${each.key}/"
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
    }

    dynamic "columns" {
      for_each = each.value.columnas
      content {
        name    = columns.value.nombre
        type    = columns.value.tipo
        comment = columns.value.comentario
      }
    }
  }
}

# macro_diaria (FRED/ALFRED, src/eslabon/silver/macro.py): una partición por serie; el enum sale de
# config/fred_series.json (local.fred_series, en etapa1_lambdas.tf).
resource "aws_glue_catalog_table" "macro_diaria" {
  name          = "macro_diaria"
  database_name = aws_glue_catalog_database.eslabon.name
  description   = "Series macro de FRED point-in-time. Llave: serie + fecha + realtime_start. Qué se sabía el día D: realtime_start <= D <= realtime_end."
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    "EXTERNAL"                  = "TRUE"
    "projection.enabled"        = "true"
    "projection.serie.type"     = "enum"
    "projection.serie.values"   = join(",", local.fred_series)
    "storage.location.template" = "s3://${aws_s3_bucket.silver.bucket}/silver/macro_diaria/serie=$${serie}/"
    "classification"            = "parquet"
  }

  partition_keys {
    name = "serie"
    type = "string"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.silver.bucket}/silver/macro_diaria/"
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
    }

    dynamic "columns" {
      for_each = concat([
        { nombre = "fecha", tipo = "date", comentario = "Fecha de la observación" },
        { nombre = "valor", tipo = "double", comentario = "NULL = FRED publicó '.' (sin dato)" },
        { nombre = "realtime_start", tipo = "date", comentario = "Desde cuándo se conocía este valor" },
        { nombre = "realtime_end", tipo = "date", comentario = "Hasta cuándo (9999-12-31 = vigente)" },
      ], local.columnas_procedencia)
      content {
        name    = columns.value.nombre
        type    = columns.value.tipo
        comment = columns.value.comentario
      }
    }
  }
}
