# Role-Permission Matrix

Phase 1 implements three coarse roles. The matrix below separates **enforced now** from **target** permissions so nothing is mistaken for implemented.

## 1. Enforced in Phase 1

| Capability | Anonymous | Customer | Seller | Super Admin |
|---|---|---|---|---|
| `GET /health/`, `/ready/` | ✅ | ✅ | ✅ | ✅ |
| `POST /auth/login/` (with CSRF) | ✅ | ✅ | ✅ | ✅ |
| `GET /auth/me/` | ❌ 401 | ✅ own | ✅ own | ✅ own |
| `GET /portals/customer/` | ❌ 401 | ✅ | ❌ 403 | ❌ 403 |
| `GET /portals/seller/` | ❌ 401 | ❌ 403 | ✅ | ❌ 403 |
| `GET /portals/admin/` | ❌ 401 | ❌ 403 | ❌ 403 | ✅ |
| `GET /organizations/` | ❌ 401 | ✅ own orgs | ✅ own orgs | ✅ all |
| `GET /organizations/{id}/` foreign org | ❌ 401 | ❌ 404 | ❌ 404 | ✅ |
| `GET /schema/`, `/docs/` (production) | ❌ 401 | ❌ 403 | ❌ 403 | ✅ |
| Django Admin (disabled by default; staff only) | ❌ | ❌ | ❌ | ✅ if enabled |

Verified by `tests/test_permissions.py`, `tests/test_organizations.py`.

## 2. Target matrix (Phases 2-13) - to be confirmed against D-05, D-12

| Resource / action | Customer | Seller | Admin |
|---|---|---|---|
| Own profile / company | R/W | R/W | R/W any |
| Seller public profile | R (approved fields) | R/W own | R/W |
| Seller KYC / bank details | ❌ | R/W own | R |
| Catalog categories/grades | R | R (propose) | R/W |
| Seller listings | R (approved) | R/W own | R/W, approve |
| RFQ | C, R/Cancel own | R assigned (customer identity withheld) | R/W all, assign/reassign/cancel |
| Assignment response | ❌ | accept/reject own | override |
| Quotation | R shared + approve/reject own | C/R/W own | review, approve, forward |
| Order | R own | R own fulfilment, update dispatch/delivery | R/W all, cancel |
| Payment | R own status | R status only | R/W, reconcile |
| Invoice | R own | R own | R/W |
| Commission | ❌ | R own (advanced) | R/W |
| Complaints/disputes | C/R own | R involved | R/W all |
| Reviews | C own (verified order) | R own | moderate |
| Users/roles/permissions | ❌ | ❌ | R/W |
| Audit logs | ❌ | ❌ | R |
| Platform settings | ❌ | ❌ | R/W |

C=create, R=read, W=write. **Cross-party rule**: customers and sellers never see each other's phone, email, bank, KYC or notes; only public IDs and approved profile fields (exceptions per D-05).
