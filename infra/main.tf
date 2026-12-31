# Model Board: static catalog + scheduled catalog agents.

terraform {
  required_version = ">= 1.6"
  required_providers {
    aws     = { source = "hashicorp/aws", version = "~> 6.0" }
    archive = { source = "hashicorp/archive", version = "~> 2.4" }
  }
}

variable "region" {
  type    = string
  default = "us-east-1"
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "model-board" }
  }
}

locals {
  name = "model-board"
  site_files = {
    "index.html" = "text/html; charset=utf-8"
    "app.js"     = "text/javascript; charset=utf-8"
    "style.css"  = "text/css; charset=utf-8"
    "models.json" = "application/json; charset=utf-8"
  }
}

resource "aws_s3_bucket" "this" {
  for_each      = toset(["site", "events"])
  bucket_prefix = "${local.name}-${each.key}-"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "this" {
  for_each                = aws_s3_bucket.this
  bucket                  = each.value.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_object" "site" {
  for_each      = local.site_files
  bucket        = aws_s3_bucket.this["site"].id
  key           = each.key
  source        = "${path.module}/../web/${each.key}"
  etag          = filemd5("${path.module}/../web/${each.key}")
  content_type  = each.value
  cache_control = each.key == "models.json" ? "public, max-age=60" : "public, max-age=300"
}

resource "aws_cloudfront_origin_access_control" "site" {
  name                              = local.name
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

data "aws_cloudfront_cache_policy" "optimized" {
  name = "Managed-CachingOptimized"
}

resource "aws_cloudfront_distribution" "site" {
  enabled             = true
  comment             = "Model Board"
  default_root_object = "index.html"
  price_class         = "PriceClass_100"

  origin {
    origin_id                = "site"
    domain_name              = aws_s3_bucket.this["site"].bucket_regional_domain_name
    origin_access_control_id = aws_cloudfront_origin_access_control.site.id
  }

  default_cache_behavior {
    target_origin_id       = "site"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    compress               = true
    cache_policy_id        = data.aws_cloudfront_cache_policy.optimized.id
  }

  restrictions {
    geo_restriction { restriction_type = "none" }
  }
  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

resource "aws_s3_bucket_policy" "site" {
  bucket = aws_s3_bucket.this["site"].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "cloudfront.amazonaws.com" }
      Action    = "s3:GetObject"
      Resource  = "${aws_s3_bucket.this["site"].arn}/*"
      Condition = { StringEquals = { "AWS:SourceArn" = aws_cloudfront_distribution.site.arn } }
    }]
  })
}

data "archive_file" "agents" {
  type        = "zip"
  output_path = "${path.module}/.build/agents.zip"
  source_dir  = "${path.module}/.."
  excludes    = [".data", "infra", "tests", "web", "README.md", ".gitignore", ".git"]
}

resource "aws_iam_role" "agents" {
  name = "${local.name}-agents"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

resource "aws_cloudwatch_log_group" "agents" {
  name              = "/aws/lambda/${local.name}-agents"
  retention_in_days = 14
}

resource "aws_iam_role_policy" "agents" {
  name = "catalog-agents"
  role = aws_iam_role.agents.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject"], Resource = [
        "${aws_s3_bucket.this["site"].arn}/models.json",
        "${aws_s3_bucket.this["events"].arn}/events.jsonl",
      ] },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.agents.arn}:*" },
    ]
  })
}

resource "aws_lambda_function" "agents" {
  function_name    = "${local.name}-agents"
  role             = aws_iam_role.agents.arn
  runtime          = "python3.13"
  architectures    = ["arm64"]
  handler          = "agents.lambda_handler.handler"
  timeout          = 60
  memory_size      = 256
  filename         = data.archive_file.agents.output_path
  source_code_hash = data.archive_file.agents.output_base64sha256
  environment {
    variables = {
      SITE_BUCKET  = aws_s3_bucket.this["site"].id
      EVENT_BUCKET = aws_s3_bucket.this["events"].id
    }
  }
}

resource "aws_cloudwatch_event_rule" "schedule" {
  name                = "${local.name}-every-six-hours"
  schedule_expression = "rate(6 hours)"
}

resource "aws_cloudwatch_event_target" "agents" {
  rule = aws_cloudwatch_event_rule.schedule.name
  arn  = aws_lambda_function.agents.arn
}

resource "aws_lambda_permission" "events" {
  statement_id  = "AllowEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.agents.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.schedule.arn
}

output "site_url" {
  value = "https://${aws_cloudfront_distribution.site.domain_name}"
}

output "site_bucket" {
  value = aws_s3_bucket.this["site"].id
}

output "event_bucket" {
  value = aws_s3_bucket.this["events"].id
}
