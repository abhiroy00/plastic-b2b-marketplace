# AWS EC2 Setup (single instance)

> **Nothing here has been executed.** No AWS resources exist. Provisioning requires explicit approval (D-17). All resources below incur AWS charges.

## 1. Architecture

```mermaid
flowchart TB
    DNS[DNS A record] --> EIP[Elastic IP]
    subgraph VPC["VPC - public subnet"]
      SG["Security group<br/>in: 80, 443 only<br/>no SSH"]
      subgraph EC2["EC2 (Ubuntu LTS, IMDSv2 required, SSM agent)"]
        NG[nginx container] --> BE[backend/worker/beat]
        BE --> PGC[(postgres)]
        BE --> RDS[(redis)]
        VOL[("EBS data volume (encrypted)<br/>/srv/plastic/data")]
        PGC --- VOL
      end
      EIP --> SG --> NG
    end
    SSM[AWS Systems Manager] -.->|Session Manager / RunCommand| EC2
    S3[("S3 bucket (optional)<br/>encrypted backups + deploy bundles")] <-.-> EC2
    CW[CloudWatch alarms -> SNS email] -.-> EC2
    GHA[GitHub Actions<br/>OIDC role] -->|SSM RunCommand, S3 PutObject| SSM
```

Region preference: **ap-south-1 (Mumbai)**, subject to approval and availability.

## 2. Sizing (initial suggestion)
`t3.medium` (2 vCPU, 4 GiB) with 30 GiB encrypted root + 50 GiB encrypted gp3 data volume. Container memory limits in `docker-compose.prod.yml` total ≈ 3.3 GiB with monitoring off. Re-size after measuring (burstable CPU credits: watch `CPUCreditBalance`).

## 3. Prerequisites checklist
1. AWS account/region approval; budget alert configured.
2. Domain name and DNS control (D-17).
3. VPC with a public subnet (default VPC is acceptable for the first deployment).
4. A verified email sender (SES or other SMTP) - or run with console email only for a smoke deployment.
5. GitHub repository, `production` environment with **required reviewers**.
6. A GitHub personal access token (read:packages) or fine-grained equivalent stored as SSM SecureString `/plastic/ghcr_read_token` so the instance can pull private GHCR images.

## 4. Provisioning (when approved)
```bash
# 1. Instance, security group, role, volumes, alarms, optional bucket
aws cloudformation deploy --stack-name plastic-b2b --template-file infrastructure/aws/ec2-stack.yml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides VpcId=<vpc> PublicSubnetId=<subnet> AlertEmail=<ops@...> InstanceType=t3.medium

# 2. GitHub OIDC deploy role
aws cloudformation deploy --stack-name plastic-b2b-github-oidc --template-file infrastructure/aws/github-oidc-deploy-role.yml \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides GitHubOwnerAndRepo=<owner/repo> InstanceId=<i-...> BundleBucketName=<bucket>

# 3. Store the GHCR pull token
aws ssm put-parameter --name /plastic/ghcr_read_token --type SecureString --value '<token>'
```
Point DNS at the `PublicIp` output.

## 5. Host initialisation (via SSM Session Manager - no SSH)
Copy the repository (or the deploy bundle) to the instance, then as root:
```bash
DATA_DEVICE=/dev/nvme1n1 ./scripts/setup/ec2-init.sh /path/to/checkout
# edit /srv/plastic/.env (template: .env.production.example); chmod 600 is set automatically
```
`ec2-init.sh` runs `harden-host.sh` (unattended upgrades, fail2ban, ufw 80/443, sysctl, swap, chrony, SSH key-only), `install-docker.sh` (official apt repo, log rotation), mounts the data volume at `/srv/plastic/data`, installs cron jobs (daily DB/media backup, twice-daily certificate renewal).

## 6. First deployment and HTTPS
1. Set GitHub environment variables (see [ci-cd-guide](ci-cd-guide.md)) and `PRODUCTION_DEPLOY_ENABLED=true`; run the **Deploy (production)** workflow and approve it. The edge starts in **HTTP-bootstrap mode** (ACME challenge only).
2. On the instance: `sudo /srv/plastic/scripts/deployment/setup-https.sh admin@your-domain` (use `LETSENCRYPT_STAGING=1` first). Nginx is recreated with the HTTPS template.
3. `scripts/deployment/healthcheck.sh` must pass: liveness, readiness, SPA, `/metrics` hidden (404), Django admin hidden (404), docs require auth (401).
4. Create the first Super Admin: `docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser` (never use `seed_dev_users` in production - it refuses to run).

## 7. Operations
| Task | How |
|---|---|
| Shell on the host | `aws ssm start-session --target <instance-id>` |
| Grafana | `aws ssm start-session --target <id> --document-name AWS-StartPortForwardingSession --parameters portNumber=3000,localPortNumber=3000`; start with `docker compose --profile monitoring up -d` |
| Logs | `docker compose logs -f backend` (JSON, rotated 10 MB × 5) |
| Backups | cron daily; see [backup-and-restore](backup-and-restore.md) |
| Rollback | [rollback-guide](rollback-guide.md) |
| Disk alarm | requires CloudWatch agent (`CWAgent` `disk_used_percent`) - install and configure after provisioning; alarm treats missing data as breaching |
| Patching | unattended security upgrades; reboot window to be agreed |

## 8. Limitations of the single-server design
**One instance is a single point of failure** (host, AZ, disk, bad deploy). No staging, no automatic failover, no horizontal scaling. Recovery = rebuild from backups (hours). Optional mitigations (each adds cost): daily EBS snapshots (AWS Backup), S3 backups (`BACKUP_S3_URI`), later RDS and a second node behind an ALB. Postgres, Redis and files share the instance, so heavy reports can starve the API - keep Celery concurrency low and monitor.

## 9. Security notes
IMDSv2 only with hop limit 1 (containers cannot read instance credentials); inbound 80/443 only; instance role limited to SSM, CloudWatch agent, one SSM parameter, and the backup bucket; EBS encrypted with the AWS-managed key (switch to a customer-managed KMS key if policy requires); S3 bucket blocks public access, enforces TLS, versioning on.
