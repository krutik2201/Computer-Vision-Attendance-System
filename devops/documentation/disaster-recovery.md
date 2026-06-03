# Disaster Recovery Plan

## Overview
This document outlines the disaster recovery procedures for the Computer Vision Attendance System.

## Recovery Time Objective (RTO) and Recovery Point Objective (RPO)
- **RTO**: 4 Hours
- **RPO**: 1 Hour

## Database Restoration (PostgreSQL)
If the primary database fails or data is corrupted:

1. Locate the latest backup in the MinIO/S3 bucket:
   ```bash
   aws s3 ls s3://attendance-system-storage-bucket/backups/
   ```
2. Download the backup:
   ```bash
   aws s3 cp s3://attendance-system-storage-bucket/backups/db_backup_TIMESTAMP.sql.gz .
   ```
3. Decompress and restore:
   ```bash
   gunzip db_backup_TIMESTAMP.sql.gz
   cat db_backup_TIMESTAMP.sql | kubectl exec -i -n attendance-prod postgres-0 -- psql -U postgres -d attendance
   ```

## Object Storage Restoration (MinIO)
In the event of MinIO failure, objects are replicated or versioned. To restore a specific version:
1. Use `mc` (MinIO Client) to list versions.
2. Restore to the desired state.
*Note: If using AWS S3, use the AWS console to manage versioned objects.*

## Cluster Total Failure
If the entire Kubernetes cluster is lost:
1. Re-run Terraform to provision a new cluster:
   ```bash
   cd devops/terraform
   terraform apply
   ```
2. Update `kubectl` context:
   ```bash
   aws eks update-kubeconfig --name attendance-cluster
   ```
3. Re-apply all Kubernetes manifests from the Git repository (GitOps approach).
4. Restore the database from the latest S3 backup.
5. Verify services are running and update DNS/Ingress records if IP addresses changed.

## Contact List
- Cloud Architect: devops@example.com
- Security Engineer: security@example.com
- On-Call SRE: PagerDuty / +1-555-0199
