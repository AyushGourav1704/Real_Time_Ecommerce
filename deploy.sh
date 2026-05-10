#!/bin/bash
set -e

AWS_REGION="us-east-1"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_BASE="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
PROJECT="ecom-analytics"

echo "==> Logging into ECR..."
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $ECR_BASE

echo "==> Creating ECR repositories..."
for repo in api processor producer; do
  aws ecr describe-repositories --repository-names "$PROJECT-$repo" \
    --region $AWS_REGION 2>/dev/null || \
  aws ecr create-repository --repository-name "$PROJECT-$repo" \
    --region $AWS_REGION --output none
done

echo "==> Building and pushing Docker images..."
for component in api processor producer; do
  IMAGE="$ECR_BASE/$PROJECT-$component:latest"
  docker build -f Dockerfile.$component -t $IMAGE .
  docker push $IMAGE
  echo "    Pushed: $IMAGE"
done

echo "==> Deploying with Terraform..."
cd infra
terraform init -upgrade -input=false
terraform apply -auto-approve -input=false \
  -var="ecr_api_image=$ECR_BASE/$PROJECT-api:latest" \
  -var="ecr_processor_image=$ECR_BASE/$PROJECT-processor:latest" \
  -var="ecr_producer_image=$ECR_BASE/$PROJECT-producer:latest"

echo ""
echo "✅ Deployed!"
echo "   Dashboard: $(terraform output -raw dashboard_url)"
