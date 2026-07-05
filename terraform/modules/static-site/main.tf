variable "project" { type = string }
variable "name" { type = string }
variable "api_url" {
  type    = string
  default = null
}
variable "api_function_name" {
  type    = string
  default = null
}

data "aws_caller_identity" "me" {}

locals {
  bucket_name = "${var.project}-${var.name}-site-${data.aws_caller_identity.me.account_id}"
  wire_api    = var.api_url != null
  # AWS managed policies (stable public IDs)
  cache_optimized    = "658327ea-f89d-4fab-a63d-7e88639e58f6" # CachingOptimized
  cache_disabled     = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad" # CachingDisabled
  origin_except_host = "b689b0a8-53d0-40ab-baf2-68738e2966ac" # AllViewerExceptHostHeader
  api_domain         = local.wire_api ? replace(replace(var.api_url, "https://", ""), "/", "") : null
}

resource "aws_s3_bucket" "site" {
  bucket = local.bucket_name
}

resource "aws_s3_bucket_public_access_block" "site" {
  bucket                  = aws_s3_bucket.site.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_policy" "site" {
  bucket = aws_s3_bucket.site.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "CloudFrontOACRead"
      Effect    = "Allow"
      Principal = { Service = "cloudfront.amazonaws.com" }
      Action    = "s3:GetObject"
      Resource  = "${aws_s3_bucket.site.arn}/*"
      Condition = {
        StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.site.arn }
      }
    }]
  })
}

resource "aws_cloudfront_origin_access_control" "s3" {
  name                              = "${var.project}-${var.name}-s3-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_origin_access_control" "lambda" {
  count                             = local.wire_api ? 1 : 0
  name                              = "${var.project}-${var.name}-lambda-oac"
  origin_access_control_origin_type = "lambda"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_distribution" "site" {
  enabled             = true
  comment             = "${var.project}-${var.name}"
  default_root_object = "index.html"
  price_class         = "PriceClass_100"

  origin {
    origin_id                = "site-s3"
    domain_name              = aws_s3_bucket.site.bucket_regional_domain_name
    origin_access_control_id = aws_cloudfront_origin_access_control.s3.id
  }

  dynamic "origin" {
    for_each = local.wire_api ? [1] : []
    content {
      origin_id                = "api-lambda"
      domain_name              = local.api_domain
      origin_access_control_id = aws_cloudfront_origin_access_control.lambda[0].id
      custom_origin_config {
        http_port              = 80
        https_port             = 443
        origin_protocol_policy = "https-only"
        origin_ssl_protocols   = ["TLSv1.2"]
        origin_read_timeout    = 60 # streaming responses run long
      }
    }
  }

  default_cache_behavior {
    target_origin_id       = "site-s3"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    cache_policy_id        = local.cache_optimized
    compress               = true
  }

  dynamic "ordered_cache_behavior" {
    for_each = local.wire_api ? [1] : []
    content {
      path_pattern             = "/api/*"
      target_origin_id         = "api-lambda"
      viewer_protocol_policy   = "https-only"
      allowed_methods          = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
      cached_methods           = ["GET", "HEAD"]
      cache_policy_id          = local.cache_disabled
      origin_request_policy_id = local.origin_except_host # function URLs need their own Host
    }
  }

  custom_error_response {
    error_code         = 403
    response_code      = 200
    response_page_path = "/index.html"
  }
  custom_error_response {
    error_code         = 404
    response_code      = 200
    response_page_path = "/index.html"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

# Only this distribution may invoke the api lambda's IAM-auth URL.
resource "aws_lambda_permission" "api" {
  count                  = local.wire_api ? 1 : 0
  statement_id           = "AllowCloudFrontOAC-${var.name}"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = var.api_function_name
  principal              = "cloudfront.amazonaws.com"
  source_arn             = aws_cloudfront_distribution.site.arn
  function_url_auth_type = "AWS_IAM"
}

# The SSM bridge: distribution IDs are random (not computable like our
# names), so deploys read these deterministically-named parameters instead
# of Terraform state.
resource "aws_ssm_parameter" "distribution_id" {
  name  = "/${var.project}/${var.name}/distribution-id"
  type  = "String"
  value = aws_cloudfront_distribution.site.id
}

resource "aws_ssm_parameter" "site_bucket" {
  name  = "/${var.project}/${var.name}/site-bucket"
  type  = "String"
  value = aws_s3_bucket.site.id
}

output "url" {
  value = "https://${aws_cloudfront_distribution.site.domain_name}"
}
