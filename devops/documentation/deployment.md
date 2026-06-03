# Deployment Guide

## Local Development (Docker Compose)
To start the entire stack locally for development or testing:

1. Ensure Docker and Docker Compose are installed.
2. Run the following command from the repository root:
   ```bash
   docker compose up -d
   ```
3. Access the services:
   - Frontend: `http://localhost:80`
   - Backend API: `http://localhost:8000`
   - Grafana: `http://localhost:3000`
   - pgAdmin: `http://localhost:5050`

## Kubernetes Deployment (Production)
The infrastructure can be deployed to a Kubernetes cluster using the provided manifests.

1. Provision the cluster using Terraform:
   ```bash
   cd devops/terraform
   terraform init
   terraform apply
   ```

2. Apply Kubernetes Manifests:
   ```bash
   cd devops/kubernetes
   kubectl apply -f 01-namespaces.yaml
   kubectl apply -f 02-database.yaml
   kubectl apply -f 03-backend.yaml
   kubectl apply -f 04-frontend.yaml
   kubectl apply -f 05-ai-service.yaml
   kubectl apply -f 06-ingress.yaml
   ```

3. Verify Deployment:
   ```bash
   kubectl get pods -n attendance-prod
   kubectl get svc -n attendance-prod
   kubectl get ingress -n attendance-prod
   ```

## CI/CD Deployment
The GitHub Actions pipelines are configured to automatically build and deploy changes to the `main` branch. Ensure the necessary secrets (e.g., `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`) are set in the GitHub repository settings.
