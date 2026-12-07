# Project Status

Last updated: 2026-12-05 · **PolyNexus marketplace UI (storefront + three themed portals) added on branch `feature/polynexus-marketplace-ui` - see detail below.** · Current phase: **Phase 0-14 finished locally where this sandboxed environment physically allows it. GitHub is now resolved (`gh` authenticated, CI running on every push - see Blockers); Docker is still not runnable in this local session, but CI's real Docker-based Infrastructure job is actually exercising it and its one real failure (Trivy backend-image CVEs) was just fixed. Phase 14's independent penetration test and Linux/Gunicorn load test are honestly marked NOT RUN - see Phase 14 detail below. Phase 15 is PREP-ONLY: by explicit user decision, only non-AWS documentation deliverables (UAT plan, release checklist, handover template) were drafted; no AWS resource was provisioned and no AWS command was run - see Phase 15 detail below. Its actual deliverable (a live system) remains NOT started, pending D-17/D-19/D-20/D-21 and explicit deployment approval.**
Legend: DONE = executed and verified in this environment · PARTIAL · BLOCKED (named blocker) · NOT RUN (written but never executed).

## Phase summary
| Phase | Status |
|---|---|
| Phase 0 - requirements and architecture | **DONE** (22 mandatory docs + CLAUDE.md/AGENTS.md written) |
| Phase 1 - foundation and DevOps | **PARTIAL**: application/code verified; GitHub/CI **RESOLVED** (gh authenticated, CI runs on every push); a local Docker daemon is still not running in this session, but CI's own Docker-based checks already run and mostly pass - see Blockers |
| Phase 2 - identity and access management | **DONE**: registration, email verification + OTP, password reset, account management, business profile - see detail below |
| Phase 3 - seller onboarding and verification | **DONE**: KYC upload, malware scan (design), private storage, admin review, seller lifecycle - see detail below |
| Phase 4 - catalog and inventory | **DONE**: canonical catalog (categories/attributes/grades/specs/TDS/SDS), seller listings with admin approval, stock ledger, search/filters - see detail below |
| Phase 5 - RFQ and Booking Mode A | **DONE**: requirement submission, admin review and seller assignment, seller accept/reject, RFQ state machine - see detail below |
| Phase 6 - Booking Mode B | **DONE**: customer-selected seller, reusing Phase 5's assignment service; browse-to-request flow; admin monitoring - see detail below |
| Phase 7 - Quotations | **DONE**: seller quoting with versioned revisions, admin review/share, customer compare/approve/reject, 7-day auto-expiry (Celery Beat) - see detail below |
| Phase 8 - Orders | **DONE**: idempotent order confirmation from an approved quotation, inventory reservation/release, payment-state housekeeping, cancellation, D-05 post-order identity reveal - see detail below |
| Phase 9 - Payments, invoices, commission | **DONE**: Razorpay payment (dev-stub when no real credentials are configured), platform invoices (D-01), flat configurable GST (D-02) and commission (D-04), manual seller payout tracking (D-03) - see detail below |
| Phase 10 - Dispatch and delivery | **DONE**: `Shipment`/`DeliveryRecord` tracking (FR-LOG-01), seller-fulfilled dispatch/in-transit/delivered/delivery-failed/redispatch, customer confirm-receipt, Super Admin monitoring/override - see detail below |
| Phase 11 - Communication and notifications | **DONE** (D-16): in-app + dev-only email notifications on the seven key status changes, shared notification bell across all three portals; admin-mediated messaging threads (`communications` app, one per requirement assignment, D-05-enforced routing) wired into the Seller/Customer/Admin RFQ-quotation pages. SMS/WhatsApp stay deferred behind `FEATURE_WHATSAPP`, per D-16 - see detail below |
| Phase 12 - Ratings, complaints, disputes | **DONE** (D-14): verified order reviews (`reviews` app - one per completed order, auto-published, admin hide/unhide); complaints/disputes (`complaints` app - customer or seller raised on a delivered/completed order, admin-mediated `open -> in_review -> resolved/rejected` resolution, no automated refund/payout) - see detail below |
| Phase 13 - Advanced admin and analytics | **DONE**: KPI dashboards (Recharts) for admin and seller, CSV order exports, a Super Admin audit-log viewer, a generic platform-settings console, and a stock-sufficiency "suggestion only" signal added to the existing eligible-seller picker (never an auto-assignment) - see detail below |
| Phase 14 - Security, performance, QA | **PARTIAL (D-18)**: full privacy/authorization re-audit, backup-restore drill, expanded Playwright E2E, and a UI/UX accessibility pass all **DONE**; independent penetration test and Linux/Gunicorn load testing are honestly **NOT RUN** - impossible inside this sandboxed single-machine environment, by explicit user decision - see detail below |
| Phase 15 - Production deployment and UAT | **PREP-ONLY**: UAT plan, go-live release checklist, and a handover template drafted; existing CloudFormation/CI-CD/Nginx infra re-confirmed clean (`cfn-lint`); **no AWS resource provisioned, no AWS command run, no deployment attempted** - blocked on D-17/D-19/D-20/D-21 and explicit deployment approval, by explicit user decision - see detail below |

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
| Docker configuration validates | ✅ **RESOLVED 2026-12-04** | Docker daemon still isn't running in this local macOS session (CLI installed, socket unreachable), so these specific commands haven't been run *here* - but GitHub Actions CI runs all of them on real Ubuntu/Docker on every push, and CI run 47300231125 confirms `docker compose config`, both image builds, and `nginx -t` (the "Nginx configuration test" step) all pass, as part of the first fully-green CI run this project has had. See row 2 under Blockers below for the full history. |
| Security checks execute | PARTIAL | Run locally: Ruff (clean), Bandit (0 issues), pip-audit (no known vulns), npm audit (0), `check --deploy` (clean), cfn-lint (clean). **Trivy and Gitleaks NOT RUN** (need Docker/CI) |
| Git repository initialised | DONE | local repo, branches `main` and `develop` |
| GitHub private repo created | **BLOCKED** | `gh` CLI not installed and no GitHub authentication available in this session. Required: install GitHub CLI (`winget install GitHub.cli`), run `gh auth login`, then create `plastic-b2b-marketplace` (private) and push |
| Initial commits pushed | **BLOCKED** | no remote |
| GitHub CI executed and verified | **BLOCKED** | depends on the remote; workflows validated only as YAML |
| CD pipeline prepared, deployment disabled | DONE | `deploy.yml` skips unless `PRODUCTION_DEPLOY_ENABLED=true`; never run |
| AWS EC2 deployment documentation | DONE | docs + CloudFormation drafts (cfn-lint clean); **nothing provisioned** |
| Architecture docs / CLAUDE.md / roadmap | DONE | `docs/`, `CLAUDE.md` |

## Phase 2 detail (2026-12-03, run on macOS + Docker Desktop + Homebrew PostgreSQL/Redis)
- **Backend**: `apps/accounts` gained `EmailOTP` (6-digit, hashed, single-use, rate-limited via the
  existing `otp` throttle scope) and endpoints `auth/register/`, `auth/email/verify/request|confirm/`,
  `auth/password/reset/request|confirm/`, `auth/password/change/`, `auth/me/` (now also `PATCH`),
  `auth/admin/users/` (Super Admin read-only directory). `apps/organizations` gained
  `OrganizationProfile` (GST, PAN, registered/billing address; one-to-one, access-controlled,
  separate from the public `OrganizationSerializer`) and `organizations/{id}/profile/` (GET/PUT,
  owner-or-Super-Admin only, 404 for non-members). OTP emails are sent via a new Celery task
  (`apps.accounts.tasks.send_account_email`), verified against the real Redis broker.
- **Frontend**: `RegisterPage`, `ForgotPasswordPage`, `ResetPasswordPage`, a portal `AccountPage`
  (email verification, name, password change, business profile form) at `/customer/profile` and
  `/seller/profile`, and an admin `CustomersPage` at `/admin/customers`. Nav items that were
  `Pending · Phase 2` are now live; login/landing copy updated.
- **Decisions applied** (see `requirements/open-business-decisions.md`): D-12 resolved - a single
  `super_admin` role continues; granular admin roles are deferred to the phase that needs them.
  Admin MFA (security checklist, "recommended Phase 2") is explicitly deferred by instruction -
  admin login stays password-only.
- **Verified end-to-end in a live browser** (Playwright against the Vite dev/preview server and the
  real Django/PostgreSQL/Redis/Celery stack, not mocks): register as customer and as seller →
  auto sign-in → organisation created → email OTP sent by Celery and confirmed → business profile
  saved → password reset by OTP → re-login with the new password → Super Admin directory lists
  both accounts. Screenshots taken during this run are not committed (local verification only).
- **Out of scope for Phase 2** (unchanged): KYC documents, bank details, seller approval workflow
  (Phase 3); granular admin roles and admin MFA (deferred, see above); data retention/deletion
  rules (D-11, still open).

## Phase 3 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **Backend**: new `apps/sellers` app. `SellerProfile` state machine
  (`pending_submission -> under_review -> approved/rejected/resubmission_required ->
  suspended -> approved`) with append-only `SellerStatusHistory`; `KycDocument`
  (`pan`, `gst_certificate`, `business_registration` - one row per type, re-upload
  replaces it) stored via a new private, non-web-served filesystem storage
  (`apps.core.storage.private_storage`, `PRIVATE_MEDIA_ROOT`). Uploads go through
  the existing `apps.core.uploads.validate_upload` (size/magic-bytes/extension)
  plus a new `apps.core.malware_scan` module (ClamAV/clamd over the network
  socket) - fail-closed: a scan failure or unreachable daemon is rejected, never
  treated as clean. Endpoints: `sellers/me/`, `sellers/me/documents/` (seller;
  uploading the last required document auto-advances the profile to
  `under_review`); `sellers/admin/`, `sellers/admin/{org}/`,
  `.../documents/{id}/download/` (audited stream of the private file),
  `.../approve|reject|request-resubmission|suspend|reinstate/` (Super Admin only).
  Reviewer identity and admin notes are never serialized to the seller.
- **Frontend**: seller `VerificationPage` (`/seller/business-verification`) and
  admin `SellersPage` (`/admin/sellers-kyc`); `Pending · Phase 3` nav items for
  both are now live.
- **Decision applied**: D-10 resolved - KYC document list is PAN card + GST
  registration certificate + business registration proof; verification is manual
  Super Admin review only (no third-party KYC provider is approved). Retention
  period is still open (D-11).
- **Verified end-to-end** against the real stack (curl and a live Playwright
  browser, not mocks): registered a seller, uploaded all three documents (profile
  auto-advanced to `under_review`), confirmed the stored file is **not** reachable
  under `/media/` (404) and downloads byte-for-byte identical only through the
  audited admin endpoint, approved the seller as Super Admin (reviewer identity
  shown to the admin, confirmed absent from the seller's own view), and exercised
  suspend -> reinstate and reject -> request-resubmission -> re-upload ->
  `under_review` again.
- **Known local limitation, documented, not hidden**: `clamd`/`clamscan`/
  `freshclam` are **not installed** in this macOS environment (confirmed via
  `which` and `brew list`), so malware scanning could not be exercised against a
  real ClamAV daemon here; every upload in this session is honestly marked
  `scan_status: "skipped_dev"`, never `"clean"`. `MALWARE_SCAN_ENABLED` defaults to
  on; `development.py` defaults it off only because most local setups lack
  ClamAV; `production.py` raises `ImproperlyConfigured` if it is off. Running a
  real `clamd` (e.g. the `clamav/clamav` Docker image) and setting
  `MALWARE_SCAN_ENABLED=true` needs no code change to exercise genuine scanning.
- **Out of scope for Phase 3** (unchanged): product/listing data (Phase 4), the
  RFQ/quotation/order purchase flow (Phases 5-8) - this marketplace is
  quotation-driven, not a direct "add to cart" purchase flow; bank details (Phase
  9); KYC document retention/deletion rules (D-11, still open).

## Phase 4 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **Backend**: two new apps, kept separate per architecture constraints
  (canonical catalog vs. seller listings). `apps.catalog`: `MaterialCategory`,
  `MaterialAttribute` (global or per-category; text/number/choice - attributes
  are data, never hard-coded), `MaterialGrade` (unique per category; TDS/SDS
  files in the Phase 3 private storage), `MaterialSpecification` (EAV grade↔
  attribute values). `catalog/categories|attributes|grades/` (any
  authenticated role reads; Super Admin only writes, via a new reusable
  `IsAuthenticatedReadSuperAdminWrite` permission - D-13), `grades/{id}/
  specifications/`, `grades/{id}/documents/` (multipart TDS/SDS upload),
  `grades/{id}/tds|sds/` (authenticated streaming download, never a public
  URL). `apps.inventory`: `SellerListing` (`pending_approval ->
  approved/rejected`; a separate `is_active` pause/resume that never re-triggers
  approval; editing price/MOQ/packaging/lead-time/HSN never requires
  re-approval), `Inventory` + append-only `InventoryTransaction` ledger
  (`select_for_update` row locking, balance snapshot per entry, negative
  balance rejected). `listings/` (catalog browse - category/grade/price-range/
  state-city/numeric-attribute-range filters via `django_filters`),
  `listings/mine/` (seller create/list/update own listings),
  `listings/mine/{id}/active|inventory/`, `listings/admin/` +
  `.../approve|reject/` (Super Admin only, audited). Customer/seller-facing
  serializers never expose reviewer identity or rejection reasons on the public
  browse endpoint (per-audience allow-lists, same pattern as Phase 3).
- **Frontend**: seller `ProductListingsPage` (`/seller/product-listings` -
  create a listing, pause/resume, restock with ledger history), admin
  `CatalogPage` (`/admin/catalog` - category/attribute/grade management,
  TDS/SDS upload, listing approval/rejection), customer
  `MaterialsSellersPage` (`/customer/materials-sellers` - browse with
  category/price filters; the purchase action is labelled `Pending · Phase 5`,
  since this marketplace buys via quotation, not "add to cart"); `Pending ·
  Phase 4` nav items for all three portals are now live.
- **Decisions applied**: D-13 resolved - catalog/listing browse (including
  price, MOQ, packaging, lead time) is visible only to signed-in accounts,
  never anonymous visitors. D-15 resolved - kilogram (3 decimal places) is the
  canonical stored unit for all quantities; MT is a seller-chosen display
  conversion only, never stored.
- **Verified end-to-end** against the real stack (curl, not mocks): created a
  category, a numeric attribute (MFI) and a grade as Super Admin; set and
  re-set a specification value (this caught and fixed a real prefetch-cache
  staleness bug where the API response didn't reflect the just-written value -
  a regression test was added); uploaded and downloaded a TDS file, confirming
  401 for anonymous and a byte-identical stream when authenticated; approved
  the dev seller's KYC directly via the shell (Phase 3 already verified that
  flow end-to-end); logged in as that seller, created a listing (`pending_
  approval`), restocked its inventory to 1000 kg; approved the listing as Super
  Admin; logged in as the dev customer and confirmed the listing now appears on
  the browse endpoint with the correct public fields (seller organisation name,
  price, MOQ, packaging, stock) and none of the admin-only ones
  (`reviewed_by_public_id`, `rejection_reason`).
- **Two further real bugs found by TDD and fixed before reaching this
  verification pass** (both back-filled with regression tests): a dead
  filtering condition in `categories_for_user`/`grades_for_user` that defeated
  the selector's own inactive-category hiding for every caller; and a type-
  casting bug in `set_specification` that stored numeric values as raw strings
  instead of `Decimal`, silently defeating the `DecimalField`/no-`Decimal`-only
  rule.
- **Out of scope for Phase 4** (unchanged): the RFQ/quotation/order purchase
  flow (Phases 5-8) - browsing a listing is implemented, buying it is not;
  inventory *reservation* tied to an order (`reserved_kg` exists as a field,
  but nothing writes to it yet - that lands with Phase 8 order confirmation).

## Phase 5 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **Backend**: two new apps. `apps.requirements`: `Requirement` (a customer's
  RFQ; `submitted -> assigned -> accepted`, plus `cancelled`; append-only
  `RequirementStatusHistory`; year-scoped public ID `RFQ-YYYY-xxxxx` via a new
  `apps.core.ids.next_year_scoped_public_id()` helper). `apps.assignments`:
  `RequirementAssignment` (one seller's assignment to one requirement;
  `pending -> accepted`/`rejected`; unique per requirement+seller) and an
  eligible-sellers selector matching a requirement's category/grade against
  sellers with an approved, active listing. `requirements/mine/` (customer
  submit/list/retrieve/cancel own - org-isolated, 404 for another customer's),
  `requirements/admin/` + `.../cancel|escalate/` (Super Admin; escalation is a
  flag, not a status, so it never blocks admin action), `assignments/admin/
  requirements/{id}/eligible-sellers|assign/` (assign 1..n sellers in one
  call), `assignments/mine/` + `.../accept|reject/` (seller response, own
  assignments only). Rejecting the only active assignment reverts the
  requirement to `submitted` for reassignment; accepting moves it to
  `accepted` (other sellers may still accept too, feeding Phase 7
  quotations). The customer-facing serializer never exposes admin-internal
  escalation fields; the seller-facing serializer never exposes the
  customer's organisation name or any other identity beyond their public ID
  (D-05).
- **Frontend**: customer `MyRfqsPage` (`/customer/my-rfqs`), seller
  `CustomerRequestsPage` (`/seller/customer-requests`), admin
  `RfqAssignmentPage` (`/admin/rfqs-assignment`); `Pending · Phase 5` nav items
  for all three portals are now live. Quoting is honestly labelled
  `Pending · Phase 7` on all three pages.
- **Decision applied**: D-05 partially resolved (Phase 5 scope only) - the
  seller sees only the customer's **public ID** when assigned a requirement,
  never their business name, GST, address or contact details; the customer
  stays anonymous to the seller until an order is confirmed. Whether/when
  business name is revealed after order confirmation (Phase 8) remains open,
  along with the required-by-law delivery/billing/tax exception list.
- **Verified end-to-end** against the real stack (curl, not mocks): a
  customer submitted a requirement (`RFQ-2026-00001`, category Polypropylene,
  500 kg); the admin listed eligible sellers (correctly matched the dev
  seller's approved, active PP H030SG listing by category), assigned that
  seller, and confirmed the requirement moved to `assigned`; logged in as the
  seller and confirmed the assignment response showed only
  `customer_public_id: "CU00001"` - the customer's organisation name was
  verified absent from that response - then accepted the assignment and
  confirmed the requirement moved to `accepted`.
- **Out of scope for Phase 5** (unchanged): quotations and admin review of
  quotes (Phase 7); Booking Mode B / customer-selected seller (Phase 6);
  orders and payment (Phase 8-9).

## Phase 6 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **Backend**: `Requirement` gained `booking_mode` (`mode_a`/`mode_b`,
  default `mode_a`). `requirements/mine/` (POST) accepts an optional
  `seller_profile` field - when given, `submit_requirement()` calls the
  *exact same* `assign_sellers()` service Mode A's admin uses, inside the
  same `transaction.atomic` block as the requirement creation (CLAUDE.md:
  "same services, no duplicated logic" for booking modes); an ineligible
  seller rolls the whole submission back, leaving no stray requirement.
  `category` may now be omitted when `grade` is given - the serializer
  derives it, needed because the Mode B flow only has a listing's grade.
  `apps.assignments.selectors` was refactored so the admin's
  eligible-sellers picker and a new single-candidate
  `seller_matches_requirement()` check share one base queryset;
  `assign_sellers()` now enforces this for every caller, strengthening
  Mode A's existing admin-assignment validation too, not just enabling
  Mode B. "Seller discovery/comparison" reuses the Phase 4 catalog browse
  endpoint rather than a separate seller-directory endpoint;
  `ListingBrowseSerializer` gained `seller_profile_id` so the frontend can
  target a specific seller's listing.
- **Frontend**: `MaterialsSellersPage` gained a "Request this seller" action
  per listing, reusing the same `useSubmitRequirementMutation()` already
  built for Mode A - no new RTK Query endpoint needed. `MyRfqsPage` and
  `RfqAssignmentPage` show a "Direct request" badge on Mode B requirements
  so the admin can monitor them (admin may still escalate/cancel/reassign).
- **Verified end-to-end** against the real stack (curl, not mocks - run on a
  verification-only port, 8099, since an unrelated local Docker container
  was already bound to 8000): a customer submitted a requirement directly
  to an eligible seller - it was immediately `assigned`, with a `pending`
  assignment and `booking_mode: "mode_b"`; submitting to a seller with no
  matching listing returned 400 (`"This seller has no approved, active
  listing matching the requirement."`) and left **zero** stray requirement
  rows for that customer (confirmed by direct count); logging in as the
  Mode B seller confirmed the assignment response still showed only
  `customer_public_id` (`CU00006`), never the customer's organisation name -
  D-05 holds for Mode B exactly as it does for Mode A. All synthetic
  verification data (users, orgs, listings, the test requirement) was
  deleted afterward.
- **Out of scope for Phase 6** (unchanged): quotations and admin review of
  quotes (Phase 7); ratings-based seller comparison (reviews are Phase 12,
  not built yet - comparison today is limited to the Phase 4 browse
  filters); orders and payment (Phase 8-9).

## Phase 7 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **Decisions applied**: **D-06** - public ID only: the customer sees each
  quotation labelled by the seller's public ID (`SLxxxx`), never the
  seller's organisation name; the admin sees full seller identity. **D-08** -
  a fixed 7-day validity from the moment a quotation is shared, auto-expired
  by an hourly Celery Beat job.
- **Backend**: new `apps.quotations` app - `Quotation` (one row per
  `RequirementAssignment`; `submitted -> revision_requested -> submitted`
  (versioned, same row) `-> shared -> approved`/`rejected`/`expired`;
  append-only `QuotationStatusHistory`; year-scoped public ID
  `QT-YYYY-xxxxx`). `quotations/mine/` + `.../assignments/{id}/submit/`
  (seller submit/resubmit, own accepted assignment only),
  `quotations/admin/` + `.../request-revision|share/` (Super Admin - sharing
  sets `shared_at`/`expires_at`), `quotations/customer/` +
  `.../approve|reject/` (customer - only ever sees `shared` status or
  later; earlier statuses stay internal to the seller/admin workflow).
  Approving an expired-but-not-yet-swept quotation is rejected with a clear
  error without mutating its state - the `shared -> expired` transition
  belongs solely to the Celery Beat job, so an approve attempt never performs
  it mid-rollback. Added `apps.organizations.selectors.owner_public_id()` -
  the organisation's owner's public ID, the only identity ever shown to the
  other party in a transaction (D-05/D-06), reused by the customer-facing
  quotation serializer.
- **Backend**: `apps.quotations.tasks.expire_due_quotations_task` runs
  hourly via `CELERY_BEAT_SCHEDULE`; idempotent (a quotation already
  responded to in the same window is left untouched).
- **Frontend**: seller `SellerQuotesPage` (`/seller/quotations`), admin
  `QuotationReviewPage` (`/admin/quotations`), customer `QuotationsPage`
  (`/customer/quotations`); `Pending · Phase 7` nav items for all three
  portals are now live. Order creation on customer approval is honestly
  labelled `Pending · Phase 8`.
- **Verified end-to-end** against the real stack (curl, not mocks, on a
  verification-only port, 8099): seller submitted a quote (`QT-2026-00001`);
  admin requested a revision; seller resubmitted (version 1 -> 2, same
  quotation row/public ID); admin shared it - confirmed `expires_at` was
  exactly 7 days after `shared_at` (2026-12-10 vs 2026-12-03); logged in as
  the customer and confirmed the response showed only `seller_public_id`
  (`SL0009`) - the seller's organisation name was verified absent - then
  approved it; ran the Celery Beat task directly and confirmed it left the
  already-approved quotation untouched (only `shared` quotations past
  validity are swept). All synthetic verification data (users, orgs,
  listings, the requirement, the quotation) was deleted afterward.
- **Out of scope for Phase 7** (unchanged): order creation on approval,
  inventory reservation (Phase 8); payments, invoices, commission (Phase 9).

## Phase 8 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **Decisions applied**: **D-07** - an order is cancellable (by the customer or
  Super Admin) at any status Phase 8 has (`confirmed`, `payment_pending`,
  `payment_failed`, `processing`); the point at which only an admin may
  cancel is "dispatch", introduced in a later fulfilment phase - no refund
  automation yet (Razorpay is Phase 9). **D-09** - an order stays
  `payment_pending` until payment is confirmed manually by Super Admin
  before moving to `processing`. **D-05, fully resolved** - once an order is
  confirmed, the customer and seller each see the other's organisation
  **name** (needed for delivery/invoicing), but phone, email, address and
  every other contact detail stay permanently hidden and admin-mediated.
- **Retrofit to Phase 7** (needed so Phase 8 can reserve inventory
  unambiguously): `Quotation` gained a required `listing` FK to the seller's
  exact `SellerListing`, validated at submission time against the assigned
  seller and the requirement's grade/category. Two hand-written migrations
  (table was empty, so no backfill/default logic was needed) plus a plain
  `makemigrations orders` for the new app; `makemigrations --check` is
  clean.
- **Backend**: new `apps.orders` app - `OrderStatus` (`confirmed ->
  payment_pending -> processing`, with `payment_failed`/`payment_pending`
  retry, and `cancelled` from any of those); `Order` (one row per
  `Quotation`, `OneToOneField` doubling as the idempotency anchor;
  year-scoped public ID `ORD-YYYY-xxxxx`); append-only
  `OrderStatusHistory`. `apps.inventory.services` gained row-locked
  `reserve_inventory()`/`release_inventory()` (new `RESERVE`/`RELEASE`
  transaction types) following the existing `adjust_inventory()` locking
  pattern. `apps.quotations.services.approve_quotation()` now calls
  `apps.orders.services.confirm_order_from_quotation()` via a deferred
  import in the same transaction as the approval - calling it twice (e.g. a
  retried request) returns the same `Order` without reserving inventory
  twice, since the second call finds the existing row via the
  `quotation` OneToOne lookup before doing anything else.
  `orders/mine/` + `.../cancel/` (customer, own orders only),
  `orders/seller/` (seller, own orders only, read-only in this phase),
  `orders/admin/` + `.../cancel|confirm-payment|fail-payment|retry-payment/`
  (Super Admin). Three serializers (customer/seller/admin) enforce D-05:
  only the admin serializer exposes both parties' public IDs and full
  identity; customer/seller each get only the other's organisation name.
- **Frontend**: customer `MyOrdersPage` (`/customer/orders` - lists own
  orders, shows the seller's organisation name per D-05, cancel action while
  cancellable), seller `SellerOrdersPage` (`/seller/orders` - read-only this
  phase, shows the customer's organisation name per D-05), admin `OrdersPage`
  (`/admin/orders` - status filter, cancel, confirm/fail/retry payment,
  shows both parties' full identity). `Pending · Phase 8` nav items for all
  three portals are now live. Retrofitted `SellerQuotesPage`'s quote
  submission form with a required listing picker (`useGetMyListingsQuery`,
  filtered to approved/active) - the backend's `listing` field on
  `SubmitQuotationRequest` was added as part of this phase's retrofit but the
  frontend had not yet been updated to send it; fixed before it could break
  the real submit flow. `SubmitQuotationRequest`/`SellerQuotation`/
  `AdminQuotation` types gained `listing`; `CustomerOrder`/`SellerOrder`/
  `AdminOrder` types and matching RTK Query endpoints/mutations added.
- **Verified end-to-end** against the real stack (`manage.py shell`, not
  mocks): submitted and approved a quotation, confirming an `Order`
  (`ORD-2026-00001`) was created atomically with inventory reservation
  (500 kg moved from available to reserved, matching the quotation
  quantity); called `confirm_order_from_quotation()` again directly and
  confirmed it returned the exact same order with **no** second
  reservation (idempotency verified, not just asserted); exercised
  `payment_pending -> payment_failed -> payment_pending -> processing`;
  cancelled a `processing` order and confirmed all 1000 kg of stock
  returned to `available` with none left `reserved`; confirmed the
  customer-facing serializer shows the seller's organisation name with no
  `email`/`phone` keys present, and the seller-facing serializer shows the
  customer's organisation name with the same absence - D-05 holds. All
  synthetic verification data (prefixed `Phase8`/`phase8`) was created via
  `manage.py shell`, not through a committed script, and was intended to be
  deleted the same way; the delete command was blocked by this
  environment's own safety classifier (bulk-delete), so it was left in the
  local dev database - it is harmless and clearly namespaced.
- **Out of scope for Phase 8** (unchanged): automated payment
  collection/settlement, invoices, commission (Phase 9 - Razorpay);
  dispatch/fulfilment tracking and the "cancellable only until dispatch"
  boundary that implies (a later phase).

## Phase 9 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **Decisions applied** (D-01 through D-04, see `requirements/open-business-decisions.md`):
  **D-01** - the platform acts as marketplace-as-agent and issues **one invoice per order**
  to the customer, referencing the seller by organisation name (per D-05); sellers do not
  issue their own invoices through the platform. **D-02** (placeholder - **no tax advisor
  was consulted**) - a single flat, Super Admin-configurable GST percentage is applied to
  every order's invoice; no HSN-specific rates, no TCS/TDS, no place-of-supply logic; must
  be revisited with real tax advice before reliance on it for filings. **D-03** - the
  platform collects payment from the customer via Razorpay; a seller's payout is marked
  paid **manually** by Super Admin later (no automated payout/escrow integration, per the
  existing scope boundary). **D-04** - a single Super Admin-configurable commission
  percentage applies to every order, charged at the moment payment is confirmed.
- **Backend**: new `apps.payments` app - `Payment` (one per `Order`, `OneToOneField` doubling
  as the idempotency anchor, same pattern as `Order` itself), `Invoice` (one per `Order`,
  year-scoped public ID `INV-YYYY-xxxxx`, PDF stored via the existing private, non-web-served
  storage used for KYC in Phase 3), `SellerPayout` (one per `Order`, manual mark-paid only).
  GST/commission rates reuse the existing, previously-unused generic
  `apps.core.models.PlatformSetting` key/value store (cache-backed, 60 s TTL) rather than a
  new dedicated settings model - `gst_percent`/`commission_percent` keys, Super
  Admin-editable, default 18.00 / 5.00. Razorpay is gated by the existing
  `FEATURE_FLAGS['RAZORPAY']` (default `False`): with it off (this environment has no real
  credentials), `create_payment_order()` issues a clearly-labelled local stub order id
  (`order_dev_<order public id>`) and `confirm_payment()` accepts the payment without
  signature verification, explicitly commented as never a verified payment in that mode -
  the real-credentials code path (signature verification via the `razorpay` SDK) is written
  and ready but **not exercised locally**. `confirm_payment()` snapshots the then-current
  GST/commission rates onto the `Payment` row, transitions the order to `processing` (via
  `apps.orders.services.mark_payment_confirmed()`, a deferred cross-app import), generates
  the `Invoice` PDF (ReportLab, first real use of this already-declared dependency, labelled
  "DEVELOPMENT PLACEHOLDER - NOT LEGALLY VALID"), and queues a `SellerPayout` for the net
  amount (total minus commission) - all idempotent on repeat calls. Endpoints:
  `payments/mine/orders/{id}/create|confirm/`, `payments/mine/orders/{id}/invoice/`
  (customer, own orders only), `payments/admin/` (list), `payments/admin/orders/{id}/invoice/`,
  `payments/admin/orders/{id}/fail/`, `payments/admin/payouts/` + `.../mark-paid/`,
  `payments/admin/settings/` (GET/PUT) - all Super Admin. Added the `razorpay` PyPI package
  (`uv pip compile --generate-hashes`; only its real transitive deps - `requests`, `certifi`,
  `idna`, `urllib3` - were pulled in, verified via `git diff`).
- **Frontend**: customer `PaymentsPage` (`/customer/payments-invoices` - lists orders awaiting
  or past payment; "Pay now (dev checkout)" drives the dev-stub create+confirm flow in one
  click since no real Razorpay Checkout widget is configured; paid orders show an invoice
  download link). Admin `PaymentsPage` (`/admin/payments-commission` - payments list with the
  full GST/commission breakdown and an invoice download link, seller payout queue with a
  mark-paid action and note field, and a GST%/commission% settings form). Both portals'
  `Pending · Phase 9` nav items ("Payments & invoices" / "Payments & commission") are now
  live. Invoice downloads use a plain `<a href>` to the API (same pattern as Phase 3's KYC
  document downloads) rather than RTK Query, since the response is a binary file stream.
- **Out of scope for Phase 9** (unchanged): automated payouts/escrow, courier/ERP
  integrations, real tax-advisor-reviewed GST logic, a real Razorpay Checkout widget
  (requires real credentials this environment does not have).

## Phase 10 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **No open business decision blocked this phase** (per the roadmap). D-07's "cancellable
  until dispatch" rule now has a real boundary: `Order.is_cancellable` still covers only
  `confirmed`/`payment_pending`/`payment_failed`/`processing` - `dispatched` and every
  status after it are not cancellable, verified by an API test. D-05: no delivery address
  is modelled anywhere in this phase (the legal delivery-exception list in D-05 is still a
  separate open item) - only shipment status, carrier name and tracking reference are
  tracked, both free text, never an address or either party's contact details.
- **Backend**: `Order.status` gained five new values (`dispatched -> in_transit ->
  delivered -> completed`, with `delivery_failed` branching back to `dispatched` on
  redispatch), matching the state diagram in `business-workflow.md`; `apps.orders.services`
  gained matching transition functions (`mark_dispatched`, `mark_in_transit`,
  `mark_delivered`, `mark_delivery_failed`, `mark_redispatched`, `mark_completed`), each
  guarding its own precondition and writing to the existing `OrderStatusHistory`. New
  `apps.logistics` app: `Shipment` (one row per dispatch attempt - a `ForeignKey` to
  `Order`, not a `OneToOneField`, because a failed delivery is redispatched as a **new**
  row rather than mutating the old one, keeping the full attempt history) and
  `DeliveryRecord` (append-only tracking log per shipment, mirroring the
  `OrderStatusHistory` pattern). `apps.logistics.services` calls into
  `apps.orders.services` via the same deferred-import cross-app pattern used since Phase
  8/9. No courier/ERP integration exists or is planned without further approval
  (CLAUDE.md scope boundary) - `carrier_name`/`tracking_reference` are free-text fields
  entered by whoever dispatches, never fed by a real carrier API. Endpoints:
  `logistics/mine/orders/{id}/shipments|confirm-receipt/` (customer, own orders, read +
  confirm receipt only), `logistics/seller/orders/{id}/shipments|dispatch|
  mark-in-transit|mark-delivered|mark-delivery-failed|redispatch/` (seller, own orders -
  the seller fulfils their own order end to end), `logistics/admin/` +
  `.../orders/{id}/shipments|dispatch|mark-in-transit|mark-delivered|
  mark-delivery-failed|redispatch|complete/` (Super Admin - monitors every order and can
  override any seller action, consistent with Super Admin controlling the whole flow).
  One serializer (`ShipmentSerializer`/`AdminShipmentSerializer` for the admin's extra
  org-name fields) is enough here, unlike Order/Payment's three-serializer split, because
  the `Shipment` model itself holds no identity or contact data to leak.
- **Frontend**: extended the existing order pages rather than adding new ones (dispatch/
  tracking is part of the order lifecycle, not a separate concern) - seller `OrdersPage`
  gained dispatch (carrier/tracking inputs), mark in-transit/delivered, mark delivery
  failed (with reason), and redispatch actions per order; customer `MyOrdersPage` gained
  read-only shipment tracking (carrier/tracking reference) and a "Confirm receipt" action
  once `delivered`; admin `OrdersPage` gained shipment history display and a "Mark
  completed" override action, plus the five new statuses in its status filter.
  `OrderStatus` and its `STATUS_LABELS` records were extended across all three pages (and
  the Phase 9 customer `PaymentsPage`, which also types against `OrderStatus`).
- **Out of scope for Phase 10** (unchanged): real courier/ERP integration, reviews/
  disputes once delivered (Phase 12), the still-open D-05 delivery-address exception list.

## Phase 11 detail (2026-12-03, run on macOS + Homebrew PostgreSQL/Redis)
- **D-16 resolved** via explicit user decision before any code was written: (1) email
  provider - dev-only console/Mailpit backend for now, built provider-agnostically
  (a Celery task calling `django.core.mail.send_mail`) so a real provider (SES, SendGrid,
  etc.) can be plugged in later purely via settings, with no code change; (2) SMS/
  WhatsApp - in-app + email only for this phase, real channels stay behind the existing
  `FEATURE_WHATSAPP` flag (off) until a provider and budget are approved; (3) notification
  scope - key status changes only (the main state-machine transitions already built in
  Phases 5-10), not every audit-logged action.
- **Backend**: new `apps.notifications` app. `Notification` model (recipient `User`,
  `notif_type`, `title`/`body`/`link`, `is_read`/`read_at`) - D-05 discipline applies to
  `title`/`body` exactly as to every other audience-facing field: organisation names,
  public IDs and status text only, never a phone/email/other contact detail.
  `services.notify()` creates the in-app row and fires the (dev-only) email task in the
  same call; `mark_read()`/`mark_all_read()` cover the read state. Added
  `apps.organizations.selectors.organization_owner()` (mirrors the existing
  `owner_public_id()` one-owner-per-organisation assumption) to resolve a notification's
  recipient `User` from an `Organization`/`SellerProfile`. Hooked `notify()` into the
  seven "key status change" transitions via the established deferred-cross-app-import
  pattern, each notifying the *other* party to the transition: `assign_sellers()`
  (seller: requirement assigned), `share_quotation()` (customer: quotation shared),
  `confirm_order_from_quotation()` (seller: order confirmed), `mark_payment_failed()`
  (customer: payment failed), `dispatch_order()` (customer: dispatched),
  `mark_shipment_delivered()` (customer: delivered), `complete_order()` (seller:
  completed). Endpoints: `GET notifications/mine/` (paginated, filterable by `is_read`/
  `notif_type`), `GET notifications/mine/unread-count/`, `POST
  notifications/mine/{id}/read/`, `POST notifications/mine/read-all/` - available to any
  signed-in role, since a notification is already scoped to its own recipient at creation
  time; a cross-user `{id}/read/` request 404s (same privacy discipline as every other
  app).
- **Frontend**: a `NotificationBell` component in the shared `PortalLayout` header
  (visible identically across Customer/Seller/Super Admin, since every role receives
  notifications) - unread-count badge (polled every 60s), a dropdown panel listing
  notifications with per-item "mark as read" and a "mark all read" action, and an empty
  state. The customer/seller portals' `pending('Notifications', Bell, 11)` nav
  placeholders were removed (the feature now lives in the header, not a separate nav
  page). RTK Query: 4 new endpoints/hooks (`getMyNotifications`, `getMyUnreadNotification
  Count`, `markNotificationRead`, `markAllNotificationsRead`); new `Notification`/
  `NotificationType` types in `types/api.ts`.
- **Communications half, added 2026-12-04**: new `apps.communications` app closes the
  Phase 11 gap flagged on 2026-12-03 (FR-COM-01's "message history, admin-mediated
  messaging" half; the ERD's `COMMUNICATION_THREAD`/`MESSAGE` entities). `CommunicationThread`
  is one row **per `RequirementAssignment`** - the earliest point a customer and seller are
  linked (Mode A and B alike), spanning RFQ response through quotation and order - created
  lazily on first message. D-05's "customer and seller never communicate directly" is
  enforced structurally, not by a content filter: `Message.audience` controls who besides
  Super Admin may ever read it. A customer- or seller-authored message always gets its own
  side's audience value (`customer`/`seller`), **forced server-side, never accepted from
  that caller** - it reaches the other party only if Super Admin re-posts it with an
  explicit `audience` of `seller`/`customer`/`both`, or keeps it `internal` (visible to
  Super Admin only). This is the entire mediation mechanism. Endpoints: `GET/POST
  communications/mine/assignments/{id}/messages/` (customer, own assignment only - 404 on
  another's), `GET/POST communications/seller/assignments/{id}/messages/` (seller, same
  rule), `GET communications/admin/` (thread list/monitoring), `GET/POST
  communications/admin/assignments/{id}/messages/` (Super Admin sees every message
  regardless of audience and is the only caller who may choose one; relaying is audited as
  `communication.message.relayed`). One `MessageSerializer` serves customer and seller
  alike (never exposes `audience`, which would reveal routing/internal-note detail that
  isn't their business); `AdminMessageSerializer` adds it. Added `assignment_id` to
  `CustomerQuotationSerializer` (a bare UUID, not an identity field, so no new D-05
  exposure) so the customer's own page can address its own thread.
- **Frontend (communications half)**: a reusable `MessageThread` component
  (collapsible list + compose box, with an audience selector shown only for the admin
  role) dropped into the three pages where a customer and seller are already linked:
  seller `CustomerRequestsPage` (assignment available as soon as it exists), customer
  `QuotationsPage` (once a quotation exists for that assignment), and admin
  `QuotationReviewPage` (same). No new pages or routes, consistent with how Phase 10 was
  built. 7 new RTK Query endpoints/hooks; new `Message`/`AdminMessage`/`AdminThread`/
  `MessageAudience` types.
- **Known scope limitation, not a bug**: the customer can only reach a given seller's
  thread once that seller's quotation exists (there is no customer-facing assignment list
  before that point); the seller and Super Admin can reach it from the moment the
  assignment is created. This was a deliberate scope choice to avoid adding a new
  customer-facing assignment endpoint/page for this pass - revisit if customers need to
  message a seller before a quote is submitted.

## Phase 12 detail (2026-12-04, run on macOS + Homebrew PostgreSQL/Redis)
- **D-14 resolved** via explicit user decision (`AskUserQuestion`, all three "Recommended"
  options) before any code was written: (1) review eligibility/visibility - verified only,
  auto-published: a customer may leave one review (rating 1-5 + optional comment) on their
  own `completed` order; it is public immediately on submission (visible on the seller's
  listing/profile), and the Super Admin may later hide (never delete) an inappropriate
  review; (2) complaints/disputes - customer and seller can both raise a complaint on an
  order, admin-mediated resolution only (`open -> in_review -> resolved/rejected` with a
  resolution note, no automated refund/payout action - matches the existing manual-
  settlement-only scope boundary, same as `SellerPayout`); (3) dispute window - a complaint
  may only be raised once the order has reached `delivered` or `completed`.
- **Backend**: two new apps. `apps.reviews` - `Review` is a `OneToOneField` on `Order`
  (the idempotency anchor, same pattern as `Payment`/`Invoice`/`SellerPayout`/
  `CommunicationThread`), `rating` constrained 1-5 at the DB level
  (`CheckConstraint`), `is_hidden`/`hidden_reason` for admin moderation.
  `services.create_review()` rejects a non-`completed` order or a duplicate review
  (`ValidationError`); `hide_review()`/`unhide_review()` are admin-only and audited
  (`REVIEW_HIDDEN`/`REVIEW_UNHIDDEN`). Per-audience serializers (D-05): the customer's own
  view, the seller's view (`order_public_id` only, never the customer's identity), and the
  admin's view (adds both organisation names, `is_hidden`, `hidden_reason`). Endpoints:
  `GET/POST reviews/mine/orders/{id}/`, `GET reviews/seller/`, `GET reviews/admin/`
  (filterable by `is_hidden`), `POST reviews/admin/{id}/hide|unhide/`.
  `apps.complaints` - `Complaint` has a year-scoped `public_id` (`CMP-YYYY-xxxxx`, via the
  existing `next_year_scoped_public_id` helper), `raised_by`/`raised_by_role`
  (customer/seller), and a `status` state machine (`open -> in_review -> resolved/
  rejected`) with `resolution_note`/`resolved_by`/`resolved_at` set on a terminal
  transition. `services.raise_complaint()` rejects an order not yet `delivered` or
  `completed`; `mark_in_review()`/`resolve_complaint()`/`reject_complaint()` are admin-only,
  reject an already-resolved/rejected complaint, and are each audited
  (`COMPLAINT_MARKED_IN_REVIEW`/`COMPLAINT_RESOLVED`/`COMPLAINT_REJECTED`). Endpoints
  mirror the reviews app's three-audience shape: `mine/` and `mine/orders/{id}/raise/`
  (customer), `seller/` and `seller/orders/{id}/raise/` (seller, ownership-scoped via the
  existing `orders_for_customer`/`orders_for_seller` selectors - cross-tenant access 404s),
  `admin/` (filterable by `status`) plus `admin/{id}/mark-in-review|resolve|reject/`.
- **Frontend**: customer `SupportReviewsPage` (`/customer/support-reviews`, fills the
  pre-provisioned nav slot) - lists the customer's own complaints, lists delivered/
  completed orders with a star-rating review form (completed orders) and a "raise a
  complaint" action (delivered or completed orders). Admin `ComplaintsDisputesPage`
  (`/admin/complaints-disputes`, same pre-provisioned slot) - complaint list with
  mark-in-review/resolve/reject actions (resolve/reject require a resolution note), and a
  review-moderation list with hide (reason required)/unhide. The seller portal had no
  pre-provisioned Phase 12 nav slot, so `SellerOrdersPage` was extended in place (no new
  route, consistent with how Phase 10 was built): a delivered/completed order now shows
  any review received (via `GET reviews/seller/`, matched by `order_public_id`) and a
  "raise a complaint" action. 14 new RTK Query endpoints/hooks; new `Review`/
  `SellerReview`/`AdminReview`/`Complaint`/`AdminComplaint`/`ComplaintStatus`/
  `ComplaintRaisedBy` types. Both pre-provisioned `pending(..., 12)` nav items flipped to
  `available(...)`.

## Phase 13 detail (2026-12-04, run on macOS + Homebrew PostgreSQL/Redis)
- **Rules-based matching scope clarified** via `AskUserQuestion` before any code was
  written (no roadmap decision blocked this phase, but the roadmap's wording was vague
  enough to risk inventing scope): "suggestion only, admin final call" - the existing
  Phase 5/6 eligible-seller selector (`apps.assignments.selectors.
  eligible_sellers_for_requirement`) is surfaced to the admin's assignment picker with a
  simple rules-based signal (category/grade match, already existed; stock sufficiency,
  added this phase), sorted sufficient-stock-first. **No auto-assignment was built** - the
  admin still chooses and clicks "Assign selected seller(s)" exactly as before; nothing
  here assigns anyone automatically.
- **Backend - rules-based matching**: `eligible_sellers_for_requirement` now returns a
  Python `list` (not a `QuerySet`) with each seller annotated `available_kg` (total stock
  across that seller's listings matching the requirement's category/grade) and
  `meets_quantity` (whether that stock covers the requirement), computed in Python rather
  than a DB `Sum` - the existing matching-listings filter already fans a seller out across
  multiple joined rows, so an ORM aggregate there would double-count; the eligible-seller
  list is always small (approved sellers with a matching listing), so this costs nothing.
  Sorted sufficient-stock-first, then by available stock descending.
  `EligibleSellerSerializer` gained both fields.
- **Backend - KPI dashboards and CSV exports (FR-ADM-01)**: new `apps.analytics` app, no
  new models - everything is derived read-only from existing data.
  `kpis_for_orders(orders)` (shared by both audiences) returns `total_orders`,
  `total_revenue` (paid, non-cancelled orders only - a dev-stage approximation, same
  honesty standard as D-02's GST placeholder, not a reconciled accounting figure),
  `orders_by_status`, and `monthly_revenue` (last 6 months, grouped by the month payment
  was confirmed). `admin_platform_kpis()` adds `active_sellers_count` and
  `pending_rfqs_count` (admin only). CSV export (`apps.analytics.services`) streams a
  `text/csv` response via Python's `csv` module - D-05 discipline applies exactly as to
  every other export/report: the admin's export includes both organisation names (an
  admin already sees both, per every other admin serializer), the seller's export
  includes the customer's organisation name only, never a phone/email/other contact
  detail. Endpoints: `GET analytics/admin/kpis/`, `GET
  analytics/admin/reports/orders/export/`, `GET analytics/seller/kpis/`, `GET
  analytics/seller/reports/orders/export/` (seller-scoped via the existing
  `orders_for_seller` selector).
- **Backend - audit log viewer (FR-ADM-02)**: the `AuditLog` model and `record_audit()`
  have existed since Phase 1 with no admin-facing read endpoint until now.
  `apps.audit` gained `AdminAuditLogListView` (filterable by `action`/`target_type`,
  paginated, Super Admin only) and `AuditLogSerializer` (exposes `actor_public_id` only -
  never the raw `actor` user object, per D-05 and the model's own docstring).
- **Backend - generic platform settings (FR-ADM-03)**: the `PlatformSetting` model has
  existed since Phase 1; GST/commission (D-02/D-04) already had their own typed
  admin endpoint in `apps.payments`. Added a **generic** upsert-by-key endpoint in
  `apps.core` (`GET admin/settings/` list, `PUT admin/settings/{key}/` create-or-update)
  for any other configurable value, so a future setting never needs a code change -
  deliberately kept separate from the GST/commission form rather than merging them, to
  avoid editing typed payment-calculation fields through a raw-JSON form. Audited as the
  existing `AuditAction.PLATFORM_SETTINGS_UPDATED`. Never stores secrets (existing model
  rule, unchanged).
- **Frontend**: admin `AnalyticsPage` (`/admin/analytics`) - stat tiles (total orders,
  revenue, active sellers, pending RFQs), a single-series revenue-trend line chart and a
  single-series orders-by-status bar chart (Recharts, newly installed - deferred since
  Phase 1 specifically to avoid a dead dependency before this phase), plus a CSV export
  link. Seller `SalesReportsPage` (`/seller/sales-reports`) - the same shape, scoped to
  the seller's own orders. Admin `AuditLogsPage` (`/admin/audit-logs`) - a filterable
  `DataTable` of audit entries. Admin `PlatformSettingsPage` (`/admin/platform-settings`)
  - lists/edits generic settings and can add a new one; a note points to the Payments &
  commission page for GST/commission specifically. `RfqAssignmentPage`'s eligible-seller
  picker now shows each candidate's available stock and a "sufficient" badge, sorted by
  the backend. Four pre-provisioned nav items flipped from `pending(..., 13)` to
  `available(...)`: admin "Analytics", "Audit logs", "Platform settings", and seller
  "Sales reports". **"Roles & permissions" stays pending** - deliberately not built, since
  D-12 still has only a single `super_admin` role and a second one is not yet needed. 7
  new RTK Query endpoints/hooks; new `AdminKpis`/`OrderKpis`/`MonthlyRevenuePoint`/
  `AuditLogEntry`/`PlatformSetting` types; `EligibleSeller` gained `available_kg`/
  `meets_quantity`.

## Phase 14 detail (2026-12-04, run on macOS + Homebrew PostgreSQL/Redis)
- **D-18 resolved** via `AskUserQuestion` before the backup-restore drill: **RPO 24h / RTO
  4h** - see `docs/requirements/open-business-decisions.md`.
- **Scope resolved** via `AskUserQuestion`: Phase 14's roadmap line calls for an
  independent penetration test and Linux-based load testing, neither of which can be
  genuinely performed by the same agent that built the system, inside a single sandboxed
  macOS environment with no Docker/Gunicorn-on-Linux available. The user's explicit
  decision: do everything else the roadmap calls for in this environment, and mark those
  two items **NOT RUN** rather than silently skip or falsely claim them - per CLAUDE.md's
  explicit instruction never to claim a security audit has passed.
- **Security/privacy/authorization re-audit** (no code changes required - a confirmation
  pass, not a new control): `pip-audit` (0 known vulnerabilities), `bandit -r apps config`
  (0 issues, 10,924 lines), `npm audit` (0 vulnerabilities), `pytest tests/test_platform.py`
  (34 passed). Grepped every `apps/*/serializers.py` for `fields = "__all__"` (none - every
  serializer still uses an explicit allow-list). Grepped every `apps/*/views.py` for a
  missing `permission_classes` (only `apps.organizations.views.OrganizationViewSet`,
  confirmed intentionally safe: it relies on the global `IsAuthenticated` default and is
  already covered by an anonymous-401 test; its `profile` action separately scopes by
  `get_queryset()` org-membership and owner/admin-only edit checks). Swept every serializer
  for `phone`/`email`/`bank_account`/`ifsc`/`pan_number`/`gst_number`/`kyc`: the only
  matches outside `apps.accounts` (self-only, already audience-correct) are
  `OrganizationProfileSerializer` (GST/PAN/contact - reachable only via the caller's own
  organisation membership or Super Admin, confirmed never reachable by a counter-party) and
  the seller `KycDocument` serializers (seller's-own or Super-Admin-only, document bytes
  streamed only through the existing audited admin download view). No leak found. Full
  findings recorded in `docs/security/security-checklist.md`'s new "Phase 14
  re-verification" section.
- **Backup-restore drill** (against the new D-18 target), run on the local dev database
  (`plastic_b2b`, synthetic seed data, 14 organisations - this exercises the dump/restore
  mechanism itself, not production-scale timing): baseline row count captured; `pg_dump -Fc`
  took **1s** (188 KB); a marker row inserted post-dump to prove point-in-time correctness;
  restore into a throwaway database via `pg_restore` took **0s**; verified row count matches
  baseline and the post-dump marker row is correctly absent from the restore. Both steps
  combined are well inside the 4-hour RTO target, but this **does not represent production
  scale** (real data volume, S3 transfer, cold instance boot, migrations) - a second drill at
  production scale is deferred to Phase 15. The checksum step, media/KYC restore path, and
  full disaster-recovery sequence were **not exercised** this pass. Documented in
  `docs/deployment/backup-and-restore.md` §2 and §6.
- **Playwright E2E expanded**: two new smoke tests added - seller denied both the admin and
  customer portals (cross-portal RBAC), and admin reaching the admin shell plus the new
  Phase 13 analytics page. 5 -> **7 passed**.
- **UI/UX and accessibility pass**: reviewed the four Phase 13 pages
  (`AnalyticsPage`/`AuditLogsPage`/`PlatformSettingsPage`/`SalesReportsPage`) for
  labels/roles/focus/loading-state conventions - all filter inputs carry `aria-label`, the
  JSON value editor is `<Label htmlFor>`-linked, loading states are `aria-busy`, and the CSV
  export control is an icon+text link, consistent with the rest of the app. No findings; no
  changes required.
- **Independent penetration test**: ❌ **NOT RUN** - requires an independent third party by
  definition; cannot be performed by the agent that built the system. Required before
  go-live (Phase 14-15), per the existing security checklist entry.
- **Linux/Gunicorn load testing**: ❌ **NOT RUN** - this macOS sandbox has no
  Docker/Gunicorn-on-Linux available; the Locust scenario in `backend/locust/` remains
  drafted but never executed. Must run during Phase 15 provisioning, before go-live.

## Phase 15 detail (2026-12-04, prep-only - no AWS calls)
- **Scope resolved via `AskUserQuestion`**: Phase 15's actual deliverable (AWS
  provisioning, deployment, a live system, real UAT) needs D-17 (AWS account/region/
  domain/budget), D-19 (licence/ownership) and D-20 (GitHub org vs personal) decided,
  and CLAUDE.md keeps production deployment disabled (`PRODUCTION_DEPLOY_ENABLED` unset)
  without explicit client approval. Chosen scope: **prep only** - finish everything that
  does not touch a real AWS account, and mark the rest **BLOCKED**, not silently skipped
  or falsely claimed done.
- Re-confirmed the Phase 1-drafted AWS infrastructure is still valid: `cfn-lint` on both
  `infrastructure/aws/ec2-stack.yml` and `infrastructure/aws/github-oidc-deploy-role.yml`
  - no findings. `.github/workflows/deploy.yml`'s `PRODUCTION_DEPLOY_ENABLED` gate,
  Trivy CRITICAL-CVE scan step, and SSM-based (no-SSH) deployment mechanism reviewed and
  unchanged.
- **New**: `docs/testing/uat-plan.md` - full UAT scenario checklist across customer/
  seller/admin portals, tester-role assignment, defect severity levels and exit criteria.
  **Not executed** - requires a deployed environment and real testers, neither of which
  exist.
- **New**: `docs/deployment/release-checklist.md` - the ordered go-live sequence:
  pre-requisites (including the still-open D-17/D-19/D-20/D-21 and the still-NOT-RUN pen
  test/load test as hard blockers), provisioning, first deployment, post-deploy
  verification, a rollback-readiness test, handover. **Not executed.**
- **New**: `docs/handover.md` - a handover template (repo/infra access, secrets handling,
  known limitations to carry forward, support model, sign-off table). Deliberately left
  as `TBD` placeholders throughout, since no handover has actually happened - filling
  these in now would be inventing facts that are the client's to supply.
- **No AWS resource was created, no AWS CLI/console command was run, and no deployment
  was attempted.** `PRODUCTION_DEPLOY_ENABLED` remains unset.

## PolyNexus marketplace UI (2026-12-05, Windows, embedded PostgreSQL 16, no Docker)
Client request: Flipkart-style buyer storefront + seller platform + admin panel, following
`PolyNexus-Wireframe (1).html`. Client decisions: everything browsable publicly (D-13 revised),
brand **PolyNexus**, demo data seeded.

| Item | Status | Evidence |
|---|---|---|
| Public storefront API (`apps/storefront`) | DONE | 26 tests in `tests/test_storefront.py` (anonymous, read-only/405, 404, filters, facets, privacy leak check, hidden reviews, Mode B via `listing`) |
| Mode B via offer ID (`listing`) | DONE | requirement serializer + tests (wrong seller / wrong grade rejected) |
| Demo data (`seed_demo_marketplace`, dev-only) | DONE | ran locally; refuses outside `ENVIRONMENT=development` + DEBUG |
| Storefront pages (Home, catalog, grade detail, Post Requirement) | DONE | Vitest `tests/storefront.test.tsx` |
| Role-tab login, themed portal layouts | DONE | Vitest auth/routing tests |
| Buyer / Seller / Admin dashboards on real APIs | DONE | Vitest routing tests (data, empty, error+retry, loading) |
| Backend suite | DONE | **381 passed**, coverage 88.35%; ruff check + format clean; bandit no issues |
| Frontend | PARTIAL | typecheck + ESLint clean, build OK; Vitest **104 passed, 2 failed** - the same 2 (`quotations` "shares a submitted quotation", `analytics` "KPI tiles") also fail on unchanged `HEAD` on this machine (5 s timeouts under load), i.e. pre-existing, not regressions |
| Playwright E2E | DONE | smoke specs updated for the storefront at `/` and new dashboards, plus a public-browse test: **8 passed** |

Follow-ups: admin-uploadable product photos (photos are illustrative, picked from the
material name); TDS/SDS download for signed-in buyers; requirement fields from the wireframe
that have no backend yet (required-by date, purchase frequency, attachment) were deliberately
omitted rather than faked.

## Local setup check (2026-12-07, fresh clone of `develop`, Windows, no Docker)
README steps did not work as written (`.env` was never loaded; demo seeding needed Redis). After
the fix: migrate, both seed commands, frontend build, storefront API and all three logins
verified on the fresh clone. The Docker Compose path is **NOT RUN** (no Docker on this machine).

## Test and quality results (last run 2026-12-04)
- Backend: pytest **355 passed / 0 failed / 0 skipped** (~22 s on this machine) - unchanged
  count from Phase 13 (Phase 14 was a verification/documentation pass, no backend code
  changed); coverage **92.02 %** (gate 85 %); Ruff lint + format clean; `makemigrations
  --check --dry-run` clean. `manage.py check --deploy` against production settings requires
  real secrets not present in this dev environment (`DJANGO_SECRET_KEY` etc.) - unchanged
  limitation from earlier phases.
- Frontend: Vitest **92 passed**; TypeScript clean; ESLint clean; Prettier clean;
  production build OK (`tsc --noEmit && vite build`) - unchanged count from Phase 13 (no
  new unit-tested component this phase).
- Playwright e2e smoke: **7 passed** (5 prior + 2 new this phase - cross-portal RBAC and the
  admin analytics page); Phase 8 backend was verified separately against the real backend
  via `manage.py shell`, see above.
- Note: on this machine, running backend tests requires `DJANGO_SETTINGS_MODULE=config.settings.testing`
  explicitly - the repo's `.env` sets `development`, and pytest-django prefers an already-exported
  env var over its own ini default. Document this for anyone who sources `.env` before `pytest`.
- Performance baseline: **NOT RUN** (needs Linux/Gunicorn; Locust scenario is in `backend/locust/`; see Phase 14 detail above).
- Independent penetration test: **NOT RUN** (see Phase 14 detail above).

## Versions (pinned)
Python 3.13.15 · Django 5.2.19 · DRF 3.18.3 · simplejwt (see lock) · Celery 5.7.0 · redis-py 8.2.0 · psycopg 3.3.9 · gunicorn 27.0.1 · drf-spectacular 0.30.0 · Pillow 13.0.0 · ReportLab 5.1.3 · pytest 9.2.0 · Ruff 0.17.6 · Locust 2.48.0 · Node 24.19.0 · React 19.3.1 · TypeScript 6.0.3 · Vite 8.4.1 · Tailwind 4.3.5 · Redux Toolkit 2.16.0 · RTK Query (bundled) · React Router 7.18.7 · RHF 7.92.0 · Zod 4.6.7 · TanStack Table 8.21.3 · Vitest 5.1.2 · Playwright 1.65.2 · ESLint 10.16.0 · PostgreSQL image 16-alpine · Redis image 7-alpine · Nginx mainline-alpine (1.31.10-r1; switched from 1.28-alpine 2026-12-04 at explicit user request to resolve an unfixable-from-stable-branch CVE - see security checklist). Exact hashes: `backend/requirements/*.txt`, `frontend/package-lock.json`.

## Blockers
1. ~~**GitHub**: `gh` not installed / not authenticated~~ **RESOLVED 2026-12-04**: `gh` is now installed and authenticated (`gh auth status` confirms a logged-in account); the repo has a remote (`origin`, `abhiroy00/plastic-b2b-marketplace`) and `main` is up to date through this commit. **D-20 (org vs personal account) is still open** - the repo currently lives under a personal account, pending that decision.
2. ~~**Docker**: ... unverified until CI or a clean Docker run~~ **RESOLVED 2026-12-04**: Docker Desktop's daemon is not running in this local session (socket unreachable), so a local `docker compose --profile full` run still hasn't happened here - but **GitHub Actions CI has actually been running on every push since at least Phase 10**, on real Ubuntu runners with real Docker, and its "Infrastructure" job (`gh run list`/`gh run view`) already executes exactly the checks this row used to call unverified: Docker Compose config validation, both image builds, the Nginx config test, the non-root container check, and a Trivy vulnerability scan per image - **Compose validation, both builds, the Nginx test and the non-root check all pass**. The backend image's Trivy scan was fixed this pass (`apt-get upgrade`, `pip install --upgrade pip setuptools`, and removing a stale pip build-manifest file that was causing a Trivy false positive - see `backend/Dockerfile`) and now **passes**, confirmed by a real CI run. The edge (nginx) image's Trivy scan had one remaining, real, confirmed finding: nginx 1.28.3 CRITICAL/HIGH CVEs that nginx.org's own apk package repository (which the official image installs nginx from, not Alpine's distro repo) had not published a patched build for on the "stable" branch, verified directly against their live package index. At the user's explicit instruction ("nginx mainline-alpine try kr do"), `frontend/Dockerfile` was switched from `nginx:1.28-alpine` to `nginx:mainline-alpine` (nginx 1.31.10-r1, the newest build nginx.org's own mainline apk repo publishes) - a genuine, user-approved version-line change, not a same-release patch. **Confirmed by a real CI run (47297890351): the edge-image Trivy scan now passes for the first time.** That let the job reach the Trivy repository/IaC scan for the first time ever, which found 4 real HIGH findings - fixed: a `user nginx;` directive added to `infrastructure/nginx/nginx.conf` (workers drop root privilege; `frontend/Dockerfile`'s missing `USER` instruction accepted via `.trivyignore` since the master must stay root to bind ports 80/443), the `AlertTopic` SNS topic and `BackupBucket` S3 bucket each switched to their own new customer-managed KMS key (an initial SNS attempt using the AWS-managed `alias/aws/sns` key cleared the first finding but tripped a second, stricter one requiring a customer-managed key - caught by a second real CI run and fixed), and a confirmed Trivy CloudFormation limitation on the already-correct IMDSv2 config accepted via `.trivyignore` with a citation. `cfn-lint`, shell syntax checks, and a locally-installed real `trivy config` scan (0.76.2) all confirmed **0 misconfigurations** across every scanned file before pushing. **Confirmed by CI run 47300231125: every single step in every job now passes - the first fully-green CI run this project has ever had**, including the Shell/CloudFormation lint step, which had never even executed before this run.
3. ~~Real Redis ≥ 6 for Celery~~ **RESOLVED on macOS**: a real Redis 8 (Homebrew) now runs the Celery worker and broker; task registration, async OTP email dispatch and the existing `ping`/`flush_expired_tokens` tasks were exercised live. Still unverified against the project's pinned Redis 7 Docker image specifically.
4. No production-scale performance baseline yet (needs Linux/Gunicorn); a dev-scale backup-restore drill passed in Phase 14, but not a production-scale one; no AWS resources; no independent security review (penetration test NOT RUN - requires a third party).

## Deliberate deferrals / notes
- Per-portal source folders are deferred to the phases that use them (see folder-structure). Recharts was installed in Phase 13 (it had been deliberately deferred since Phase 1 specifically to avoid a dead dependency before this phase).
- Local PostgreSQL was an embedded build; its tz database was patched from the `tzdata` package. This is a local-environment workaround only.
- Dependency choices: Django 5.2 LTS needs Python ≤ 3.13; TypeScript 6.0 until typescript-eslint supports 7 (ADR-002, ADR-009).
- Backend `Dockerfile` has no HEALTHCHECK (health is defined in compose).
- "Roles & permissions" (admin nav) stays `pending` by design, not an oversight - D-12 keeps a single `super_admin` role until a second one is actually needed.

## Pending business decisions
See [requirements/open-business-decisions.md](requirements/open-business-decisions.md) (D-12, D-10, D-13, D-15, D-06, D-08, D-07, D-09, D-01..D-04, D-16, D-14, D-18 all resolved; D-05 fully resolved - Phase 5/6/7's public-ID-only scope plus Phase 8's post-order organisation-name reveal; the legal delivery/billing/tax exception list for D-05 is still a separate open item; D-11 data retention still open; D-17/D-19/D-20/D-21 open, Phase 15/handover). Phase 13's "rules-based matching" scope (suggestion only, never auto-assigned) was clarified via `AskUserQuestion` - not a formal register entry, since no roadmap decision blocked this phase, but recorded here for anyone revisiting the feature.

## Next recommended step
Resolve the GitHub/Docker blockers (push, run CI, fix anything CI finds). Phase 15's
prep-only deliverables (UAT plan, release checklist, handover template) are now drafted,
but its real deliverable - a live system - cannot start until the client decides D-17
(AWS account/region/domain/budget), D-19 (licence/ownership), D-20 (GitHub org vs
personal) and D-21 (staging environment), and gives explicit approval to provision AWS
resources and enable `PRODUCTION_DEPLOY_ENABLED`. The independent penetration test and
Linux/Gunicorn load test also remain required, hard blockers before go-live (see Phase 14
detail) - neither can be done in this sandboxed environment.
