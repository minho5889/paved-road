# Every manifest entry becomes infrastructure — no per-service wiring, ever.
locals {
  lambdas = { for s in local.manifest.services : s.name => s if s.type == "lambda" }
  sites   = { for s in local.manifest.services : s.name => s if s.type == "site" }
}

module "service" {
  source   = "./modules/lambda-service"
  for_each = local.lambdas

  project    = local.project
  name       = each.key
  source_dir = "${path.module}/../services/${each.key}/src"
  memory_mb  = each.value.memory_mb
  timeout_s  = each.value.timeout_s
  url        = each.value.url
}

module "site" {
  source   = "./modules/static-site"
  for_each = local.sites

  project           = local.project
  name              = each.key
  api_url           = try(each.value.api_service, null) != null ? module.service[each.value.api_service].url : null
  api_function_name = try(each.value.api_service, null) != null ? module.service[each.value.api_service].function_name : null
}

output "service_urls" {
  value       = { for name, m in module.service : name => m.url }
  description = "Lambda function URLs (public or IAM-auth)"
}

output "site_urls" {
  value       = { for name, m in module.site : name => m.url }
  description = "CloudFront URLs per site"
}

output "service_names" {
  value       = { for name, m in module.service : name => m.function_name }
  description = "Deployed function names (<project>-<service>)"
}
