terraform {
  required_version = ">= 1.10.0" # use_lockfile (bloqueo nativo de S3) requiere 1.10+

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.7"
    }
  }

  # Estado remoto en el bucket que crea infra/bootstrap. Sin DynamoDB: el candado es un
  # objeto .tflock en el mismo bucket (use_lockfile).
  backend "s3" {
    bucket       = "eslabon-tfstate-881953411486"
    key          = "lab/terraform.tfstate"
    region       = "us-east-1"
    profile      = "default"
    encrypt      = true
    use_lockfile = true
  }
}
