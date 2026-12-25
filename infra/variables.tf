variable "environnement" {
  description = "Nom de l'environnement (dev, recette, prod)"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "recette", "prod"], var.environnement)
    error_message = "L'environnement doit être dev, recette ou prod."
  }
}

variable "ports_dashboard" {
  description = "Port de l'hôte publié pour le dashboard, selon l'environnement"
  type        = map(number)
  default = {
    dev     = 8501
    recette = 8502
    prod    = 8503
  }
}

variable "version_app" {
  description = "Tag de l'image pfa-energie"
  type        = string
  default     = "1.0.0"
}