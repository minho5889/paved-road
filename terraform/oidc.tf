# GitHub Actions OIDC federation: no stored cloud keys, deploys only from
# this repo's main branch. The deploy role's Lambda scope is the project
# prefix — new services are covered automatically (manifest-driven naming).

variable "github_repo" {
  description = "owner/name of the GitHub repository allowed to deploy (set me!)"
  type        = string
  default     = "CHANGE-ME/CHANGE-ME"
}

variable "tf_state_bucket" {
  description = "Remote-state bucket (bootstrap_state.sh); empty = derived name"
  type        = string
  default     = ""
}

locals {
  state_bucket = var.tf_state_bucket != "" ? var.tf_state_bucket : "${local.project}-tfstate-${data.aws_caller_identity.me.account_id}"
}

resource "aws_iam_openid_connect_provider" "github" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
  thumbprint_list = [
    "6938fd4d98bab03faadb97b34396831e3780aea1",
    "1c58a3a8518e8759bf075b76b750d4f2df264fcd",
  ]
}

data "aws_iam_policy_document" "gha_trust" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github.arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:${var.github_repo}:ref:refs/heads/main"]
    }
  }
}

data "aws_iam_policy_document" "gha_deploy" {
  statement {
    sid     = "ServiceCode"
    effect  = "Allow"
    actions = ["lambda:UpdateFunctionCode", "lambda:GetFunction"]
    resources = [
      "arn:aws:lambda:${local.manifest.region}:${data.aws_caller_identity.me.account_id}:function:${local.project}-*",
    ]
  }
  statement {
    sid     = "SiteSync"
    effect  = "Allow"
    actions = ["s3:PutObject", "s3:DeleteObject", "s3:GetObject", "s3:ListBucket"]
    resources = [
      "arn:aws:s3:::${local.project}-*-site-${data.aws_caller_identity.me.account_id}",
      "arn:aws:s3:::${local.project}-*-site-${data.aws_caller_identity.me.account_id}/*",
    ]
  }
  statement {
    sid       = "Invalidate"
    effect    = "Allow"
    actions   = ["cloudfront:CreateInvalidation"]
    resources = ["arn:aws:cloudfront::${data.aws_caller_identity.me.account_id}:distribution/*"]
  }
  statement {
    # The SSM bridge: deploys read computed parameter names, never state.
    sid       = "SsmBridgeRead"
    effect    = "Allow"
    actions   = ["ssm:GetParameter"]
    resources = ["arn:aws:ssm:${local.manifest.region}:${data.aws_caller_identity.me.account_id}:parameter/${local.project}/*"]
  }
  statement {
    # terraform-plan.yml: init + plan -refresh=false -lock=false, state read only.
    sid       = "StateRead"
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:ListBucket"]
    resources = ["arn:aws:s3:::${local.state_bucket}", "arn:aws:s3:::${local.state_bucket}/*"]
  }
}

resource "aws_iam_role" "gha_deploy" {
  name                 = "${local.project}-gha-deploy"
  assume_role_policy   = data.aws_iam_policy_document.gha_trust.json
  max_session_duration = 3600
}

resource "aws_iam_role_policy" "gha_deploy" {
  name   = "deploy-permissions"
  role   = aws_iam_role.gha_deploy.id
  policy = data.aws_iam_policy_document.gha_deploy.json
}

output "gha_deploy_role_arn" {
  value       = aws_iam_role.gha_deploy.arn
  description = "Set as the GHA_DEPLOY_ROLE_ARN repo variable"
}
