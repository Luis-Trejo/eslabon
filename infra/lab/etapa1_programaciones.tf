# Etapa 1 — programaciones (EventBridge Scheduler, zona America/New_York). TODAS nacen apagadas (DISABLED) hasta
# que Kike cargue las llaves en SSM; se prenden con -var "estado_programaciones_etapa1=ENABLED" (ver infra/README).
#
# Rol aparte del de Taiwán (`eslabon-scheduler-etapa1-rol`) para no tocar recursos de la etapa 0.

resource "aws_iam_role" "scheduler_etapa1" {
  name                  = "${local.prefijo}-scheduler-etapa1-rol"
  description           = "EventBridge Scheduler invoca las Lambdas de datos de la etapa 1 de Eslabón."
  assume_role_policy    = data.aws_iam_policy_document.confianza_scheduler.json
  force_detach_policies = true
  tags                  = { flujo = "orquestacion" }
}

data "aws_iam_policy_document" "scheduler_etapa1" {
  statement {
    sid       = "InvocaLambdasEtapa1"
    actions   = ["lambda:InvokeFunction"]
    resources = flatten([for f in aws_lambda_function.etapa1 : [f.arn, "${f.arn}:*"]])
  }
}

resource "aws_iam_role_policy" "scheduler_etapa1" {
  name   = "invoca-lambdas"
  role   = aws_iam_role.scheduler_etapa1.id
  policy = data.aws_iam_policy_document.scheduler_etapa1.json
}

locals {
  programaciones_etapa1 = {
    alpaca-diario = {
      funcion     = "alpaca"
      horario     = var.horario_alpaca
      estado      = var.estado_programaciones_etapa1
      entrada     = { modo = "diario", origen = "scheduler" }
      descripcion = "Alpaca diario (barras 1Day de ~2 semanas, 1Min de hoy, acciones corporativas) después del cierre."
    }
    tiingo-diario = {
      funcion     = "tiingo"
      horario     = var.horario_tiingo
      estado      = var.estado_programaciones_etapa1
      entrada     = { modo = "diario", origen = "scheduler" }
      descripcion = "Tiingo diario en tandas de 45 peticiones (18:40, 19:40, 20:40 ET); una tanda sin pendientes no gasta cuota."
    }
    tiingo-historico = {
      funcion     = "tiingo"
      horario     = "rate(65 minutes)"
      estado      = var.estado_backfill_tiingo
      entrada     = { modo = "historico", origen = "scheduler" }
      descripcion = "Carga histórica de Tiingo: una tanda cada 65 min hasta completar; apagar al terminar."
    }
    fred-diario = {
      funcion     = "fred"
      horario     = var.horario_fred
      estado      = var.estado_programacion_fred
      entrada     = { modo = "diario", origen = "scheduler" }
      descripcion = "FRED diario: 9 series, ultimos 30 dias tal como se conocen hoy (vintage del dia), antes de silver."
    }
    sec-diario = {
      funcion     = "sec"
      horario     = var.horario_sec
      estado      = var.estado_programacion_sec
      entrada     = { modo = "diario", origen = "scheduler" }
      descripcion = "SEC diario: submissions del nucleo P0 y documentos nuevos de la ultima semana; despues de las 22:00 ET (cierre de EDGAR)."
    }
    sec-historico = {
      funcion     = "sec"
      horario     = "rate(20 minutes)"
      estado      = var.estado_backfill_sec
      entrada     = { modo = "historico", origen = "scheduler" }
      descripcion = "Carga historica de SEC: una tanda de 15 min cada 20 min hasta completar (~6 h); apagar al terminar."
    }
    banxico-diario = {
      funcion     = "banxico"
      horario     = var.horario_banxico
      estado      = var.estado_programacion_banxico
      entrada     = { modo = "diario", origen = "scheduler" }
      descripcion = "Banxico diario: FIX de los ultimos 10 dias tal como se conocen hoy, antes de silver."
    }
    openfigi-semanal = {
      funcion     = "openfigi"
      horario     = var.horario_openfigi
      estado      = var.estado_programacion_openfigi
      entrada     = { origen = "scheduler" }
      descripcion = "OpenFIGI semanal: foto de los 72 tickers + GOOG, antes de silver."
    }
    silver-diario = {
      funcion     = "silver"
      horario     = var.horario_silver
      estado      = var.estado_programaciones_etapa1
      entrada     = { origen = "scheduler" }
      descripcion = "Bronze -> silver incremental después de los conectores."
    }
  }
}

resource "aws_scheduler_schedule" "etapa1" {
  for_each    = local.programaciones_etapa1
  name        = "${local.prefijo}-${each.key}"
  group_name  = aws_scheduler_schedule_group.eslabon.name
  description = each.value.descripcion

  schedule_expression          = each.value.horario
  schedule_expression_timezone = "America/New_York"
  state                        = each.value.estado

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.etapa1[each.value.funcion].arn
    role_arn = aws_iam_role.scheduler_etapa1.arn
    input    = jsonencode(each.value.entrada)

    retry_policy {
      maximum_retry_attempts       = 2
      maximum_event_age_in_seconds = 3600
    }
  }
}
