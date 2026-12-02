# Backup and Restore

## 1. What is backed up
| Data | Method | Frequency | Retention | Script |
|---|---|---|---|---|
| PostgreSQL | `pg_dump --format=custom` + SHA-256 | daily 02:17 UTC + before every deploy | 14 days local | `scripts/backup/backup-db.sh` |
| Uploaded files (`media`, `private_media` incl. KYC) | tar.gz of Docker volumes (read-only) | daily 02:37 UTC | 14 days local | `scripts/backup/backup-media.sh` |
| Redis | not backed up (cache/broker; AOF on disk only for restart safety) | - | - | - |
| Configuration | `/srv/plastic/.env` is **not** in backups - store it in a password manager / SSM | on change | - | - |

Backup directories are mode 700 on the encrypted data volume.

## 2. Off-instance copies (optional, extra cost)
Local backups die with the instance. Options:
- **S3**: set `BACKUP_S3_URI=s3://<bucket>/` in the environment; scripts upload with SSE (AES256). The CloudFormation bucket has versioning, public-access block, TLS-only, 90-day lifecycle on `db/`.
- **EBS snapshots**: AWS Backup / DLM policy on the data volume (daily, 7-14 retained).
Either choice incurs separate AWS charges; decision D-18 (RPO/RTO) must be made before go-live. Without one, **data loss on instance failure is possible**.

## 3. Restore procedure (database)
1. Pick the dump and verify the checksum: `sha256sum -c db-<ts>.dump.sha256`.
2. **Rehearse in scratch first**: restore into a throwaway Postgres container and run `python manage.py check`/smoke queries.
3. Production restore (destructive):
   ```bash
   sudo /srv/plastic/scripts/restore/restore-db.sh /srv/plastic/backups/db/db-<ts>.dump --yes-replace-database
   ```
   The script verifies the checksum, stops app services, takes a safety dump (`backups/pre-restore/`), `pg_restore --clean --if-exists`, restarts services.
4. Run `scripts/deployment/healthcheck.sh`; verify recent records; review the audit log for the gap window.
5. If the restored schema is older than the running code, redeploy the matching release (migrations are forward-only; restoring older data then running newer code applies migrations on start of deploy).

## 4. Restore procedure (media)
```bash
sudo /srv/plastic/scripts/restore/restore-media.sh /srv/plastic/backups/media/media-<ts>.tar.gz --yes-overwrite-media
```

## 5. Disaster recovery (instance lost)
Re-provision with `ec2-stack.yml` → `ec2-init.sh` → restore `.env` → deploy the last known-good image digest → restore DB and media from S3/snapshot → verify → update DNS if the Elastic IP changed. Expected RTO: hours (single-server design).

## 6. Testing the backups
A restore drill is a Phase 14 deliverable (row counts, checksums, app boot). Until a drill has passed, **the backups must be treated as unverified**. Not executed in Phase 1.
