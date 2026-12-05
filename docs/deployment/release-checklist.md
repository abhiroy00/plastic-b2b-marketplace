# Release / Go-Live Checklist

**Status: drafted in Phase 15 prep; never executed - no AWS resources exist, and
production deployment stays disabled (`PRODUCTION_DEPLOY_ENABLED` unset) until the client
gives explicit approval, per CLAUDE.md.** This is the sequence to follow once D-17 (AWS
account/region/domain/budget) is decided and approval is given.

## 1. Pre-requisites (must all be true before starting)
- [ ] D-17 decided: AWS account, region (`ap-south-1` preferred), domain name, budget
  approved.
- [ ] D-19 decided: licence/ownership terms for the handed-over code.
- [ ] D-20 decided: GitHub organisation vs personal account for the repository (affects
  where branch protection and the deploy OIDC role point).
- [ ] D-21 decided: whether a staging environment is provisioned before production.
- [ ] UAT plan (`docs/testing/uat-plan.md`) executed with no open blocker-severity defects,
  and the client has signed off in writing.
- [ ] Independent penetration test completed with no unresolved critical/high finding (see
  `docs/security/security-checklist.md`) - **this is currently NOT RUN and is a hard
  blocker for go-live**, not something a later step can skip past.
- [ ] Load/concurrency test executed on the real Linux/Gunicorn target with acceptable
  results (see `docs/security/security-checklist.md`) - **also currently NOT RUN**.
- [ ] `PRODUCTION_DEPLOY_ENABLED` explicitly set to `true` by the client's decision, not by
  an agent's own initiative (CLAUDE.md: "Do not run AWS resource-creation commands... or
  enable the deploy workflow without explicit approval").

## 2. Infrastructure provisioning (when approved)
Full commands and parameters are in `docs/deployment/aws-ec2-setup.md` - this is the
ordered summary:
1. `cloudformation deploy` the EC2 stack (`infrastructure/aws/ec2-stack.yml`): instance,
   security group (80/443 only, no SSH), IAM role, encrypted EBS volumes, CloudWatch
   alarms, optional S3 bucket.
2. `cloudformation deploy` the GitHub OIDC deploy role
   (`infrastructure/aws/github-oidc-deploy-role.yml`), scoped to the `production`
   GitHub Environment.
3. Store the GHCR pull token in SSM Parameter Store (`SecureString`).
4. Point DNS (the domain decided in D-17) at the instance's Elastic IP.
5. Run `scripts/setup/ec2-init.sh` via SSM Session Manager (no SSH) to initialise the host:
   Docker, the data volume, Nginx bootstrap config.
6. Obtain the Let's Encrypt certificate (HTTP-01 challenge against the now-DNS-pointed
   domain), then switch Nginx to the HTTPS template.

## 3. First deployment
1. Configure GitHub repository variables: `AWS_DEPLOY_ROLE_ARN`, `AWS_REGION`,
   `EC2_INSTANCE_ID`, `DEPLOY_BUCKET`, `PUBLIC_HOST`, and `PRODUCTION_DEPLOY_ENABLED=true`.
2. Configure the `production` GitHub Environment with required reviewers (the manual
   approval gate for every deploy).
3. Populate `.env.production` on the instance from `.env.production.example` with real
   secrets (`DJANGO_SECRET_KEY`, DB credentials, Razorpay live keys if D-02/D-03's
   dev-stub is being retired, email provider credentials per D-16) - **never commit this
   file**.
4. Trigger `.github/workflows/deploy.yml` (push to `main`, or `workflow_dispatch` with
   `confirm: deploy`). It builds images, scans with Trivy (fails the pipeline on a
   CRITICAL CVE), deploys via SSM RunCommand (no SSH), then verifies
   `/api/v1/health/` and `/api/v1/ready/` over HTTPS.
5. Run `python manage.py migrate` as part of the deploy script (already wired into
   `scripts/deployment/remote-entry.sh`) - confirm it ran and the migration count matches
   what `makemigrations --check` expects locally.
6. Smoke-test manually: log in as each of the three seed roles, confirm each portal
   shell renders, confirm `/api/v1/docs/` is Super-Admin-only in production (not public).

## 4. Post-deployment verification
- [ ] `manage.py check --deploy` was clean in the CI build step (it needs real secrets,
  which only exist at this point).
- [ ] HTTPS redirect, HSTS, CSP, and the other security headers (see
  `docs/security/security-checklist.md`) respond correctly - verify once, live, with
  `curl -I`.
- [ ] CloudWatch alarms (CPU, disk, health check failures) are green and routed to the
  approved alert email.
- [ ] Prometheus/Grafana (optional profile) reachable only via SSM tunnel, not publicly -
  confirm the security group has no inbound rule for its port.
- [ ] Backup cron jobs (`backup-db.sh`, `backup-media.sh`) ran at least once; verify a
  dump file exists with the expected checksum sidecar.
- [ ] Run a **production-scale** backup-restore drill (the Phase 14 drill in
  `docs/deployment/backup-and-restore.md` was dev-scale only) and record its timing
  against the D-18 RTO target (4h).

## 5. Rollback readiness
Confirm `docs/deployment/rollback-guide.md`'s automatic rollback (failed health check
reverts to `releases/previous.env`) actually fires in a deliberate test: deploy a
known-bad image tag once, confirm the pipeline reports failure and the live site stays on
the prior version.

## 6. Handover
Once the above is complete, follow `docs/handover.md` to hand the system to the client.

## 7. What must never happen without a fresh, explicit approval
- Re-running this checklist's infrastructure-provisioning section for a second
  environment (e.g. disaster recovery into a new region).
- Changing `PRODUCTION_DEPLOY_ENABLED` back to `true` after an incident that set it to
  `false`, without the client re-approving.
- Force-pushing `main`, or bypassing the `production` Environment's required reviewers.
