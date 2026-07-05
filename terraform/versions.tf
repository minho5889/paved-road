terraform {
  required_version = ">= 1.7"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.95"
    }
    archive = {
      source  = "hashicorp/archive"
      version = ">= 2.4"
    }
  }

  # Values via backend.hcl (scripts/bootstrap_state.sh) or CI -backend-config.
  backend "s3" {}
}

locals {
  manifest = jsondecode(file("${path.module}/../platform/manifest.json"))
  project  = local.manifest.project
  services = { for s in local.manifest.services : s.name => s }
}

provider "aws" {
  region = local.manifest.region
}

data "aws_caller_identity" "me" {}
