# Architecture Decision Records

Format: context → decision → consequences. Status is *Accepted* unless noted.

## ADR-001 Modular monolith, not microservices
One deployable Django project with enforced app boundaries. Small team, single-server deployment, strong transactional needs (orders/inventory/payments) favour a monolith. **Consequence**: simple ops and transactions; boundaries kept by convention + review (services/selectors); extraction remains possible later.

## ADR-002 Django 5.2 LTS on Python 3.13
Django 5.2 is the LTS (supported to April 2028) and officially supports Python 3.10-3.13. Newer releases (6.0/6.1) exist but are non-LTS. Python **3.14 is not used**: Django 5.2 does not officially support it. Local development used 3.13 via `uv`; Docker/CI pin 3.13. **Consequence**: revisit when the next Django LTS ships.

## ADR-003 HttpOnly-cookie JWT with refresh rotation and CSRF
Tokens in `localStorage` are readable by any XSS. Access and refresh JWTs are issued as HttpOnly, SameSite=Lax (Secure in production) cookies; refresh path-scoped to `/api/v1/auth/`; rotation + blacklist (`simplejwt.token_blacklist`); CSRF enforced manually for cookie-authenticated unsafe methods (DRF views are CSRF-exempt by default). `Authorization` headers are deliberately **not** accepted. **Consequence**: SPA and API must share an origin (Vite proxy in dev, Nginx in prod); native/API-key clients would need a separate mechanism if ever required.

## ADR-004 Public IDs separate from UUID primary keys
UUID PKs are never shown to other parties; human-readable IDs (`CUxxxxx`...) come from a row-locked `IdSequence` table, unique per owning table. **Consequence**: IDs are gap-tolerant (rolled-back transactions may skip numbers) and concurrency-safe. Year-based IDs (ORD-YYYY-xxxxx) use one sequence per year key.

## ADR-005 Organization-scoped selectors, 404 for foreign records
All tenant data is queried through selectors that filter by membership (`organizations_for_user`). Non-members receive **404**, not 403, to avoid disclosing existence. Super Admin has platform-wide scope. **Consequence**: new models must provide a selector and tests (cross-org test is mandatory).

## ADR-006 Roles as an enum in Phase 1; granular permissions in Phase 2
Three roles (customer, seller, super_admin) with a DB check constraint. Fine-grained admin roles (support, finance...) depend on open decision D-12. **Consequence**: `ROLE_PORTALS` maps roles to portals; replacing it with permission sets later is localised.

## ADR-007 RTK Query for server state; no auth slice
Server state lives in RTK Query; session = result of `GET /auth/me/`. A tiny `ui` slice holds layout state. Avoids duplicated auth state and stale-token bugs.

## ADR-008 Tailwind CSS v4 + hand-maintained shadcn/ui-style components
shadcn components are copied into the repo (no runtime dependency). Components were authored in the shadcn convention (CSS variables, `cva`, Radix Slot); the shadcn CLI can add further components later using `components.json`.

## ADR-009 TypeScript 6.0 (not 7.x)
`typescript-eslint` 8.x declares peer support `<6.1.0`. TypeScript 6.0.x is used until the lint toolchain supports 7.

## ADR-010 Hash-pinned Python lock files
`requirements/base.in|dev.in` compile to `base.txt|dev.txt` with `uv pip compile --universal --generate-hashes`; Docker and CI install with `--require-hashes`.

## ADR-011 Single-instance Docker Compose; images by digest
Compose on one EC2 host (see [system-architecture](system-architecture.md) for limits). Production deploys use immutable `@sha256` references from GHCR; the previous release reference is retained for application rollback. Database migrations are forward-only; rollback of data is a restore, never an automatic reverse migration.

## ADR-012 Deployment via GitHub OIDC + AWS Systems Manager
No long-lived AWS keys and no public SSH. The `production` GitHub environment (required reviewers) assumes a least-privilege IAM role that can run commands on one instance and upload deploy bundles. **Disabled by default** (`PRODUCTION_DEPLOY_ENABLED`).

## ADR-013 Monitoring as an optional compose profile
Prometheus/Grafana/exporters cost memory on a small instance; they are opt-in and never publicly exposed.

## ADR-014 Feature flags and provider interfaces for external services
SMS, WhatsApp, Razorpay, real-time messaging default to off. Business code will call provider interfaces so integrations can be enabled without rewrites. Local development uses console/Mailpit email.

## ADR-015 Audit log is append-only at the application layer
`AuditLog` blocks update/delete in model and queryset code and never stores raw emails (failed logins store a short hash). **Limitation**: a DBA can still alter rows; a DB-level trigger/permission hardening is planned for Phase 14.
