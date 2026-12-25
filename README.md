# PFA Energie - DevOps

Projet de Fin d'Année (5DSIC-G1) - EMSI Casablanca  
Réalisé par : **Lamihi Abderrahmane**

## Objectif

Mise en place de la chaîne DevOps autour du projet PFA Energie (système d'analyse énergétique et de prédiction par microservices).

## Contenu du dépôt

- Code des 5 microservices FastAPI (auth, ingestion, analytics, detection, prediction)
- Dashboard Streamlit (dashboard/app.py)
- Datasets CSV (dataset_energie.csv, merged_daily_regional.csv)
- Dockerfile unique lançant les 5 microservices + Streamlit
- Pipeline CI/CD GitHub Actions (.github/workflows/ci-cd.yml)
- Infrastructure as Code avec Terraform (infra/)

## DevOps mis en place

| Outil | Rôle |
|---|---|
| Git / GitHub | Versionnement du code |
| Trello | Suivi des tâches |
| Confluence | Documentation |
| Docker | Empaquetage en image unique |
| GitHub Actions | CI/CD : validation, test, build |
| Terraform (Docker) | Infrastructure locale : réseau + image + conteneur |

## Infrastructure Terraform

Dossier infra/ (provider kreuzwerker/docker) :

- versions.tf : version Terraform et provider
- variables.tf : environnement (dev/recette/prod), ports, version
- main.tf : réseau Docker + image + conteneur
- outputs.tf : URL du dashboard
- terraform.tfvars : valeurs dev

### Lancer

    cd infra
    terraform init
    terraform plan
    terraform apply

Dashboard : http://localhost:8501

### Nettoyer

    cd infra
    terraform destroy

## Docker

    docker build -t pfa-energie:1.0.0 .
    docker run -p 8501:8501 pfa-energie:1.0.0

## CI/CD

Pipeline GitHub Actions (.github/workflows/ci-cd.yml) à chaque push sur main :

1. Checkout du code
2. Installation Python 3.12 + dépendances
3. Vérification syntaxique (py_compile) des 6 fichiers
4. Test des datasets CSV
5. Build de l'image Docker