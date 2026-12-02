# API Standards

Base path: `/api/v1/`. JSON only. Live docs: `/api/v1/docs/` (Swagger UI), `/api/v1/redoc/`, `/api/v1/schema/` (OpenAPI 3). **In production these require a Super Admin session**; in development they are public.

## Foundation endpoints (Phase 1)

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health/` | none | Liveness (no dependencies touched) |
| GET | `/ready/` | none | Readiness: database + cache. Returns only `ok`/`fail` per check, never details; 503 when unavailable |
| GET | `/auth/csrf/` | none | Sets the CSRF cookie |
| POST | `/auth/login/` | none + CSRF | Sets access/refresh cookies; body = caller's own identity |
| POST | `/auth/refresh/` | refresh cookie + CSRF | Rotates refresh token, issues new access cookie |
| POST | `/auth/logout/` | CSRF | Blacklists refresh token, clears cookies (idempotent, 204) |
| GET | `/auth/me/` | cookie | Current user (`public_id, email, full_name, role, portals, email_verified`) |
| GET | `/organizations/`, `/organizations/{uuid}/` | cookie | Organisations visible to the caller (404 for others) |
| GET | `/portals/{customer\|seller\|admin}/` | role | Authorisation probe (403 for other roles) |
| GET | `/metrics` (outside `/api`) | internal network only | Prometheus |

## Conventions

- **Naming**: plural nouns, lowercase, trailing slash, kebab-case for multiword paths; IDs in paths are UUIDs for internal resources. Public IDs (e.g. `RFQ-2026-00012`) are exposed as fields and may be used for lookups when appropriate.
- **Versioning**: URL prefix; breaking changes require `/api/v2/`.
- **Authentication**: cookie JWT only (no `Authorization` header). Unsafe methods need `X-CSRFToken` equal to the `pcm_csrf` cookie.
- **Pagination**: page-number, default 20, `page_size` ≤ 100. Envelope `{count, next, previous, results}`. No unbounded lists.
- **Filtering/sorting**: `django-filter` via `filterset_fields`/`FilterSet`; `?ordering=field` / `-field` for whitelisted fields only.
- **Errors** (all statuses):
  ```json
  {"error": {"code": "validation_error", "message": "Request validation failed.",
             "details": {"email": ["Enter a valid email address."]}, "request_id": "9f2c..."}}
  ```
  Codes: `not_authenticated`, `authentication_failed`, `invalid_credentials`, `too_many_attempts`, `csrf_failed`, `permission_denied`, `not_found`, `validation_error`, `throttled`, `method_not_allowed`, `server_error`, ...
- **Status codes**: 200/201/204 success; 400 validation; 401 unauthenticated; 403 authenticated but forbidden; **404 for records outside the caller's tenant** (never 403); 409 state conflicts; 429 throttled/locked; 503 readiness.
- **Correlation**: every response has `X-Request-ID` (client may send one: 8-64 chars `[A-Za-z0-9._-]`).
- **Caching**: `Cache-Control: no-store` on all `/api/` responses unless an endpoint explicitly opts in.
- **Serializers**: explicit field lists only (never `__all__`); read-only serializers for cross-party views; separate serializers per audience (self, counter-party, admin).
- **Money/quantities**: strings in JSON (`"1250.50"`), never JSON floats.
- **Dates**: ISO 8601 UTC.
- **Idempotency**: state-creating endpoints (orders, payments) accept `Idempotency-Key` (Phase 8-9).
- **Throttling**: scopes `anon`, `user`, `login`, `otp`; per-account lockout after repeated failed logins.
- **Views**: thin; business operations in `services.py`, reads in `selectors.py`.

## Adding an endpoint (checklist)
1. Permission class + object-level check (or selector scoping). 2. Explicit serializer for each audience. 3. `extend_schema` annotations. 4. Tests: anonymous, wrong role, cross-organisation, validation, privacy (no forbidden fields). 5. Audit sensitive actions. 6. Update this doc and the status file.
