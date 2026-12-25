locals {
  env     = terraform.workspace == "default" ? var.environnement : terraform.workspace
  prefixe = "${local.env}-pfa-energie"
}

# ---------- Réseau Docker
resource "docker_network" "reseau" {
  name = "${local.prefixe}-net"
}

# ---------- Image construite depuis ton Dockerfile
resource "docker_image" "pfa_energie" {
  name         = "pfa-energie:${var.version_app}"
  keep_locally = true

  build {
    context = "${path.module}/.."
  }
}

# ---------- Conteneur : 5 microservices + Streamlit dans une seule image
resource "docker_container" "pfa_energie" {
  name    = "${local.prefixe}-app"
  image   = docker_image.pfa_energie.image_id
  restart = "unless-stopped"

  ports {
    internal = 8501
    external = lookup(var.ports_dashboard, local.env, 8501)
  }

  networks_advanced {
    name = docker_network.reseau.name
  }
}