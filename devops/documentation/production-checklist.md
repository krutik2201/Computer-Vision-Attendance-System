# Production Readiness Checklist

## Security
- [ ] RBAC is strictly configured for Kubernetes.
- [ ] Network Policies applied to restrict inter-pod communication.
- [ ] Secrets are managed externally (e.g., HashiCorp Vault) and not hardcoded.
- [ ] Container images are scanned for vulnerabilities (Trivy in CI).
- [ ] Containers run as non-root users.
- [ ] TLS certificates are configured via Cert-Manager.

## Monitoring & Logging
- [ ] Prometheus is scraping all critical targets (Backend, AI Service, DB, Redis).
- [ ] Grafana dashboards are configured and accessible.
- [ ] Alerts are configured in Alertmanager for high CPU/Memory, Pod crashes, and API latency.
- [ ] Logs are aggregated centrally using Loki and Promtail.

## High Availability & Scaling
- [ ] Horizontal Pod Autoscaler (HPA) configured for Frontend, Backend, and AI Service.
- [ ] PostgreSQL and Redis are deployed in HA configuration or using managed services (e.g., RDS, ElastiCache).
- [ ] Node Affinity and Tolerations configured for GPU nodes.
- [ ] Liveness and Readiness probes are correctly configured.

## Data Protection & Recovery
- [ ] Automated daily database backups to S3/MinIO.
- [ ] Persistent Volume Claims use reliable StorageClasses with retain policies.
- [ ] Disaster recovery runbooks are documented and tested.

## Performance
- [ ] Load testing executed with k6 to ensure stability under expected load (1000+ concurrent requests).
- [ ] Database connection pooling configured (PgBouncer).
- [ ] Cache hit ratio optimized for Redis.

## MLOps
- [ ] MLflow tracks model versions and metrics.
- [ ] Inference latency is monitored and alerted if > 500ms.
