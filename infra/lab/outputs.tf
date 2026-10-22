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
