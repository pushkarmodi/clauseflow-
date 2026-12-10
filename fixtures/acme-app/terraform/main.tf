terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}

provider "aws" {
  region = "eu-west-1"
}

provider "aws" {
  alias  = "dr"
  region = "us-east-1"
}

resource "aws_s3_bucket" "attachments" {
  bucket = "acme-support-attachments-eu"
}

resource "aws_s3_bucket_server_side_encryption_configuration" "attachments" {
  bucket = aws_s3_bucket.attachments.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
  }
}

resource "aws_s3_bucket" "backups" {
  provider = aws.dr
  bucket   = "acme-support-backups-us"
}

resource "aws_s3_bucket_server_side_encryption_configuration" "backups" {
  provider = aws.dr
  bucket   = aws_s3_bucket.backups.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
  }
}

resource "aws_db_instance" "primary" {
  identifier        = "acme-support-primary"
  engine            = "postgres"
  instance_class    = "db.m6g.large"
  allocated_storage = 100
  storage_encrypted = true
}

resource "aws_db_instance" "analytics" {
  identifier        = "acme-support-analytics"
  engine            = "postgres"
  instance_class    = "db.m6g.large"
  allocated_storage = 50
  storage_encrypted = false
}

resource "aws_db_instance" "replica_us" {
  provider            = aws.dr
  identifier          = "acme-support-replica-us"
  engine              = "postgres"
  instance_class      = "db.m6g.large"
  replicate_source_db = aws_db_instance.primary.arn
  storage_encrypted   = true
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/acme/api"
  retention_in_days = 365
}

resource "aws_cloudwatch_log_group" "worker" {
  name              = "/acme/worker"
  retention_in_days = 60
}

resource "aws_sqs_queue" "exports" {
  name                    = "acme-exports"
  sqs_managed_sse_enabled = false
}
