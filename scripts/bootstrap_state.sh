#!/usr/bin/env bash
# One-time Terraform remote-state bootstrap: versioned private S3 bucket,
# backend.hcl, and the follow-up steps printed. Project name comes from the
# manifest so the bucket name is deterministic.
set -euo pipefail

REGION="${1:-us-east-1}"
PROJECT=$(python3 -c "import json;print(json.load(open('platform/manifest.json'))['project'])")
[ "$PROJECT" != "CHANGE-ME" ] || { echo "set platform/manifest.json project first"; exit 1; }
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET="${PROJECT}-tfstate-${ACCOUNT_ID}"

if ! aws s3api head-bucket --bucket "$BUCKET" 2>/dev/null; then
  if [ "$REGION" = "us-east-1" ]; then
    aws s3api create-bucket --bucket "$BUCKET" --region "$REGION"
  else
    aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" \
      --create-bucket-configuration LocationConstraint="$REGION"
  fi
fi
aws s3api put-bucket-versioning --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled
aws s3api put-public-access-block --bucket "$BUCKET" \
  --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

cat > terraform/backend.hcl <<EOF
bucket       = "${BUCKET}"
key          = "${PROJECT}/terraform.tfstate"
region       = "${REGION}"
use_lockfile = true
EOF

cat <<EOF

State bucket ready: ${BUCKET}
Next:
  1. cd terraform && terraform init -backend-config=backend.hcl && terraform apply
  2. GitHub repo variables: AWS_REGION=${REGION}, TF_STATE_BUCKET=${BUCKET},
     GHA_DEPLOY_ROLE_ARN=(terraform output -raw gha_deploy_role_arn)
EOF
