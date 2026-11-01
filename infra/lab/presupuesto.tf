# Control de gasto (ARQUITECTURA-NUBE §6), acotado a Eslabón:
#
# 1. Presupuesto de 50 USD/mes filtrado por la etiqueta de costo proyecto=eslabon. Alertas por
#    correo al 50/80/100 % real y al 100 % pronosticado.
# 2. Freno al 120 % real: Budget Action que adjunta una política de denegación total SOLO a los
#    roles de Eslabón (Lambda, Scheduler, operador). Nunca a usuarios ni a roles de otros proyectos.
#    No hay SCP ni deny global.
#
# IMPORTANTE: el filtro por etiqueta no ve gasto hasta que la etiqueta `proyecto` esté ACTIVA
# como etiqueta de asignación de costos (Billing > Cost allocation tags) y pasen hasta 24 h.

locals {
  # Roles a los que el freno les adjunta la denegación. Al agregar roles de cómputo nuevos
  # (Step Functions, Fargate...), súmalos aquí.
  # El archivador de Taiwán y su scheduler quedan FUERA a propósito (D-034, resuelve P-11): cuestan centavos y un
  # periodo sin archivar no siempre se recupera (L-008). Conservan su alarma de errores y los correos de presupuesto.
  roles_frenables = [
    aws_iam_role.operador.name,
    # Etapa 1
    aws_iam_role.etapa1["alpaca"].name,
    aws_iam_role.etapa1["tiingo"].name,
    aws_iam_role.etapa1["silver"].name,
    aws_iam_role.etapa1["fred"].name,
    aws_iam_role.etapa1["sec"].name,
    aws_iam_role.etapa1["banxico"].name,
    aws_iam_role.etapa1["openfigi"].name,
    aws_iam_role.scheduler_etapa1.name,
    aws_iam_role.backtest.name,
  ]

  # Patrón de ARN de los roles de cómputo de Eslabón (usado en políticas de recurso). No incluye el
  # rol de ejecución de Budgets: si se negara a sí mismo, ya no podría quitar el freno.
  arns_roles_eslabon = [
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-taiwan-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-scheduler-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-operador",
    # Etapa 1 (scheduler-etapa1 ya entra en scheduler-*)
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-alpaca-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-tiingo-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-silver-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-fred-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-sec-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-banxico-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-openfigi-*",
    "arn:${local.particion}:iam::${local.cuenta}:role/${local.prefijo}-backtest-*",
  ]
}

resource "aws_budgets_budget" "mensual" {
  name         = "${local.prefijo}-mensual-${var.presupuesto_mensual_usd}usd"
  budget_type  = "COST"
  limit_amount = tostring(var.presupuesto_mensual_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  cost_filter {
    name   = "TagKeyValue"
    values = ["user:proyecto$eslabon"]
  }

  dynamic "notification" {
    for_each = [50, 80, 100]
    content {
      comparison_operator        = "GREATER_THAN"
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      notification_type          = "ACTUAL"
      subscriber_email_addresses = [var.correo_alertas]
    }
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.correo_alertas]
  }

  tags = {
    flujo = "control-gasto"
  }
}

# ------------------------------------------------------------------ política del freno
# Denegación total para los roles de Eslabón: la Lambda deja de escribir, Scheduler ya no puede
# invocarla y el operador queda sin permisos. Se quita desde Budgets (o detach manual) cuando
# Kike lo decida; ver infra/README.md.
data "aws_iam_policy_document" "freno" {
  statement {
    sid       = "FrenoDeGastoEslabon"
    effect    = "Deny"
    actions   = ["*"]
    resources = ["*"]
  }
}

resource "aws_iam_policy" "freno" {
  name        = "${local.prefijo}-freno-gasto"
  description = "Freno de gasto de Eslabón: Budgets la adjunta a los roles de Eslabón al pasar el umbral. NO adjuntar a nada más."
  policy      = data.aws_iam_policy_document.freno.json
  tags        = { flujo = "control-gasto" }
}

# ------------------------------------------------------------------ rol de ejecución de Budgets
data "aws_iam_policy_document" "confianza_budgets" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["budgets.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.cuenta]
    }
    # Sin condición aws:SourceArn: si Budgets no la enviara, el freno fallaría en silencio.
  }
}

resource "aws_iam_role" "budgets_freno" {
  name               = "${local.prefijo}-budgets-freno-rol"
  description        = "Lo asume AWS Budgets para adjuntar/quitar la política de freno a los roles de Eslabón."
  assume_role_policy = data.aws_iam_policy_document.confianza_budgets.json
  tags               = { flujo = "control-gasto" }
}

# Mínimo: solo puede adjuntar/quitar ESA política y solo a ESOS roles.
data "aws_iam_policy_document" "budgets_freno" {
  statement {
    sid     = "AdjuntaSoloElFrenoASoloRolesEslabon"
    actions = ["iam:AttachRolePolicy", "iam:DetachRolePolicy"]
    resources = [
      for r in local.roles_frenables : "arn:${local.particion}:iam::${local.cuenta}:role/${r}"
    ]

    condition {
      test     = "ArnEquals"
      variable = "iam:PolicyARN"
      values   = [aws_iam_policy.freno.arn]
    }
  }
}

resource "aws_iam_role_policy" "budgets_freno" {
  name   = "adjunta-freno"
  role   = aws_iam_role.budgets_freno.id
  policy = data.aws_iam_policy_document.budgets_freno.json
}

resource "aws_budgets_budget_action" "freno" {
  budget_name        = aws_budgets_budget.mensual.name
  action_type        = "APPLY_IAM_POLICY"
  approval_model     = "AUTOMATIC"
  notification_type  = "ACTUAL"
  execution_role_arn = aws_iam_role.budgets_freno.arn

  action_threshold {
    action_threshold_type  = "PERCENTAGE"
    action_threshold_value = var.umbral_freno_pct
  }

  definition {
    iam_action_definition {
      policy_arn = aws_iam_policy.freno.arn
      roles      = local.roles_frenables
    }
  }

  subscriber {
    subscription_type = "EMAIL"
    address           = var.correo_alertas
  }

  tags = { flujo = "control-gasto" }

  depends_on = [aws_iam_role_policy.budgets_freno]
}
