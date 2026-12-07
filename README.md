# Plastic Raw Material B2B Marketplace

Quotation-driven, multi-vendor B2B marketplace for plastic raw materials (HDPE, LDPE, PP, PVC, PET, ABS, nylon, recycled granules, masterbatch and more). Three independently secured portals - **Customer**, **Seller**, **Super Admin** - with the platform controlling identity, communication and the full order flow.

Developed by **Innovative AI Solutions** · Private commercial project · All rights reserved (see [LICENSE](LICENSE)).

> **Status:** Phases 0-14 and the PolyNexus UI (public storefront, Buyer portal, Seller Central, Super Admin) are built; production deployment is prepared but **disabled**. See [docs/project-status.md](docs/project-status.md) for verified results and open blockers.
>
> **Branch:** the latest work is on **`develop`**. `main` is the production branch and can be behind.

## Quick start (local)
Prerequisites: Git, Python 3.13 (via [uv](https://docs.astral.sh/uv/)), Node 22+/24, and either **Docker Desktop** or your own PostgreSQL 16 (Redis 7 is optional for development).

```bash
git clone -b develop https://github.com/abhiroy00/plastic-b2b-marketplace.git
cd plastic-b2b-marketplace
cp .env.example .env              # development-only values; manage.py reads this file
```

**Database - pick one**
- Docker: `docker compose up -d postgres redis mailpit` (matches `.env.example`, nothing to edit).
- Own PostgreSQL: create it once, and set `USE_REDIS=false` in `.env` if you have no Redis.
  ```sql
  CREATE ROLE plastic LOGIN CREATEDB PASSWORD 'plastic_dev_only';
  CREATE DATABASE plastic_b2b OWNER plastic;
  ```

**Backend** (Windows paths shown; on Linux/macOS use `.venv/bin/python`)
```bash
cd backend
uv venv --python 3.13 .venv
uv pip install --python .venv/Scripts/python.exe --require-hashes -r requirements/dev.txt
.venv/Scripts/python.exe manage.py migrate
.venv/Scripts/python.exe manage.py seed_dev_users --password "Dev-Only-Pass-1234!"
.venv/Scripts/python.exe manage.py seed_demo_marketplace    # demo products, sellers, orders
.venv/Scripts/python.exe manage.py runserver                # http://localhost:8000
```

**Frontend** (second terminal)
```bash
cd frontend
npm ci
npm run dev                       # http://localhost:5173
```

Open http://localhost:5173 for the storefront (no login needed). Sign in with `customer@example.test`, `seller@example.test` or `admin@example.test` and the password above. These synthetic accounts exist only in development.

## Tests and checks
```bash
cd backend  && pytest --cov && ruff check . && ruff format --check . && bandit -q -c pyproject.toml -r apps config
cd frontend && npm run lint && npm run typecheck && npm run test:coverage && npm run build && npm run test:e2e
```

## Documentation
[Status](docs/project-status.md) · [Roadmap](docs/implementation-roadmap.md) · [Requirements](docs/requirements/product-requirements.md) · [Workflows](docs/requirements/business-workflow.md) · [Architecture](docs/architecture/system-architecture.md) · [ADRs](docs/architecture/architecture-decisions.md) · [ERD](docs/database/erd.md) · [API standards](docs/api/api-standards.md) · [Threat model](docs/security/threat-model.md) · [Testing](docs/testing/testing-strategy.md) · [AWS EC2](docs/deployment/aws-ec2-setup.md) · [CI/CD](docs/deployment/ci-cd-guide.md) · [Open decisions](docs/requirements/open-business-decisions.md)

Contributors: see [CONTRIBUTING.md](CONTRIBUTING.md), [CLAUDE.md](CLAUDE.md) and [SECURITY.md](SECURITY.md).
