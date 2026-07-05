variable "project" { type = string }
variable "name" { type = string }
variable "source_dir" { type = string }
variable "memory_mb" { type = number }
variable "timeout_s" { type = number }
variable "url" {
  type = string # "none" | "public" | "iam"
  validation {
    condition     = contains(["none", "public", "iam"], var.url)
    error_message = "url must be none, public, or iam."
  }
}

data "archive_file" "src" {
  type        = "zip"
  source_dir  = var.source_dir
  output_path = "${path.module}/.build/${var.project}-${var.name}.zip"
}

resource "aws_iam_role" "this" {
  name = "${var.project}-${var.name}-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "logs" {
  role       = aws_iam_role.this.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_lambda_function" "this" {
  function_name = "${var.project}-${var.name}"
  role          = aws_iam_role.this.arn
  runtime       = "python3.13"
  architectures = ["x86_64"]
  handler       = "effects.lambda_handler"
  memory_size   = var.memory_mb
  timeout       = var.timeout_s

  filename         = data.archive_file.src.output_path
  source_code_hash = data.archive_file.src.output_base64sha256
}

# Standard posture is "iam" (SigV4 callers only — e.g. CloudFront OAC from a
# site service). "public" is the recorded exception (ENGINEERING-STANDARD §6)
# for endpoints that must accept unsigned callers.
resource "aws_lambda_function_url" "this" {
  count              = var.url == "none" ? 0 : 1
  function_name      = aws_lambda_function.this.function_name
  authorization_type = var.url == "public" ? "NONE" : "AWS_IAM"
}

output "function_name" {
  value = aws_lambda_function.this.function_name
}

output "url" {
  value = var.url == "none" ? null : aws_lambda_function_url.this[0].function_url
}
