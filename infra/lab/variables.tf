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
