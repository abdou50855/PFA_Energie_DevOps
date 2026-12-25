output "environnement" {
  value = local.env
}

output "reseau" {
  value = docker_network.reseau.name
}

output "url_dashboard" {
  value = "http://localhost:${lookup(var.ports_dashboard, local.env, 8501)}"
}