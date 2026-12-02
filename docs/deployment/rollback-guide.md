# Rollback Guide

Application rollback and database rollback are **separate decisions**. Migrations are never reversed automatically.

## 1. Application rollback (images only)
Automatic: if post-deploy verification fails, `deploy.sh` restores `releases/previous.env` images.

Manual:
```bash
# previous release recorded by the last deploy
sudo /srv/plastic/scripts/deployment/rollback.sh
# or an explicit earlier version (immutable references only)
sudo /srv/plastic/scripts/deployment/rollback.sh ghcr.io/<owner>/plastic-b2b-backend@sha256:<d> ghcr.io/<owner>/plastic-b2b-edge@sha256:<d>
```
It starts the older containers, waits for health, updates `current.env`, and runs the public health check. The CI/CD workflow can also be re-run for an older commit.

## 2. Is the old code compatible with the current schema?
Migrations applied by the newer release remain. Rolling back is safe only if the newer migrations were **backward-compatible** (additive: new nullable columns/tables). Rules for authors:
- Use expand → migrate data → contract across **two releases**; never drop/rename a column in the same release that stops using it.
- Mark any destructive or non-additive migration in the PR template's deployment notes.
- Take a manual dump before such a release (`backup-db.sh`).

## 3. Database rollback (rare, deliberate)
Options, in order of preference:
1. Forward fix (new migration/hotfix).
2. Restore from the pre-deployment dump ([backup-and-restore](backup-and-restore.md)) - **loses data written since**; requires business sign-off.
3. `migrate <app> <previous_migration>` only for migrations proven reversible and data-safe, executed manually by an engineer.

## 4. Decision flow
```mermaid
flowchart TD
    F[Deployment problem] --> H{Health check failed?}
    H -- yes --> A[Auto restore previous images]
    H -- no --> B{Bug found later}
    B --> C{Schema compatible with old code?}
    C -- yes --> R[rollback.sh]
    C -- no --> X[Forward fix or restore decision with business sign-off]
```

## 5. After any rollback
Record the incident, the commit/digest involved, and follow-up tasks in `docs/project-status.md`; confirm monitoring/alerts returned to normal.
