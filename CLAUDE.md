# CLAUDE.md - Plastic Raw Material B2B Marketplace

**Before changing any code, read this file and `docs/project-status.md`.** Update the status file after every completed task. Developer: Innovative AI Solutions. Repository identifier: `plastic-b2b-marketplace`. Private commercial client project.

## Business objective
Multi-vendor B2B marketplace: industrial customers buy plastic raw materials from verified sellers via a **quotation-driven** process, with Super Admin control over the whole flow. Responsive web only (no native apps).

## Stack (do not substitute)
Backend: Python 3.13, Django 5.2 LTS, DRF, PostgreSQL, Redis, Celery + Beat, Gunicorn, django-filter, drf-spectacular, ReportLab, Pillow, Razorpay (Phase 9). Frontend: React 19, TypeScript 6, Vite, Tailwind v4, shadcn/ui-style components, Redux Toolkit + RTK Query, React Router, React Hook Form + Zod, TanStack Table, Recharts (Phase 13), Lucide. Infra: AWS EC2 (Ubuntu LTS), Docker Compose, Nginx, EBS, GHCR, GitHub Actions, Let's Encrypt, Prometheus/Grafana (optional profile). **Never introduce** FastAPI, Flask, Next.js, NestJS, MongoDB, Kubernetes or microservices.

## Architecture constraints
- **Modular monolith**; one Django app per domain under `backend/apps/`. Layers: models → selectors (reads, tenant scoping) → services (business operations, `transaction.atomic`) → thin views/serializers. Cross-app calls go through services.
- Versioned REST under `/api/v1/`; uniform error envelope; server-side pagination; no unbounded lists.
- Canonical material catalog is separate from seller listings; categories/attributes are data, never hard-coded.
- Money/quantity: `Decimal` / `DecimalField` only; UTC storage, `Asia/Kolkata` display default, INR default.
- Central state machines with status history; row-level locking + idempotency for orders/payments/inventory.
- Do not create empty placeholder modules; create an app when its phase starts.

## Three portals
Customer (discover, RFQ, compare/approve quotations, pay, track, support, reviews) · Seller (onboarding/KYC, listings, stock, respond to requests, quote, fulfil, reports) · Super Admin (React console: approvals, assignment, quotation review, orders, payments, disputes, commission, analytics, audit, settings). Django Admin is technical-only and disabled by default.

## Booking modes (same services, no duplicated logic)
**A** admin-assisted: customer RFQ → admin assigns seller(s) → seller accepts/rejects → quotes → admin reviews → shares → customer approves → order. **B** customer-selected seller: customer picks seller → admin monitors → seller accepts/rejects → quotes → admin reviews → customer approves → order. Admin may reassign/cancel/escalate. See `docs/requirements/business-workflow.md`.

## MANDATORY privacy rules
- Public IDs: `CUxxxxx`, `SLxxxx`, `ORD-YYYY-xxxxx`, `RFQ-YYYY-xxxxx`, `QT-YYYY-xxxxx`; UUID internal keys never shown to other parties.
- Customers and sellers **never** get each other's phone, email, private contacts, bank details, KYC documents or admin notes, and never communicate directly (admin-mediated).
- Prevent leaks in: serializers, responses, frontend state, search, PDFs, reports, attachments, logs, exports, notifications. Use explicit field allow-lists, one serializer per audience; never `fields = "__all__"`.
- Legal/tax/delivery exceptions must be documented (D-05) - never expose silently.
- Object-level authorization + RBAC + organization isolation; foreign-tenant records return **404**; every sensitive admin action is audited.

## Scope boundaries
Out of scope unless approved: automated payouts, escrow, courier/ERP integrations, AI recommendations, native apps. Do not invent legal invoicing/tax/settlement rules - see `docs/requirements/open-business-decisions.md`. **Only the current approved phase may be implemented.** Phase 0-1 done; **Phase 2 requires explicit user instruction.**

## Coding standards
Ruff (lint + format, line length 100), type hints on critical business logic, explicit serializers, thin views, services own transactions, selectors own tenant scoping, no premature abstraction. Frontend: ESLint + Prettier, strict TypeScript, RTK Query for all server state, route-level `lazy()`, no `localStorage`/`sessionStorage` (ESLint-enforced), accessible components (labels, roles, focus), explicit loading/empty/error states, never show invented data - label unbuilt features as *Pending*.

## Security requirements
HttpOnly cookie JWT + rotation + CSRF; no tokens in web storage; throttling and lockout; no account enumeration; strict CORS/CSP; upload validation (size, magic bytes, extension) and private storage for KYC; secrets only via environment; no `.env`, keys, credentials or real data committed; logs redacted; non-root containers; DB/Redis/Prometheus never public. Do not claim a security audit has passed. See `docs/security/`.

## Testing requirements
pytest + pytest-django + Factory Boy against **PostgreSQL**; Vitest + RTL; Playwright smoke. Synthetic data only. Every endpoint: anonymous, wrong-role, cross-organisation, validation, privacy tests. ≥85% meaningful coverage (higher for auth). Never disable or weaken a test/CI check to get green; report real pass/fail/skip counts.

## Git workflow
`main` (production) · `develop` (integration) · `feature/*` · `fix/*` · `release/*` · `hotfix/*`. Conventional Commits (`feat(scope): ...`), PRs into `develop`, CI "CI passed" required. Never force-push protected branches. Never commit secrets. Commit only when asked.

## Deployment restrictions
**Production deployment and AWS provisioning are disabled** (`PRODUCTION_DEPLOY_ENABLED` unset). Do not run AWS resource-creation commands, push images to production, or enable the deploy workflow without explicit approval. Migrations are forward-only; DB rollback is a separate, deliberate decision.

## Definition of done (every task)
Works locally · tests added and passing · lint/format/types clean · security + privacy checks applied · migrations consistent · docs updated · `docs/project-status.md` and `CHANGELOG.md` updated · nothing marked complete that was not verified (use BLOCKED/FAILED).

## Local commands
```bash
make up                         # Postgres, Redis, Mailpit (Docker)  [or run your own Postgres/Redis]
cd backend && uv venv --python 3.13 .venv && uv pip install --python .venv/Scripts/python.exe --require-hashes -r requirements/dev.txt
python manage.py migrate && python manage.py seed_dev_users      # dev-only synthetic accounts
python manage.py runserver                                       # http://localhost:8000  (docs: /api/v1/docs/)
celery -A config worker -l info -P solo                          # worker (-P solo on Windows)
cd frontend && npm ci && npm run dev                             # http://localhost:5173
cd backend && pytest --cov        |  cd frontend && npm run test:coverage && npm run build && npm run test:e2e
ruff check . && ruff format --check .   |   npm run lint && npm run format:check && npm run typecheck
```
Env vars: copy `.env.example` (see `docs/deployment/environment-variables.md`). PostgreSQL connection vars: `DB_HOST DB_PORT DB_USER DB_PASSWORD DB_NAME`.

## Documentation map
Status: `docs/project-status.md` · Roadmap: `docs/implementation-roadmap.md` · Requirements: `docs/requirements/` · Architecture/ADRs: `docs/architecture/` · ERD/data dictionary: `docs/database/` · API standards: `docs/api/api-standards.md` · Security: `docs/security/` · Testing: `docs/testing/testing-strategy.md` · Deployment/CI-CD/backup/rollback/env vars: `docs/deployment/`.
