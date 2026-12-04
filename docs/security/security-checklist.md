# Security Checklist

Legend: ✅ implemented and tested in Phase 1 · 🟡 designed/documented, not yet built or verified · ⏳ planned phase · ❌ not done.
No item here implies a passed audit.

## Application
| Control | Status | Evidence |
|---|---|---|
| Argon2 password hashing, 12-char minimum, common/numeric/similarity validators | ✅ | `config/settings/base.py`; tests use MD5 hasher only in `testing.py` |
| JWT access 15 min, refresh 7 days, rotation + blacklist | ✅ | `tests/test_auth.py` |
| HttpOnly cookies, SameSite=Lax, Secure in prod, refresh path-scoped | ✅ | `test_login_sets_httponly_cookies...`; `production.py` |
| CSRF enforced for cookie-authenticated unsafe methods | ✅ | `test_cookie_authenticated_unsafe_requests_require_csrf` |
| No tokens in `localStorage`/`sessionStorage` | ✅ | ESLint `no-restricted-globals` + `auth.test.tsx` |
| Login throttling + per-account lockout | ✅ | `test_account_lockout...`, `test_login_endpoint_is_rate_limited` |
| OTP throttling scope | ✅ | `otp` rate defined; endpoints live since Phase 2 |
| Account enumeration prevention (login) | ✅ | `test_wrong_password_and_unknown_email_are_indistinguishable` |
| RBAC permission classes per portal | ✅ | `tests/test_permissions.py` (3×3 matrix) |
| Object-level auth + org isolation | ✅ | `tests/test_organizations.py` |
| Role not client-controllable | ✅ | `test_role_is_not_user_controllable_via_api` |
| Uniform error envelope, no internals in 500s | ✅ | `test_unhandled_exception_returns_generic_500...` |
| Health/readiness leak no infrastructure details | ✅ | `test_ready_reports_failure_without_leaking_details` |
| Log redaction (secrets, tokens, emails) | ✅ | `tests/test_platform.py` redaction cases |
| Audit log append-only; no raw emails | ✅ | `tests/test_audit.py` |
| Upload validation (size, magic bytes, extension) | ✅ utility | `tests/test_platform.py`; no upload endpoint yet |
| Malware scanning for uploads | ✅ design; 🟡 verified in this environment | `apps/core/malware_scan.py` (clamd); fail-closed (scan failure/unreachable never treated as clean); `MALWARE_SCAN_ENABLED` on by default, production refuses to start with it off; **no ClamAV daemon installed in this local macOS environment**, so uploads here are marked `skipped_dev`, never `clean` - real scanning is exercised only where a clamd container runs (Docker/CI) |
| Private KYC storage not web-served | ✅ | `PRIVATE_MEDIA_ROOT` via `apps.core.storage.private_storage`; confirmed locally: files live outside `MEDIA_ROOT`, 404 under `/media/`, streamed only via the audited `sellers/admin/.../download/` API |
| Payment secrets: never store card/CVV/UPI PIN | ✅ design | Phase 9 - no card/CVV/UPI field exists anywhere in the schema; Razorpay is meant to be hosted checkout, but **no real Razorpay Checkout widget was exercised in this environment** (no real credentials) - only the dev-stub code path (`FEATURE_FLAGS['RAZORPAY']` off) was run and tested |
| Payment confirmation idempotency | ✅ | `apps.payments.services.confirm_payment()` - a repeated call for an already-paid order is a no-op; `tests/test_payments.py` |
| Webhook signature + idempotency | **NOT BUILT** | A Razorpay webhook receiver was not implemented this phase - payment confirmation is client-driven only (customer calls `confirm/` after checkout); the signature-verification code path exists in `apps.payments.services.confirm_payment()` for when real credentials are configured, but is untested against a real Razorpay payload. Revisit before relying on Razorpay in production. |
| Admin MFA | Deferred by explicit instruction (2026-12-03): admin login stays password-only | |

## Transport and headers
| Control | Status |
|---|---|
| HTTPS redirect, HSTS, secure cookies in production | ✅ settings; 🟡 live verification at deployment |
| CSP (API strict; docs/admin relaxed; SPA strict at Nginx) | ✅ API tests; 🟡 SPA header verified only at deployment |
| X-Frame-Options DENY, nosniff, Referrer-Policy, Permissions-Policy | ✅ |
| `manage.py check --deploy` clean with production settings | ✅ `test_django_deploy_check_passes...` |
| Production refuses weak secret key / wildcard hosts / non-HTTPS origins | ✅ `test_production_settings_refuse_unsafe_configuration` |
| CORS strict allow-list (same-origin by design) | ✅ |

## Infrastructure and supply chain
| Control | Status |
|---|---|
| Only Nginx publishes ports; DB/Redis internal; Grafana loopback | ✅ compose; 🟡 asserted in CI, never run (Docker unavailable locally) |
| Non-root backend container, `no-new-privileges`, `cap_drop: ALL`, read-only root FS | ✅ config; 🟡 not run locally |
| Encrypted EBS, IMDSv2 required (hop limit 1), no inbound SSH, SSM admin | 🟡 CloudFormation drafted and cfn-lint clean; **not provisioned** |
| OIDC deploy role scoped to `environment:production` | 🟡 drafted; not provisioned |
| Hash-pinned Python deps; `npm ci`; pinned image tags; Actions pinned by SHA | ✅ |
| pip-audit, npm audit, Bandit, Trivy (image + IaC), Gitleaks in CI | 🟡 pip-audit/Bandit/npm audit run locally and in CI, clean; Gitleaks runs in CI, clean; Trivy backend-image scan now passes in CI (fixed 2026-12-04 - see below); Trivy edge-image scan has one known, real, currently-unfixable-from-here finding (see below); Trivy repository/IaC scan and the shell/CloudFormation lint step have still never run, because the workflow only reaches them once every earlier Infrastructure-job step passes |
| **nginx CVEs in the edge image (CRITICAL)** | 🟡 **mitigation applied 2026-12-04, awaiting real CI confirmation** | Trivy's CI scan flagged nginx 1.28.3-r1 (from the "stable" `nginx:1.28-alpine` base) for several CVEs (incl. CRITICAL `CVE-2026-113425`) with "fixed in 1.28.3-r8" - and nginx.org's own apk repo for that stable branch still served nothing newer than 1.28.3-r1 as of this date (confirmed against its live `APKINDEX`), so no `apk upgrade` from the Dockerfile could fix it. At the user's explicit instruction, `frontend/Dockerfile` was switched from `nginx:1.28-alpine` to `nginx:mainline-alpine` (confirmed via `nginxinc/docker-nginx`'s Dockerfile source and nginx.org's own mainline `APKINDEX`: this resolves to nginx 1.31.10-r1 on Alpine 3.24, the newest build nginx.org itself currently publishes on that line). This is a genuine version-line change (stable 1.28.x -> mainline 1.31.x), not a patch of the same release, so it is documented here as a deliberate, user-approved substitution rather than a silent one. Whether 1.31.10-r1 actually clears Trivy's specific CVE findings is **not yet confirmed** - pending the next CI run's Trivy edge-image scan result. |
| Pre-commit hooks (ruff, gitleaks, bandit, prettier, eslint, conventional commits) | ✅ configured; not installed in this session |
| Secrets management: env files mode 600, never committed | ✅ `.gitignore`, `validate-env.sh` |
| Dependabot/Renovate | ❌ not configured (recommend enabling on GitHub) |
| Independent penetration test | ❌ **NOT RUN** - requires an independent third party; cannot be performed by the same agent that built the system, and no such engagement exists yet. Required before go-live (Phase 14-15). |
| Load/concurrency testing (Gunicorn workers under real Linux, sustained load) | ❌ **NOT RUN** - this development environment is a single macOS sandbox without Docker/Gunicorn-on-Linux available; `backend/locust/` has a drafted scenario but it has never been executed against a Linux/Gunicorn deployment. Must be run during Phase 15 provisioning, before go-live. |

## Phase 14 re-verification (2026-12-04)
Re-ran every locally-runnable check against the full Phase 0-13 codebase (355 backend tests, 92 frontend tests at the time):
- `pip-audit` (backend deps): no known vulnerabilities.
- `bandit -r apps config`: 0 issues (10,924 lines scanned).
- `npm audit` (frontend deps): 0 vulnerabilities.
- `pytest tests/test_platform.py`: 34 passed (deploy-check, redaction, error-envelope, upload-validation tests all still green).
- Grepped every `apps/*/serializers.py` for `fields = "__all__"`: none found - every serializer still uses an explicit allow-list.
- Grepped every `apps/*/views.py` for a missing `permission_classes`: only `apps.organizations.views.OrganizationViewSet` has none, confirmed intentional and safe - it relies on the global `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` (`config/settings/base.py`), and `tests/test_organizations.py` already asserts anonymous access returns 401. Its `profile` action additionally scopes by `get_queryset()` (non-members get 404) and restricts edits to the organisation owner or Super Admin.
- Grepped every serializer for `phone`/`email`/`bank_account`/`ifsc`/`pan_number`/`gst_number`/`kyc`: the only matches outside `apps.accounts` (self-only `UserSerializer`/`AdminUserSerializer`, both already audience-correct) are `apps.organizations.serializers.OrganizationProfileSerializer` (GST/PAN/contact - reachable only via `OrganizationViewSet`, which is scoped to the caller's own orgs or Super Admin, never a counter-party) and `apps.sellers.serializers.KycDocumentSerializer`/`AdminKycDocumentSerializer` (reachable only via `IsSeller`-gated own-profile or `IsSuperAdmin`-gated admin endpoints, with document bytes streamed only through the audited admin download view). No leak found.
- No code changes were required by this pass; it is a confirmation, not a new control.

## Per-feature gate (apply to every new endpoint/export/PDF/notification)
1. Who may see each field? Serializer per audience. 2. Cross-tenant test returns 404. 3. Counter-party contact/KYC/bank fields absent (test). 4. Audit sensitive writes. 5. Logs contain no PII. 6. Throttle if abusable.
