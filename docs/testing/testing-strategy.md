# Testing Strategy

Synthetic data only (`@example.test` addresses, factory-generated). No real customer data in any fixture.

## 1. Layers and tools

| Layer | Tooling | Scope |
|---|---|---|
| Backend unit/integration | pytest, pytest-django, Factory Boy, coverage | Services, selectors, permissions, API, models/constraints, settings validation (subprocess), Celery worker (in-process) - **real PostgreSQL** |
| Backend security | Bandit, pip-audit, `manage.py check --deploy` | Static analysis, dependency CVEs, deploy settings |
| Frontend unit/component | Vitest + React Testing Library + jsdom | Route guards, login, session refresh, shells, loading/empty/error states, utilities |
| Frontend e2e smoke | Playwright (Chromium) | Real browser against production build with network mocked |
| Infra | `docker compose config`, `nginx -t`, cfn-lint, `bash -n`, Trivy, Gitleaks | Run in CI (Docker required) |
| Performance | Locust (`backend/locust/locustfile.py`) | Baseline latency |
| Future E2E | Playwright against the real stack | Phase 14 |

## 2. Quality gates
- Coverage target ≥ 85% on implemented backend logic (enforced by `fail_under = 85`), higher for auth/authz; no tests written solely for the percentage.
- CI fails on any mandatory check (lint, format, migration drift, tests, audits, scans). Checks are never disabled to turn CI green.
- Every endpoint needs: anonymous, wrong-role, cross-organisation, validation, and privacy (field exposure) tests.

## 3. Phase 1 coverage map
Identity (public IDs, constraints, concurrency) · authentication (login/refresh/rotation/logout/lockout/CSRF/enumeration) · role matrix · org isolation · errors · health/readiness · security headers · log redaction · audit immutability · upload validation · production config validation · Celery worker · seed command guard · frontend guards/login/session/states.

## 4. Planned test plans (future phases)
| Area | Key scenarios |
|---|---|
| RFQ workflows (5-6) | Mode A and Mode B through the same services; illegal transitions rejected; status history written; admin reassign/cancel/escalate |
| Seller assignment | multi-seller assignment; accept/reject; seller cannot see customer identity |
| Quotations (7) | versioning; expiry job idempotent; admin must approve before customer sees it |
| Orders (8) | duplicate approval → one order (idempotency key); concurrent approvals; atomic inventory reservation |
| Payments (9) | webhook signature failure; **replay of the same event is a no-op**; out-of-order events; Decimal tax maths with rounding cases |
| Inventory concurrency | N threads reserve the last stock unit → exactly one succeeds (`SELECT … FOR UPDATE`) |
| Admin intervention | every override audited; permissions per admin role |
| Reviews (12) | only buyers of completed orders; one per order |
| Privacy (all) | response/export/PDF/notification/log snapshots contain no counter-party contact/KYC/bank data |
| Backup restoration (14) | restore dump into scratch DB; row counts and checksums match; app boots |

## 4a. Performance testing (reproducible)

Baseline workload (documented, to be executed on the target environment): 20 concurrent virtual users, ramp 5/s, 60 s, mix `me:5 organizations:3 health:2 ready:1`, authenticated as a synthetic dev user, Gunicorn (3 workers) + PostgreSQL + Redis on the target instance size.

```bash
export LOAD_TEST_PASSWORD='<password from seed_dev_users>'
locust -f backend/locust/locustfile.py --headless -u 20 -r 5 -t 60s --host http://localhost:8000 --csv perf-results
```
Record: instance type, CPU/RAM, DB/Redis versions, dataset size, p50/p95/p99, error rate. **No baseline has been executed yet**; results appear in `docs/project-status.md` once measured on Linux/Gunicorn (the Windows dev server is not representative).

## 5. Results (this session)
See [../project-status.md](../project-status.md) for the exact counts and coverage numbers of the last verified run.
