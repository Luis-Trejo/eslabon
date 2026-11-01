variable "correo_alertas" {
  description = "Correo que recibe alertas de presupuesto y alarmas. Sin valor por defecto: se pasa en terraform.tfvars (NO versionado) o con -var."
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.correo_alertas))
    error_message = "correo_alertas debe ser un correo válido."
  }
}

variable "presupuesto_mensual_usd" {
  description = "Tope mensual del proyecto en USD (ARQUITECTURA-NUBE §6)."
  type        = number
  default     = 50
}

variable "umbral_freno_pct" {
  description = "Porcentaje del presupuesto (gasto real) al que el freno adjunta la política de denegación a los roles de Eslabón."
  type        = number
  default     = 120
}

variable "retencion_bronze_dias" {
  description = "Retención por defecto de Object Lock (modo GOVERNANCE) en bronze."
  type        = number
  default     = 30
}

variable "retencion_logs_dias" {
  description = "Retención de los log groups de CloudWatch (trampa de costo: no dejar logs para siempre)."
  type        = number
  default     = 14
}

variable "horario_taiwan" {
  description = "Expresión cron de EventBridge Scheduler para el archivador de Taiwán (zona America/Mexico_City)."
  type        = string
  default     = "cron(0 8,20 * * ? *)"
}

# ------------------------------------------------------------------ etapa 1
variable "estado_programaciones_etapa1" {
  description = "ENABLED o DISABLED para las programaciones de la etapa 1 (conectores y silver). DISABLED hasta que Kike cargue las llaves en SSM."
  type        = string
  default     = "DISABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.estado_programaciones_etapa1)
    error_message = "Debe ser ENABLED o DISABLED."
  }
}

variable "estado_backfill_tiingo" {
  description = "ENABLED solo mientras corre la carga histórica de Tiingo (una tanda por hora); luego DISABLED."
  type        = string
  default     = "DISABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.estado_backfill_tiingo)
    error_message = "Debe ser ENABLED o DISABLED."
  }
}

variable "alpaca_feed" {
  description = "Feed de Alpaca para barras: sip (consolidado; en el plan gratuito sin los últimos 15 min) o iex."
  type        = string
  default     = "sip"

  validation {
    condition     = contains(["sip", "iex"], var.alpaca_feed)
    error_message = "Debe ser sip o iex."
  }
}

variable "horario_alpaca" {
  description = "Cron de Scheduler (America/New_York) del conector de Alpaca: después del cierre, lunes a viernes."
  type        = string
  default     = "cron(30 18 ? * MON-FRI *)"
}

variable "horario_tiingo" {
  description = "Cron de Scheduler (America/New_York) del conector de Tiingo: 3 tandas separadas 1 h (45 peticiones/h)."
  type        = string
  default     = "cron(40 18-20 ? * MON-FRI *)"
}

variable "horario_silver" {
  description = "Cron de Scheduler (America/New_York) del transformador a silver: después de las tandas de los conectores."
  type        = string
  default     = "cron(0 21 ? * MON-FRI *)"
}

variable "estado_programacion_fred" {
  description = "ENABLED o DISABLED para la programación diaria de FRED. DISABLED hasta que Kike cree /eslabon/lab/fred/api_key y corra la carga histórica."
  type        = string
  default     = "DISABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.estado_programacion_fred)
    error_message = "Debe ser ENABLED o DISABLED."
  }
}

variable "horario_fred" {
  description = "Cron de Scheduler (America/New_York) del conector de FRED: después de las 18:00 ET (H.15 se actualiza ~16:15 ET) y antes de silver (21:00)."
  type        = string
  default     = "cron(15 18 ? * MON-FRI *)"
}

variable "estado_programacion_sec" {
  description = "ENABLED o DISABLED para la programación diaria de SEC. DISABLED hasta correr la carga histórica y sus cuadres."
  type        = string
  default     = "DISABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.estado_programacion_sec)
    error_message = "Debe ser ENABLED o DISABLED."
  }
}

variable "estado_backfill_sec" {
  description = "ENABLED solo mientras corre la carga histórica de SEC (una tanda cada 20 min, ~6 h); luego DISABLED."
  type        = string
  default     = "DISABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.estado_backfill_sec)
    error_message = "Debe ser ENABLED o DISABLED."
  }
}

variable "horario_sec" {
  description = "Cron de Scheduler (America/New_York) del conector de SEC: EDGAR recibe hasta las 22:00 ET; silver lo toma al día siguiente."
  type        = string
  default     = "cron(30 22 ? * MON-FRI *)"
}

variable "estado_programacion_banxico" {
  description = "ENABLED o DISABLED para la programación diaria de Banxico."
  type        = string
  default     = "DISABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.estado_programacion_banxico)
    error_message = "Debe ser ENABLED o DISABLED."
  }
}

variable "horario_banxico" {
  description = "Cron de Scheduler (America/New_York) del conector de Banxico: el FIX sale desde las 12:00 CDMX; antes de silver (21:00)."
  type        = string
  default     = "cron(20 18 ? * MON-FRI *)"
}

variable "estado_programacion_openfigi" {
  description = "ENABLED o DISABLED para la programación semanal de OpenFIGI."
  type        = string
  default     = "DISABLED"

  validation {
    condition     = contains(["ENABLED", "DISABLED"], var.estado_programacion_openfigi)
    error_message = "Debe ser ENABLED o DISABLED."
  }
}

variable "horario_openfigi" {
  description = "Cron de Scheduler (America/New_York) del conector de OpenFIGI: lunes, antes de silver (21:00)."
  type        = string
  default     = "cron(25 18 ? * MON *)"
}

variable "capa_awssdkpandas_arn" {
  description = "Capa administrada AWS SDK for pandas (pandas, numpy, pyarrow) para Python 3.12 arm64. Versión 31 = 3.17.1 (2026-08-03), verificada el 2026-10-22."
  type        = string
  default     = "arn:aws:lambda:us-east-1:336392948345:layer:AWSSDKPandas-Python312-Arm64:31"
}

variable "athena_tope_bytes_por_consulta" {
  description = "Tope de bytes escaneados por consulta en el workgroup de Athena (1 GB = 0.005 USD)."
  type        = number
  default     = 1073741824
}

variable "habilitar_spike_s3tables" {
  description = "Crea el table bucket y el namespace del spike de S3 Tables (Iceberg). Apagado por defecto."
  type        = bool
  default     = false
}
