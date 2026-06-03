#!/bin/bash

# Configuration
BACKUP_DIR="/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
DB_CONTAINER="postgres"
DB_USER="postgres"
DB_NAME="attendance"
S3_BUCKET="s3://attendance-system-storage-bucket/backups/"

# Create backup directory if not exists
mkdir -p "$BACKUP_DIR"

# Database Backup
echo "Starting database backup..."
docker exec -t $DB_CONTAINER pg_dumpall -c -U $DB_USER > "$BACKUP_DIR/db_backup_$TIMESTAMP.sql"
gzip "$BACKUP_DIR/db_backup_$TIMESTAMP.sql"

# Upload to S3
echo "Uploading to S3..."
aws s3 cp "$BACKUP_DIR/db_backup_$TIMESTAMP.sql.gz" "$S3_BUCKET"

# Cleanup old backups (older than 7 days locally)
echo "Cleaning up old backups..."
find "$BACKUP_DIR" -type f -name "*.sql.gz" -mtime +7 -exec rm {} \;

echo "Backup completed successfully!"
