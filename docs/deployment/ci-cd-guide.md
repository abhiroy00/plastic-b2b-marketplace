# CI/CD Guide

## 1. Pipelines

```mermaid
flowchart LR
    PR[Pull request -> main/develop] --> CI
    PUSH[Push to main/develop] --> CI
    subgraph CI[ci.yml - read-only token, no secrets]
      BE[backend: ruff, format, check, migrations,<br/>pytest + Postgres + Redis, bandit, pip-audit]
      FE[frontend: eslint, prettier, tsc, vitest,<br/>build, npm audit, playwright]
      INF[infrastructure: gitleaks, compose config,<br/>image builds, nginx -t, deploy check,<br/>Trivy image + IaC, cfn-lint]
    end
    CI --> OK{ci-passed}
    OK --> MERGE[Merge allowed]
    MAIN[push main] --> GATE{PRODUCTION_DEPLOY_ENABLED?}
    MAN[workflow_dispatch + confirm] --> GATE
    GATE -- false (default) --> SKIP[all jobs skipped]
    GATE -- true --> BUILD[build + push images to GHCR<br/>digest refs + Trivy]
    BUILD --> APPROVE[GitHub environment: production<br/>required reviewers]
    APPROVE --> OIDC[AWS OIDC role]
    OIDC --> S3[upload bundle to S3] --> SSM[SSM RunCommand on EC2]
    SSM --> DEP[deploy.sh: validate env -> backup -> pull -> migrate -> up -> healthcheck]
    DEP -->|fail| RB[auto-restore previous app images]
```

`security.yml` runs weekly and on dependency/Dockerfile changes: pip-audit (all locked deps), npm audit, Gitleaks over full history, Trivy filesystem scan.

## 2. Design rules
- Workflow `permissions: contents: read` by default; `packages: write` only in the build job; `id-token: write` only in the deploy job.
- No secrets in CI for untrusted PRs. The deploy workflow runs only on `main`/manual dispatch and uses the protected `production` environment.
- Third-party Actions are pinned to **commit SHAs** (with version comments). Update deliberately (Dependabot for `github-actions` is recommended).
- Timeouts on every job; `concurrency` cancels superseded CI runs but **never** a running deployment.
- Mandatory checks are never skipped or made non-blocking. Use the single `CI passed` check as the required status check in branch protection.

## 3. Recommended branch protection (apply when the repo exists)
`main` and `develop`: require pull requests, require status check **CI passed**, require branches up to date, block force pushes, block deletion; `main` additionally requires 1 approving review. Branch models: `main` (production), `develop` (integration), `feature/*`, `fix/*`, `release/*`, `hotfix/*`. Conventional Commits are enforced by the pre-commit `commit-msg` hook.

## 4. Enabling production deployment (not done)
Production deployment stays **disabled** until explicitly approved. To enable later:

| Where | Name | Value |
|---|---|---|
| Repo variable | `PRODUCTION_DEPLOY_ENABLED` | `true` (enables the gate) |
| `production` environment | required reviewers | at least one person |
| `production` environment variables | `AWS_DEPLOY_ROLE_ARN` | output of `github-oidc-deploy-role.yml` |
| | `AWS_REGION` | e.g. `ap-south-1` |
| | `EC2_INSTANCE_ID` | `i-...` from the stack output |
| | `DEPLOY_BUCKET` | bucket name (bundle upload) |
| | `PUBLIC_HOST` | production domain |
| Secrets | *(none required in GitHub)* | AWS access uses OIDC; the GHCR pull token lives in SSM Parameter Store |
| AWS SSM | `/plastic/ghcr_read_token` (SecureString) | read-only package token |
| Server | `/srv/plastic/.env` | see [environment-variables](environment-variables.md) |

### IAM (least privilege)
**Deploy role** (assumed by GitHub OIDC; trust limited to `repo:<owner>/<repo>:environment:production`): `ssm:SendCommand` on the one instance and the `AWS-RunShellScript` document; `ssm:GetCommandInvocation` / `ListCommandInvocations`; `s3:PutObject` on `bundles/*` of the bucket. **Instance role**: `AmazonSSMManagedInstanceCore`, `CloudWatchAgentServerPolicy`, `ssm:GetParameter` on `/plastic/ghcr_read_token`, S3 get/put/list on the backup bucket. Full definitions: `infrastructure/aws/*.yml`.

## 5. Deployment sequence (`scripts/deployment/deploy.sh`)
1. Immutable image check (digest, `:vX.Y.Z` or `:sha-…`; never `latest`). 2. `validate-env.sh` (permissions 600, required variables, placeholder detection). 3. Pre-deploy DB backup. 4. Pull images. 5. Start/await Postgres and Redis. 6. `migrate --noinput` (forward only). 7. Start app services. 8. `healthcheck.sh` through the public edge. 9. On failure restore the **previous application images** automatically; the database is not touched. Previous images are kept ≥ 30 days.

## 6. What was verified so far
The workflow files are valid YAML and use pinned SHAs. **They have not run on GitHub** (no remote repository yet) - see [project-status](../project-status.md).
