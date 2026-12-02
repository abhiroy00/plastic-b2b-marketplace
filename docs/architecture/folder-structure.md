# Folder Structure

Baseline from the project brief, adjusted only where noted. Folders are created when their phase begins; no empty placeholder modules exist.

```text
plastic-b2b-marketplace/            (this repository root)
├── .github/                         workflows (ci, security, deploy), issue + PR templates
├── backend/
│   ├── config/                      settings/{base,development,testing,production}.py, urls, celery, wsgi, asgi
│   ├── apps/
│   │   ├── core/ accounts/ organizations/ audit/     ← Phase 1 (active)
│   │   └── (customers, sellers, catalog, inventory, requirements, assignments, quotations, orders,
│   │        payments, invoices, logistics, commissions, communications, notifications, reviews,
│   │        complaints, analytics)                    ← created in their phases
│   ├── tests/                       pytest suites + factories (synthetic data only)
│   ├── requirements/                base.in/.txt, dev.in/.txt (hash-pinned)
│   ├── locust/                      load-test scenarios
│   ├── Dockerfile  docker-entrypoint.sh  manage.py  pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/  store/  hooks/  lib/  utils/  types/        RTK Query, Redux store, helpers
│   │   ├── components/ (ui/ = shadcn-style primitives)
│   │   ├── features/ (auth, portal)                          feature modules
│   │   ├── layouts/  routes/                                 shells, guards, router
│   │   └── portals/config.ts                                 3 portals + role navigation
│   ├── tests/ (Vitest + e2e/ Playwright)  public/  Dockerfile  package(-lock).json
├── infrastructure/
│   ├── nginx/                       nginx.conf, snippets/, templates-available/ (bootstrap + HTTPS)
│   ├── aws/                         CloudFormation: ec2-stack.yml, github-oidc-deploy-role.yml (NOT applied)
│   ├── monitoring/{prometheus,grafana}/
│   └── docker/                      (reserved; Dockerfiles live beside their code)
├── scripts/{setup,deployment,backup,restore}/
├── docs/{architecture,requirements,database,api,security,testing,deployment}/ + roadmap + status
├── docker-compose.yml               local dev (127.0.0.1-bound)
├── docker-compose.prod.yml          single-EC2 production
├── .env.example  .env.production.example  Makefile  CLAUDE.md  AGENTS.md  CHANGELOG.md  SECURITY.md  CONTRIBUTING.md  LICENSE
```

## Justified deviations

| Deviation | Reason |
|---|---|
| No `frontend/src/app/`, `assets/`, `portals/{customer,seller,admin}/` folders yet | Empty folders add noise. Portal shells are data-driven from `portals/config.ts` and one shared layout; per-portal folders are created when real portal pages arrive (Phase 2+). |
| `infrastructure/docker/` empty | Dockerfiles live beside the code they build; the folder is reserved for shared image assets if needed. |
| `.env.production.example`, `.trivyignore`, `CONTRIBUTING.md`, `LICENSE`, `.gitattributes` added | Required by deployment, scanning, contribution and ownership documentation. |
| `scripts/deployment/remote-entry.sh` | Entry point run by AWS SSM on the instance. |
