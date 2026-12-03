# Project Status

Last updated: 2026-12-02 · Current phase: **Phase 0 and Phase 1 finished locally. Phase 2 NOT started - awaiting instruction.**
Legend: DONE = executed and verified in this environment · PARTIAL · BLOCKED (named blocker) · NOT RUN (written but never executed).

## CI first run (2026-12-03)
Remote: `abhiroy00/plastic-b2b-marketplace`; `main` and `develop` pushed. Backend and Frontend CI jobs passed; Infrastructure **FAILED** on the backend image Trivy scan. Fixed locally on `fix/image-vulnerabilities` (**not pushed**) and verified with Docker: both image scans, Gitleaks, compose config, `nginx -t`, deploy check, non-root backend, shell syntax and cfn-lint pass. **Still FAILING:** Trivy config scan (DS-0002 edge image runs as root; AWS-0095 SNS topic unencrypted; AWS-0132 backup bucket without customer-managed key) - decision pending. **Open:** the repository is public and must be made private. The Phase 1 table below predates this run.

## Phase summary
| Phase | Status |
|---|---|
| Phase 0 - requirements and architecture | **DONE** (22 mandatory docs + CLAUDE.md/AGENTS.md written) |
| Phase 1 - foundation and DevOps | **PARTIAL**: application/code verified; Docker, GitHub and CI are **BLOCKED** (see below) |

## Phase 1 Definition-of-Done checklist
| Item | Status | Evidence |
|---|---|---|
| Django runs locally | DONE | dev server answered `/health/`, `/ready/`, login, portals against real Postgres + Redis |
| React runs locally | PARTIAL | production build + preview server verified via Playwright; Vite dev server not exercised against the live API in a browser |
| PostgreSQL connects | DONE | PostgreSQL 16.2 (embedded build, local only); `/ready/` database=ok; full suite runs on it |
| Redis connects | DONE (limited) | Redis 5.0.14 (Windows port) used as Django cache: `/ready/` cache=ok. Celery broker on real Redis **NOT verified** locally (see blockers) |
| Celery worker smoke test | DONE (memory broker) | real worker executes `ping` (test_celery_worker). Real-Redis worker test is in CI **NOT RUN** |
| Migrations run | DONE | `migrate` applied; `makemigrations --check` clean |
| Authentication foundation | DONE | 106 backend tests (login, refresh rotation, logout, lockout, CSRF, enumeration) |
| Role-based portal access | DONE | 3×3 role/portal matrix tests + frontend guard tests |
| Customer/Seller/Admin shells render | DONE | Vitest + Playwright |
| Unauthorized access rejected | DONE | API 401/403/404 tests, frontend `/unauthorized` |
| API docs available locally | DONE | `/api/v1/docs/` 200 in dev; Super Admin-only in prod config (tested) |
| Backend tests pass | DONE | **106 passed, 0 failed, 0 skipped** |
| Frontend tests pass | DONE | **38 passed, 0 failed, 0 skipped** (Vitest); **5/5** Playwright smoke |
| Frontend production build | DONE | `tsc --noEmit && vite build` OK; initial JS 148 kB gzip, routes code-split |
| Docker configuration validates | **BLOCKED** | Docker not installed. Compose/Dockerfiles/Nginx written; compose YAML parses; **`docker compose config`, image builds, `nginx -t` NOT RUN** (will run in CI) |
| Security checks execute | PARTIAL | Run locally: Ruff (clean), Bandit (0 issues), pip-audit (no known vulns), npm audit (0), `check --deploy` (clean), cfn-lint (clean). **Trivy and Gitleaks NOT RUN** (need Docker/CI) |
| Git repository initialised | DONE | local repo, branches `main` and `develop` |
| GitHub private repo created | **BLOCKED** | `gh` CLI not installed and no GitHub authentication available in this session. Required: install GitHub CLI (`winget install GitHub.cli`), run `gh auth login`, then create `plastic-b2b-marketplace` (private) and push |
| Initial commits pushed | **BLOCKED** | no remote |
| GitHub CI executed and verified | **BLOCKED** | depends on the remote; workflows validated only as YAML |
| CD pipeline prepared, deployment disabled | DONE | `deploy.yml` skips unless `PRODUCTION_DEPLOY_ENABLED=true`; never run |
| AWS EC2 deployment documentation | DONE | docs + CloudFormation drafts (cfn-lint clean); **nothing provisioned** |
| Architecture docs / CLAUDE.md / roadmap | DONE | `docs/`, `CLAUDE.md` |

## Test and quality results (last run 2026-12-02)
- Backend: pytest 106 passed / 0 failed / 0 skipped (~26 s); coverage **92.6-92.8 %** branch (gate 85 %); production.py is exercised through subprocess tests so it shows 0 % in coverage.py.
- Frontend: Vitest 38 passed; coverage 97.3 % statements / 90.4 % branches; ESLint clean; TypeScript clean; Prettier clean.
- Playwright (Chromium, mocked API): 5 passed.
- Static/dependency: Ruff clean, Bandit 0 findings (two documented `nosec` on non-secret constants), pip-audit none, npm audit 0 vulnerabilities.
- Performance baseline: **NOT RUN** (needs Linux/Gunicorn; Locust scenario is in `backend/locust/`).

## Versions (pinned)
Python 3.13.15 · Django 5.2.19 · DRF 3.18.3 · simplejwt (see lock) · Celery 5.7.0 · redis-py 8.2.0 · psycopg 3.3.9 · gunicorn 27.0.1 · drf-spectacular 0.30.0 · Pillow 13.0.0 · ReportLab 5.1.3 · pytest 9.2.0 · Ruff 0.17.6 · Locust 2.48.0 · Node 24.19.0 · React 19.3.1 · TypeScript 6.0.3 · Vite 8.4.1 · Tailwind 4.3.5 · Redux Toolkit 2.16.0 · RTK Query (bundled) · React Router 7.18.7 · RHF 7.92.0 · Zod 4.6.7 · TanStack Table 8.21.3 · Vitest 5.1.2 · Playwright 1.65.2 · ESLint 10.16.0 · PostgreSQL image 16-alpine · Redis image 7-alpine · Nginx 1.30-alpine. Exact hashes: `backend/requirements/*.txt`, `frontend/package-lock.json`.

## Blockers
1. **GitHub**: `gh` not installed / not authenticated (exact commands above). Also decide org vs personal account (D-20).
2. **Docker**: not installed locally - image builds, compose runtime, Nginx test, Trivy, Gitleaks, and container hardening claims are unverified until CI (or a Docker host) runs them.
3. **Real Redis ≥ 6 for Celery**: the available Windows Redis (5.0.14) is too old for redis-py 8 / Celery 5.7 (`ERR syntax error` in broker script). Redis 7 runs in CI and in Docker; verify there.
4. No performance baseline yet; no restore drill; no AWS resources; no independent security review.

## Deliberate deferrals / notes
- Recharts and per-portal source folders are deferred to the phases that use them (see folder-structure).
- Local PostgreSQL was an embedded build; its tz database was patched from the `tzdata` package. This is a local-environment workaround only.
- Dependency choices: Django 5.2 LTS needs Python ≤ 3.13; TypeScript 6.0 until typescript-eslint supports 7 (ADR-002, ADR-009).
- Backend `Dockerfile` has no HEALTHCHECK (health is defined in compose).

## Pending business decisions
See [requirements/open-business-decisions.md](requirements/open-business-decisions.md) (21 items; D-05 privacy exceptions must be settled before Phase 5; D-01..D-04 before Phase 9).

## Next recommended step
Resolve the GitHub/Docker blockers (push, run CI, fix anything CI finds), then approve **Phase 2 - Identity and Access Management**.
