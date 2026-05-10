variable "aws_region"               { default = "us-east-1" }
variable "project"                  { default = "ecom-analytics" }
variable "ecr_api_image"            { description = "ECR image URI for the API" }
variable "ecr_processor_image"      { description = "ECR image URI for the stream processor" }
variable "ecr_producer_image"       { description = "ECR image URI for the event producer" }
variable "api_key"                  { description = "API key for dashboard auth"; sensitive = true }
variable "alert_revenue_threshold" { default = 10000 }
variable "alert_orders_threshold"  { default = 100 }
