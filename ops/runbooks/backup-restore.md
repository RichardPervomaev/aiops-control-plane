# Backup / Restore

## Backup
make backup-state

## Restore
make restore-state BACKUP_DIR=/path/to/backup

## Validate
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/aiops/portal/state
