terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

module "vpc" {
  source = "terraform-aws-modules/vpc/aws"

  name = "attendance-vpc"
  cidr = "10.0.0.0/16"

  azs             = ["${var.aws_region}a", "${var.aws_region}b", "${var.aws_region}c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]

  enable_nat_gateway = true
  single_nat_gateway = true

  tags = {
    Environment = "prod"
    Project     = "attendance-system"
  }
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 19.0"

  cluster_name    = "attendance-cluster"
  cluster_version = "1.28"

  cluster_endpoint_public_access = true

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {
    general = {
      desired_size = 3
      min_size     = 3
      max_size     = 6

      instance_types = ["t3.large"]
      capacity_type  = "ON_DEMAND"
    }

    gpu_nodes = {
      desired_size = 1
      min_size     = 1
      max_size     = 3

      instance_types = ["g4dn.xlarge"]
      capacity_type  = "ON_DEMAND"
      
      labels = {
        "cloud.google.com/gke-accelerator" = "nvidia-tesla-t4"
      }
      taints = [
        {
          key    = "nvidia.com/gpu"
          value  = "true"
          effect = "NO_SCHEDULE"
        }
      ]
    }
  }

  tags = {
    Environment = "prod"
    Project     = "attendance-system"
  }
}

resource "aws_s3_bucket" "attendance_storage" {
  bucket = "attendance-system-storage-bucket"
  
  tags = {
    Environment = "prod"
  }
}

resource "aws_s3_bucket_versioning" "attendance_storage_versioning" {
  bucket = aws_s3_bucket.attendance_storage.id
  versioning_configuration {
    status = "Enabled"
  }
}
