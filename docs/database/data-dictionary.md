# Data Dictionary

## 1. Implemented tables (Phase 1)

### `accounts_user`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | internal only, never shown to other parties |
| email | varchar(254) unique | stored lower-case; also `lower(email)` unique constraint |
| public_id | varchar(20) unique | `CUxxxxx`, `SLxxxx`, `ADxxxx` |
| full_name | varchar(150) | |
| role | varchar(20) | check in (customer, seller, super_admin) |
| is_active | bool | deactivated users are rejected at login and on every request |
| is_staff | bool | Django Admin only; check: staff ⇒ super_admin |
| password | varchar | Argon2 hash |
| email_verified_at | timestamptz null | set by Phase 2 verification |
| last_login, created_at, updated_at | timestamptz | |

### `organizations_organization`
`id`, `name` (200), `org_type` (customer\|seller), `is_active`, timestamps. GST, address, bank and KYC fields arrive in Phases 2-3 in separate, access-controlled tables.

### `organizations_organizationmembership`
`user_id` → user (CASCADE), `organization_id` → org (CASCADE), `role` (owner\|member); unique `(user, organization)`. Service rule: user role must match organization type; admins are never members.

### `audit_auditlog` (append-only)
`created_at`, `actor_id` (SET NULL) + `actor_public_id` (kept after deletion), `action` (e.g. `auth.login.failed`), `target_type`, `target_id`, `metadata` (JSON; never raw PII/secrets), `ip_address`, `request_id`.

### `core_idsequence`
`key` PK, `last_value`. Incremented under `SELECT ... FOR UPDATE` (see `apps/core/ids.py`).

### `core_platformsetting`
`key` unique, `value` JSON, `description`, `is_public`. **Never store secrets here.**

### `token_blacklist_outstandingtoken / blacklistedtoken`
Managed by djangorestframework-simplejwt. Expired rows are purged daily by the Celery Beat task `flush_expired_tokens`.

## 2. Conventions

| Topic | Rule |
|---|---|
| Time | stored UTC; `TIME_ZONE` setting (default Asia/Kolkata) used for display |
| Currency | `PLATFORM_DEFAULT_CURRENCY=INR`; store ISO code alongside amounts when multi-currency is ever needed |
| Money / quantity | `DecimalField` only |
| Enumerations | `TextChoices` + DB `CHECK` constraint |
| Deletion | hard delete only for non-financial data; audit and financial records retained |
| Naming | snake_case tables per app label |

## 3. Sensitive data classification

| Class | Examples | Rule |
|---|---|---|
| Secret | passwords, tokens, API keys | never logged; hashed/stored in env or vault |
| Restricted PII | KYC documents, bank details, GST/PAN | private storage, admin-only unless an exception is documented |
| Party contact | phone, email, address | visible only to owner and admin; opposite party sees public ID |
| Internal | admin notes, audit log | admin only |
| Public | approved public seller profile fields | explicitly allow-listed |

## 4. Retention (proposal - pending D-10/D-11)

| Data | Proposed retention |
|---|---|
| Audit logs | ≥ 7 years (financial/dispute evidence); archive after 1 year |
| Orders, invoices, payments | ≥ 8 years (tax records; confirm with advisor) |
| KYC documents | duration of seller relationship + legally required period |
| Failed-login audit rows | 1 year |
| Refresh-token blacklist | until token expiry (+purge) |
| Backups | DB dumps 14 days local (+90 days if S3 enabled) |
