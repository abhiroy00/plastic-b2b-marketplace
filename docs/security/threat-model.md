# Threat Model (STRIDE, Phase 1 baseline)

> This is an engineering analysis, **not** an audit. No independent security assessment has been performed.

## 1. Assets
Credentials and sessions · customer/seller identity and contact data · KYC documents and bank details · pricing/quotation data · order/payment records · audit log · secrets (env, signing key) · availability of the single server.

## 2. Actors
Anonymous internet user · authenticated customer · authenticated seller (possible competitor) · malicious insider with seller/customer account · compromised admin account · automated attacker (credential stuffing, scanners) · supply-chain attacker · cloud/host operator error.

## 3. Trust boundaries and data flows

```mermaid
flowchart LR
    I((Internet)) -->|TLS| N[Nginx]
    N -->|plain HTTP, internal network| D[Django]
    D --> P[(PostgreSQL)]
    D --> R[(Redis)]
    D --> F[(private media)]
    GH[GitHub Actions] -->|OIDC| AWS[AWS SSM]
    AWS --> H[EC2 host]
    classDef boundary stroke-dasharray: 4 4
```
Boundaries: Internet↔Nginx · Nginx↔app network · app↔data stores · CI↔AWS · tenant↔tenant (logical).

## 4. Threats and mitigations

| # | STRIDE | Threat | Mitigation (status) |
|---|---|---|---|
| T1 | Spoofing | Credential stuffing / brute force on login | IP throttle (scope `login`), per-email lockout (5 failures / 15 min), Nginx rate limit, Argon2 hashing, 12-char min password validators (✅) |
| T2 | Spoofing | Account enumeration | Identical error/status for unknown vs wrong password; dummy hash verification; lockout applies to unknown emails (✅). Registration/reset flows must keep this property (Phase 2) |
| T3 | Spoofing | Token theft via XSS | HttpOnly cookies; no web storage (ESLint rule + test); strict CSP at Nginx and API; no `dangerouslySetInnerHTML` (✅) |
| T4 | Tampering | CSRF on cookie-authenticated requests | SameSite=Lax + enforced CSRF token on unsafe methods incl. login/refresh/logout (✅) |
| T5 | Tampering | JWT forgery/replay | HS256 with secret from env (prod refuses weak key); 15-min access; refresh rotation + blacklist; replay of rotated token rejected (✅). Consider asymmetric keys later |
| T6 | Tampering | Invalid state transitions, double orders/payments | Central state machine, row locks, idempotency keys, DB constraints (planned Phases 5-9) |
| T7 | Repudiation | Admin denies a sensitive action | Append-only audit log with actor, IP, request ID (✅ foundation; coverage grows per feature) |
| T8 | Info disclosure | Cross-tenant data access (IDOR) | Selector scoping + 404 for foreign records; tests per resource (✅ for organizations; mandatory pattern) |
| T9 | Info disclosure | Counter-party contact/KYC/bank leakage via API, search, PDF, export, logs, notifications | Explicit allow-list serializers per audience; privacy tests per feature; log redaction; private media not served by Nginx (✅ foundations; enforced per feature) |
| T10 | Info disclosure | Secrets or PII in logs/metrics | Redaction filter (tokens, emails, key=value secrets, JWTs); metrics labels exclude PII; audit stores hashed identifiers (✅) |
| T11 | Info disclosure | Verbose errors | Uniform envelope; 500s return no internals; readiness shows pass/fail only (✅) |
| T12 | Info disclosure | Docs/metrics/admin exposed | Docs require Super Admin in prod; `/metrics` and Django admin blocked at Nginx; admin disabled unless enabled (✅) |
| T13 | DoS | Request floods, slow clients | Nginx limit_req + timeouts, body-size cap, Gunicorn timeouts, DRF throttles, container memory limits (✅). No DDoS protection beyond this (CloudFront/WAF not in scope) |
| T14 | DoS | Single server failure | Accepted risk; backups, restart policies, alarms (documented) |
| T15 | EoP | Role escalation | Role not writable via API; DB checks; permission classes per portal; `is_staff` limited to super_admin (✅) |
| T16 | EoP | Malicious file upload | Size cap, magic-byte + extension validation (✅ utility); private storage; **malware scanning (ClamAV) planned Phase 3** before documents are usable |
| T17 | Supply chain | Malicious/vulnerable dependency or Action | Hash-pinned lock files, `npm ci`, pip-audit/npm audit, Trivy, Action SHA pinning, Dependabot/renovate recommended (✅ partly) |
| T18 | Supply chain | Compromised CI used to reach AWS | OIDC role limited to `environment:production` of this repo, least-privilege SSM/S3 policy, required reviewers, deploy disabled by default (✅ designed; not provisioned) |
| T19 | Tampering | Webhook forgery/replay (Razorpay) | Signature verification + idempotent event table (planned Phase 9) |
| T20 | Info disclosure | Host compromise exposing data | Encrypted EBS, IMDSv2 only with hop limit 1, no SSH, minimal IAM, non-root containers, `no-new-privileges`, dropped capabilities (✅ designed) |
| T21 | Info disclosure | Insecure backups | Backups mode 700, optional SSE S3; restore drill in Phase 14 |

## 5. Residual risks / open items
Malware scanning · WAF/DDoS · secrets rotation procedure · Redis has no auth (private network only; add `requirepass` if network model changes) · audit log not DB-immutable · single-instance availability · MFA for admins (recommended in Phase 2) · penetration test before go-live.
