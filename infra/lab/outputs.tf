output "bucket_bronze" {
  value = aws_s3_bucket.bronze.bucket
}

output "lambda_taiwan" {
  value = aws_lambda_function.taiwan.function_name
}

output "schedule_taiwan" {
  value = "${aws_scheduler_schedule_group.eslabon.name}/${aws_scheduler_schedule.taiwan.name}"
}

output "topico_alertas" {
  value = aws_sns_topic.alertas.arn
}

output "presupuesto" {
  value = aws_budgets_budget.mensual.name
}

output "rol_operador" {
  value = aws_iam_role.operador.arn
}

output "roles_con_freno" {
  description = "Roles a los que Budgets adjunta la política de freno al pasar el umbral."
  value       = local.roles_frenables
}

# ------------------------------------------------------------------ etapa 1
output "bucket_silver" {
  value = aws_s3_bucket.silver.bucket
}

output "lambdas_etapa1" {
  value = { for k, f in aws_lambda_function.etapa1 : k => f.function_name }
}

output "programaciones_etapa1" {
  value = { for k, s in aws_scheduler_schedule.etapa1 : k => "${s.group_name}/${s.name} (${s.state})" }
}

output "athena_workgroup" {
  value = aws_athena_workgroup.eslabon.name
}

output "glue_database" {
  value = aws_glue_catalog_database.eslabon.name
}

output "rol_backtest" {
  value = aws_iam_role.backtest.arn
}

output "registro_intentos" {
  value = "s3://${aws_s3_bucket.bronze.bucket}/registry/intentos/"
}
