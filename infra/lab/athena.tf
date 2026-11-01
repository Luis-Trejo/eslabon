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
# config/fred_series.json (local.fred_series, en etapa1_lambdas.tf) más el FIX de Banxico (src/eslabon/silver/banxico.py).
resource "aws_glue_catalog_table" "macro_diaria" {
  name          = "macro_diaria"
  database_name = aws_glue_catalog_database.eslabon.name
  description   = "Series macro de FRED y Banxico (SF43718 = FIX, SF60653 = para pagos) point-in-time. Llave: serie + fecha + realtime_start. Qué se sabía el día D: realtime_start <= D <= realtime_end."
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    "EXTERNAL"                  = "TRUE"
    "projection.enabled"        = "true"
    "projection.serie.type"     = "enum"
    "projection.serie.values"   = join(",", concat(local.fred_series, local.banxico_series))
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
        { nombre = "realtime_start", tipo = "date", comentario = "Desde cuándo se conocía este valor (FIX: día hábil siguiente, publicación en el DOF)" },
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

# Tablas de SEC (src/eslabon/silver/sec.py): una partición por ticker del núcleo P0. Para un backtest, la columna que manda
# es conocido_desde. Un ticker no es una empresa (L-024): cik identifica a la empresa.
locals {
  columnas_pit_sec = [
    { nombre = "conocido_desde", tipo = "timestamp", comentario = "UTC. Desde cuándo se puede usar: hora oficial del encabezado, o fin del día de presentación (ET) si no hay encabezado" },
    { nombre = "conocido_desde_fuente", tipo = "string", comentario = "encabezado | fin_de_dia_presentacion" },
  ]

  tablas_sec = {
    sec_filings = {
      descripcion = "Filings de EDGAR. Llave: ticker + accn. La hora oficial es aceptacion_oficial (D-027); aceptacion_json_crudo no es confiable (L-029)."
      columnas = concat([
        { nombre = "accn", tipo = "string", comentario = "Número de acceso" },
        { nombre = "cik", tipo = "bigint", comentario = "" },
        { nombre = "forma", tipo = "string", comentario = "" },
        { nombre = "fecha_presentacion", tipo = "date", comentario = "filingDate" },
        { nombre = "fecha_reporte", tipo = "date", comentario = "" },
        { nombre = "aceptacion_oficial", tipo = "timestamp", comentario = "UTC, de ACCEPTANCE-DATETIME del encabezado (hora del Este)" },
        { nombre = "aceptacion_json_crudo", tipo = "string", comentario = "acceptanceDateTime del JSON, tal cual; solo referencia" },
        ], local.columnas_pit_sec, [
        { nombre = "nombre_en_filing", tipo = "string", comentario = "Nombre de la empresa en ese filing (point-in-time; de encabezado)" },
        { nombre = "documento_primario", tipo = "string", comentario = "" },
        { nombre = "tamano", tipo = "bigint", comentario = "" },
        { nombre = "items", tipo = "string", comentario = "Items de 8-K" },
        { nombre = "es_xbrl", tipo = "boolean", comentario = "" },
        { nombre = "primera_ingesta", tipo = "timestamp", comentario = "Cuándo lo vimos por primera vez" },
      ], local.columnas_procedencia)
    }
    sec_hechos_xbrl = {
      descripcion = "Hechos de companyfacts, una fila por filing que los reportó. Qué se sabía el día D: conocido_desde <= D; nunca el valor revisado antes de existir."
      columnas = concat([
        { nombre = "cik", tipo = "bigint", comentario = "" },
        { nombre = "taxonomia", tipo = "string", comentario = "us-gaap, ifrs-full, dei..." },
        { nombre = "concepto", tipo = "string", comentario = "" },
        { nombre = "unidad", tipo = "string", comentario = "" },
        { nombre = "inicio", tipo = "date", comentario = "NULL en hechos instantáneos" },
        { nombre = "fin", tipo = "date", comentario = "" },
        { nombre = "valor", tipo = "double", comentario = "" },
        { nombre = "accn", tipo = "string", comentario = "Filing que lo reportó" },
        { nombre = "filed", tipo = "date", comentario = "Fecha de presentación según XBRL" },
        { nombre = "forma", tipo = "string", comentario = "" },
        { nombre = "fy", tipo = "bigint", comentario = "" },
        { nombre = "fp", tipo = "string", comentario = "" },
        { nombre = "frame", tipo = "string", comentario = "" },
        { nombre = "orden_publicacion", tipo = "int", comentario = "1 = primera" },
        { nombre = "es_primera_publicacion", tipo = "boolean", comentario = "" },
        { nombre = "valor_primera_publicacion", tipo = "double", comentario = "" },
        { nombre = "es_revision", tipo = "boolean", comentario = "Esta fila dice otra cifra que la primera" },
        ], local.columnas_pit_sec, [
        { nombre = "primera_ingesta", tipo = "timestamp", comentario = "" },
      ], local.columnas_procedencia)
    }
    sec_form4 = {
      descripcion = "Operaciones de directivos (Form 4 y 4/A), una fila por operación. fecha_operacion y fecha_presentacion por separado."
      columnas = concat([
        { nombre = "accn", tipo = "string", comentario = "" },
        { nombre = "cik", tipo = "bigint", comentario = "Empresa cuyas submissions lo traen" },
        { nombre = "forma", tipo = "string", comentario = "4 | 4/A" },
        { nombre = "tabla", tipo = "string", comentario = "no_derivado | derivado" },
        { nombre = "linea", tipo = "int", comentario = "" },
        { nombre = "fecha_operacion", tipo = "date", comentario = "transactionDate" },
        { nombre = "fecha_presentacion", tipo = "date", comentario = "Del encabezado" },
        { nombre = "aceptacion_oficial", tipo = "timestamp", comentario = "UTC" },
        ], local.columnas_pit_sec, [
        { nombre = "periodo_reporte", tipo = "date", comentario = "" },
        { nombre = "fecha_presentacion_original", tipo = "date", comentario = "Solo 4/A" },
        { nombre = "emisor_cik", tipo = "bigint", comentario = "" },
        { nombre = "emisor_coincide", tipo = "boolean", comentario = "false = la empresa aparece como propietaria de otra" },
        { nombre = "simbolo_reportado", tipo = "string", comentario = "" },
        { nombre = "propietario_cik", tipo = "bigint", comentario = "" },
        { nombre = "propietario_nombre", tipo = "string", comentario = "" },
        { nombre = "otros_propietarios", tipo = "string", comentario = "Joint filers" },
        { nombre = "es_director", tipo = "boolean", comentario = "" },
        { nombre = "es_directivo", tipo = "boolean", comentario = "" },
        { nombre = "es_10pct", tipo = "boolean", comentario = "" },
        { nombre = "es_otro", tipo = "boolean", comentario = "" },
        { nombre = "cargo", tipo = "string", comentario = "" },
        { nombre = "clase_titulo", tipo = "string", comentario = "" },
        { nombre = "codigo_operacion", tipo = "string", comentario = "P compra, S venta, A premio, M ejercicio, G regalo..." },
        { nombre = "acciones", tipo = "double", comentario = "" },
        { nombre = "precio", tipo = "double", comentario = "" },
        { nombre = "adquirido_dispuesto", tipo = "string", comentario = "A | D" },
        { nombre = "acciones_despues", tipo = "double", comentario = "" },
        { nombre = "directo_indirecto", tipo = "string", comentario = "D | I" },
        { nombre = "es_10b5_1", tipo = "boolean", comentario = "Plan 10b5-1 (casilla desde 2023)" },
      ], local.columnas_procedencia)
    }
  }
}

resource "aws_glue_catalog_table" "sec" {
  for_each      = local.tablas_sec
  name          = each.key
  database_name = aws_glue_catalog_database.eslabon.name
  description   = each.value.descripcion
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    "EXTERNAL"                  = "TRUE"
    "projection.enabled"        = "true"
    "projection.ticker.type"    = "enum"
    "projection.ticker.values"  = join(",", local.nucleo_p0)
    "storage.location.template" = "s3://${aws_s3_bucket.silver.bucket}/silver/${each.key}/ticker=$${ticker}/"
    "classification"            = "parquet"
  }

  partition_keys {
    name = "ticker"
    type = "string"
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

# identidad_valores (OpenFIGI, src/eslabon/silver/identidad.py): un solo archivo, sin particiones (son ~74 filas).
resource "aws_glue_catalog_table" "identidad_valores" {
  name          = "identidad_valores"
  database_name = aws_glue_catalog_database.eslabon.name
  description   = "Identidad de cada ticker con vigencia. Qué identidad tenía el día D: valid_from <= D <= valid_to. valid_from es desde cuándo lo observamos, no desde cuándo es cierto."
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    "EXTERNAL"       = "TRUE"
    "classification" = "parquet"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.silver.bucket}/silver/identidad_valores/"
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
    }

    dynamic "columns" {
      for_each = concat([
        { nombre = "ticker", tipo = "string", comentario = "" },
        { nombre = "figi", tipo = "string", comentario = "NULL = sin mapeo" },
        { nombre = "composite_figi", tipo = "string", comentario = "" },
        { nombre = "share_class_figi", tipo = "string", comentario = "" },
        { nombre = "nombre", tipo = "string", comentario = "" },
        { nombre = "exch_code", tipo = "string", comentario = "" },
        { nombre = "tipo", tipo = "string", comentario = "securityType" },
        { nombre = "tipo2", tipo = "string", comentario = "securityType2" },
        { nombre = "sector_mercado", tipo = "string", comentario = "" },
        { nombre = "estado", tipo = "string", comentario = "mapeado | sin_mapeo" },
        { nombre = "motivo", tipo = "string", comentario = "Mensaje de la API cuando no hay mapeo" },
        { nombre = "es_control", tipo = "boolean", comentario = "Fuera del universo (GOOG), para cuadres" },
        { nombre = "valid_from", tipo = "date", comentario = "Primera foto con estos valores" },
        { nombre = "valid_to", tipo = "date", comentario = "9999-12-31 = vigente" },
        { nombre = "ultimo_visto", tipo = "date", comentario = "" },
      ], local.columnas_procedencia)
      content {
        name    = columns.value.nombre
        type    = columns.value.tipo
        comment = columns.value.comentario
      }
    }
  }
}
