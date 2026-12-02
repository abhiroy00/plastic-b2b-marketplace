# Plastic Raw Material B2B Marketplace

Quotation-driven, multi-vendor B2B marketplace for plastic raw materials (HDPE, LDPE, PP, PVC, PET, ABS, nylon, recycled granules, masterbatch and more). Three independently secured portals - **Customer**, **Seller**, **Super Admin** - with the platform controlling identity, communication and the full order flow.

Developed by **Innovative AI Solutions** · Private commercial project · All rights reserved (see [LICENSE](LICENSE)).

> **Status: Phase 0 (architecture) and Phase 1 (foundation) are done; marketplace features are not built yet.** Read [docs/project-status.md](docs/project-status.md) for exact verified results and open blockers. Production deployment is prepared but **disabled**.

## What exists today (Phase 1)
- Django 5.2 LTS + DRF API: cookie-JWT auth (rotation, CSRF, lockout), roles, organization isolation, audit log, health/readiness, OpenAPI docs, Prometheus metrics, Celery.
- React 19 + TypeScript + Tailwind portal shells with protected, role-based routing; features not yet built are labelled *Pending · Phase N*.
- Docker/Compose, Nginx, CI, a disabled CD pipeline, AWS drafts, backup/restore/rollback scripts, full documentation.

## Quick start (local)
Prerequisites: Python 3.13 (via [uv](https://docs.astral.sh/uv/)), Node 22+/24, PostgreSQL 16, Redis 7 (or Docker: `make up`).

```bash
cp .env.example .env                                   # development-only values
# Backend
cd backend
uv venv --python 3.13 .venv
uv pip install --python .venv/Scripts/python.exe --require-hashes -r requirements/dev.txt   # Linux/macOS: .venv/bin/python
python manage.py migrate
python manage.py seed_dev_users                        # synthetic accounts; prints the password once
python manage.py runserver                             # http://localhost:8000  ·  docs http://localhost:8000/api/v1/docs/
# Frontend (new terminal)
cd frontend && npm ci && npm run dev                   # http://localhost:5173
# Optional worker
cd backend && celery -A config worker -l info -P solo
```
Sign in at http://localhost:5173 with `customer@example.test`, `seller@example.test` or `admin@example.test` and the password printed by `seed_dev_users`. These accounts exist only in development (the command refuses to run otherwise).

## Tests and checks
```bash
cd backend  && pytest --cov && ruff check . && ruff format --check . && bandit -q -c pyproject.toml -r apps config
cd frontend && npm run lint && npm run typecheck && npm run test:coverage && npm run build && npm run test:e2e
```

## Documentation
[Status](docs/project-status.md) · [Roadmap](docs/implementation-roadmap.md) · [Requirements](docs/requirements/product-requirements.md) · [Workflows](docs/requirements/business-workflow.md) · [Architecture](docs/architecture/system-architecture.md) · [ADRs](docs/architecture/architecture-decisions.md) · [ERD](docs/database/erd.md) · [API standards](docs/api/api-standards.md) · [Threat model](docs/security/threat-model.md) · [Testing](docs/testing/testing-strategy.md) · [AWS EC2](docs/deployment/aws-ec2-setup.md) · [CI/CD](docs/deployment/ci-cd-guide.md) · [Open decisions](docs/requirements/open-business-decisions.md)

Contributors: see [CONTRIBUTING.md](CONTRIBUTING.md), [CLAUDE.md](CLAUDE.md) and [SECURITY.md](SECURITY.md).
