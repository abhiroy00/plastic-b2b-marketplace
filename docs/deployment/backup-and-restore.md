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

**D-18 decided 2026-12-04: RPO 24h / RTO 4h.** A daily `pg_dump`/EBS snapshot is acceptable (up to 24h of data loss in the worst case); a restore must complete within 4h. Which off-instance copy (S3 vs EBS snapshot) and its cost remain open, deferred to Phase 15's AWS provisioning (D-17) - until one is provisioned, **data loss on instance failure beyond the local 14-day retention is possible**.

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

**Drill executed 2026-12-04 (Phase 14), against the local dev database (`plastic_b2b`, synthetic seed data, 14 organisations) - this exercises the dump/restore mechanism itself, not production-scale timing or the S3/off-instance path, which do not exist until Phase 15 provisions them:**

1. Baseline row count captured (`organizations_organization`: 14 rows).
2. `pg_dump -Fc` (custom format): **1s**, 188 KB output.
3. A marker row was inserted after the dump, to prove the restore recovers only the backed-up point in time (not a live copy).
4. Restore into a throwaway database (`createdb` + `pg_restore`): **0s**.
5. Verified: restored row count = 14 (matches baseline); the post-dump marker row is **absent** from the restore, confirming point-in-time correctness.
6. Cleanup: marker row removed from the working database, throwaway database dropped.

Both steps completed in under 2 seconds combined on this dev-scale dataset, well inside the 4-hour RTO target (D-18) - but this timing **does not represent production scale** (real data volume, network transfer from S3, a cold EC2 instance boot, Docker image pull, migrations). A second drill at production scale, on the real deployment target, is still required before go-live and is deferred to Phase 15. The checksum step (`sha256sum -c`), the media/KYC restore path, and the full disaster-recovery sequence (§5) were **not exercised** this pass - only the database dump/restore core mechanism was. Not executed in Phase 1-13.
