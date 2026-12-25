terraform {
  required_version = ">= 1.6"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  # Sous Windows, décommenter si Terraform ne joint pas Docker Desktop :
  # host = "npipe:////./pipe/docker_engine"
}