# Changelog

Format: [Keep a Changelog](https://keepachangelog.com), Conventional Commits, SemVer once released.

## [Unreleased]

### Fixed - local setup on a fresh machine (2026-12-07)
- `manage.py` now reads the repository `.env` (real environment variables still win), so the
  documented `cp .env.example .env` step actually takes effect.
- Development-only `USE_REDIS=false` runs without Redis (in-process cache, inline tasks).
- README quick start rewritten: clone `develop`, database setup, demo data seeding.

### Added - PolyNexus marketplace UI (2026-12-05, branch `feature/polynexus-marketplace-ui`)
- Public storefront API `apps/storefront` (`/api/v1/storefront/...`): categories, category
  facets, grade search with filters/sorting, grade detail, compare-sellers offers, verified
  reviews, rating summary, top sellers. Read-only, unauthenticated, rate-limited
  (`THROTTLE_STOREFRONT`), explicit allow-list serializers - seller public ID only (D-13 revised).
- Booking Mode B from the storefront: `listing` (offer ID) accepted on requirement submit, so no
  seller UUID is ever exposed publicly.
- Dev-only `seed_demo_marketplace` command: synthetic categories, grades, sellers, listings and
  full RFQ -> quotation -> order -> review workflows through the real services.
- Frontend rebrand to **PolyNexus** following the client wireframe: Poppins, blue/orange buyer
  theme, teal Seller Central, purple Super Admin (`data-portal` theming); public Home, catalog
  with facet filters, grade detail with compare-sellers table and ratings, Post Requirement
  (Mode A / Mode B); role-tab login; new Buyer, Seller and Admin dashboards wired to real APIs.
- Tests: 26 backend storefront tests; frontend storefront/login-tab/quantity tests; routing tests
  updated for the storefront at `/` and the new dashboards.

### Changed
- `/` is now the public storefront (was a redirect to login/portal). The Phase-1 placeholder
  portal dashboard is replaced by role dashboards.

### Fixed - CI/Docker blocker (discovered and fixed 2026-12-04)
- Discovered `gh` is now installed and authenticated, and that GitHub Actions CI has
  actually been running (and mostly passing) on every push since at least Phase 10 -
  contradicting stale "GitHub/Docker/CI blocked" wording in the docs, now corrected.
- The one real, consistently-failing CI step was the backend Docker image's Trivy scan:
  6 HIGH-severity CVEs from unpatched Debian OS packages (`libpam-modules`, `libzstd1`,
  `zlib1g`) and from `setuptools`/`urllib3`/`msgpack` vendored inside the base image's own
  outdated `pip`. Fixed in `backend/Dockerfile`: added `apt-get upgrade` in the runtime
  stage and `pip install --upgrade pip setuptools` before the hash-pinned requirements
  install in the builder stage (neither package is in the hash-pinned lock, so this
  cannot conflict with `--require-hashes`).
- Confirmed via a real CI run: the backend image's Trivy scan now passes, and this let
  Gitleaks secret scanning run for the first time (and pass).
- The edge (nginx) image's Trivy scan had one remaining, real, confirmed finding: nginx
  1.28.3 CRITICAL/HIGH CVEs that nginx.org's own apk package repository (the official
  image installs nginx from there, not Alpine's distro repo) had not published a patched
  build for on the "stable" branch - verified directly against nginx.org's live package
  index. The Trivy repository/IaC scan and the Shell/CloudFormation lint CI step still
  haven't run, because the job stops at the first still-failing step.
- At the user's explicit instruction ("nginx mainline-alpine try kr do"), switched
  `frontend/Dockerfile`'s base image from `nginx:1.28-alpine` to `nginx:mainline-alpine`
  (nginx 1.31.10-r1 on Alpine 3.24 - the newest build nginx.org's own mainline apk repo
  publishes, confirmed against its live package index and against `nginxinc/docker-nginx`'s
  Dockerfile source). This is a genuine stable->mainline version-line change, not a
  same-release patch, and is recorded as a deliberate, user-approved substitution.
  **Confirmed by CI run 47297890351: the edge-image Trivy scan now passes for the first
  time.**
- That fix let CI reach the Trivy repository/IaC misconfiguration scan for the first time
  ever, surfacing 4 real HIGH findings, all fixed: added `user nginx;` to
  `infrastructure/nginx/nginx.conf` so worker processes drop root privilege (the master
  must stay root to bind ports 80/443, so `frontend/Dockerfile`'s missing `USER`
  instruction is accepted via `.trivyignore` with that justification); added
  a new `AlertTopicKey` customer-managed KMS key (rotation enabled, key policy grants
  `cloudwatch.amazonaws.com` publish access) to the `AlertTopic` SNS topic - an initial
  attempt using the AWS-managed `alias/aws/sns` key cleared `AWS-0095` but tripped a
  second finding, `AWS-0136` (must be customer-managed), caught and fixed properly on the
  next CI run; added a new
  `BackupBucketKey` customer-managed KMS key (rotation enabled) and switched the
  `BackupBucket` S3 bucket from SSE-S3/AES256 to SSE-KMS with it; accepted a confirmed
  Trivy CloudFormation-vs-Terraform limitation on `AppInstance`'s already-correct IMDSv2
  config via `.trivyignore`, citing `aquasecurity/trivy` discussion #5792. `cfn-lint` and
  shell syntax checks passed locally before pushing.
- A follow-up fix was needed: the SNS topic's first encryption attempt used the
  AWS-managed `alias/aws/sns` key, which cleared one finding but tripped a second,
  stricter one (`AVD-AWS-0136`: must be customer-managed) - added a dedicated
  `AlertTopicKey` and fixed it properly.
- **CI run 47300231125 (2026-12-04): every single step in every job passes - the first
  fully-green CI run this project has ever had** - including the Shell/CloudFormation
  lint step, which had never even executed before this run.

### Added - Phase 15 (Production deployment and UAT) - prep-only, no AWS calls
- Scope resolved via `AskUserQuestion`: D-17/D-19/D-20/D-21 are still open and
  CLAUDE.md keeps production deployment disabled without explicit approval, so
  only non-AWS prep work was done this phase - its real deliverable (a live
  system) is **not started**.
- `docs/testing/uat-plan.md`: full UAT scenario checklist (customer/seller/
  admin), tester roles, defect severity/exit criteria. Not executed.
- `docs/deployment/release-checklist.md`: ordered go-live sequence with the
  pen test/load test and D-17/D-19/D-20/D-21 as explicit hard blockers. Not
  executed.
- `docs/handover.md`: handover template, left as `TBD` throughout since no
  handover has happened.
- Re-confirmed the Phase 1-drafted AWS CloudFormation templates still lint
  clean (`cfn-lint`, no findings). No AWS resource provisioned, no AWS command
  run, no deployment attempted.

### Added - Phase 14 (Security, performance, QA)
- D-18 resolved via `AskUserQuestion`: backup RPO 24h / RTO 4h.
- Security/privacy/authorization re-audit (pip-audit, Bandit, npm audit,
  `fields = "__all__"` sweep, missing-`permission_classes` sweep, sensitive-field
  leak sweep across every serializer) - no leaks found, no code changes required;
  recorded in `docs/security/security-checklist.md`.
- Backup-restore drill against the new D-18 target: `pg_dump`/`pg_restore` timed
  and verified for point-in-time correctness on the local dev database; recorded
  in `docs/deployment/backup-and-restore.md`. Production-scale drill deferred to
  Phase 15.
- Two new Playwright E2E smoke tests: cross-portal RBAC (seller denied admin and
  customer portals) and the admin analytics page. 5 -> 7 passed.
- UI/UX and accessibility review of the four Phase 13 pages - no findings.
- Honestly marked **NOT RUN**, by explicit user decision given this sandboxed
  single-machine environment: independent penetration test (requires a third
  party) and Linux/Gunicorn load testing (`backend/locust/`, needs a real Linux
  deployment target). Both deferred to Phase 15, before go-live.
- 355 backend tests pass (unchanged - verification pass, no backend code
  changed); 92 frontend tests pass; 7 Playwright tests pass (was 5).

### Added - Phase 13 (Advanced admin and analytics)
- Rules-based matching scope clarified via `AskUserQuestion` (no roadmap
  decision blocked this phase, but its wording was vague): "suggestion
  only, admin final call" - never an auto-assignment.
- `apps.assignments.selectors.eligible_sellers_for_requirement` now
  returns each matching seller's `available_kg` and `meets_quantity`
  (stock-sufficiency against the requirement), sorted sufficient-first;
  computed in Python to avoid a fan-out double-count from the existing
  matching-listings filter. Admin's assignment picker shows the signal
  and sort order; assignment itself is still manual.
- New `apps.analytics` app (no new models): `kpis_for_orders()` (total
  orders, revenue - paid/non-cancelled orders only, a dev-stage
  approximation like D-02's GST placeholder - orders-by-status, 6-month
  revenue trend) shared by admin and seller; `admin_platform_kpis()` adds
  active-sellers/pending-RFQ counts. CSV export via Python's `csv` module
  (D-05: admin export has both org names, seller export has the
  customer's name only). Endpoints: `GET analytics/admin/kpis/`, `GET
  analytics/admin/reports/orders/export/`, `GET analytics/seller/kpis/`,
  `GET analytics/seller/reports/orders/export/`.
- `apps.audit` gained a read-only admin endpoint (`GET audit/admin/`,
  filterable by action/target type) for the append-only `AuditLog` that
  has existed since Phase 1 - D-05: exposes `actor_public_id` only.
- `apps.core` gained a generic platform-settings endpoint (`GET
  admin/settings/`, `PUT admin/settings/{key}/`) for any configurable
  value beyond GST/commission (which keep their own typed endpoint in
  `apps.payments`), audited.
- Frontend: admin `AnalyticsPage` and seller `SalesReportsPage` (stat
  tiles + Recharts revenue-trend line and orders-by-status bar charts,
  plus a CSV export link); admin `AuditLogsPage` (filterable table);
  admin `PlatformSettingsPage` (list/edit/add generic settings).
  `RfqAssignmentPage`'s eligible-seller picker shows a stock-sufficiency
  badge. Recharts installed (deferred since Phase 1 to avoid a dead
  dependency before now). Four pre-provisioned nav items flipped from
  pending to available; "Roles & permissions" stays pending by design
  (D-12: a second admin role isn't needed yet). 7 new RTK Query
  endpoints/hooks; new `AdminKpis`/`OrderKpis`/`MonthlyRevenuePoint`/
  `AuditLogEntry`/`PlatformSetting` types; `EligibleSeller` extended.
- Backend: 355 tests pass (16 new), 92.02% coverage (gate 85%), Ruff
  lint+format clean, no migration drift (no new models). Frontend: 92
  tests pass (4 new, 1 pre-existing routing test repointed from the
  seller to the admin portal since Phase 13 leaves the seller nav with
  no pending items to assert on), TypeScript/ESLint/Prettier clean,
  production build OK (Recharts in its own ~114 kB gzip chunk).

### Added - Phase 12 (Ratings, complaints, disputes)
- D-14 resolved (`AskUserQuestion`, all "Recommended" options): (1) reviews -
  verified only, auto-published: one review per `completed` order, public
  on submission, admin may hide/unhide (never delete); (2) complaints/
  disputes - customer and seller can both raise one, admin-mediated
  resolution only (`open -> in_review -> resolved/rejected`, no automated
  refund/payout); (3) dispute window - raisable only once `delivered` or
  `completed`.
- New `apps.reviews` app: `Review` (`OneToOneField` on `Order`, the
  idempotency anchor), `rating` 1-5 (DB `CheckConstraint`), admin
  hide/unhide with audit (`REVIEW_HIDDEN`/`REVIEW_UNHIDDEN`). Per-audience
  serializers (D-05): customer's own, seller's (no customer identity),
  admin's (both org names + moderation fields). Endpoints: `GET/POST
  reviews/mine/orders/{id}/`, `GET reviews/seller/`, `GET reviews/admin/`,
  `POST reviews/admin/{id}/hide|unhide/`.
- New `apps.complaints` app: `Complaint` (`CMP-YYYY-xxxxx` public ID,
  `raised_by_role` customer/seller, admin-only state machine with
  `resolution_note`/`resolved_by`/`resolved_at`), audited
  (`COMPLAINT_MARKED_IN_REVIEW`/`COMPLAINT_RESOLVED`/`COMPLAINT_REJECTED`).
  Endpoints mirror the reviews app's three-audience shape: `mine/` +
  `mine/orders/{id}/raise/`, `seller/` + `seller/orders/{id}/raise/`,
  `admin/` + `admin/{id}/mark-in-review|resolve|reject/`.
- Frontend: customer `SupportReviewsPage` (`/customer/support-reviews`) -
  own complaints list, review form on completed orders, raise-complaint
  action on delivered/completed orders. Admin `ComplaintsDisputesPage`
  (`/admin/complaints-disputes`) - complaint resolution actions and review
  moderation (hide/unhide). Seller `SellerOrdersPage` extended in place (no
  new route, no pre-provisioned nav slot) with a received-review display
  and a raise-complaint action. Both pre-provisioned Phase 12 nav items
  flipped from pending to available. 14 new RTK Query endpoints/hooks; new
  `Review`/`SellerReview`/`AdminReview`/`Complaint`/`AdminComplaint`/
  `ComplaintStatus`/`ComplaintRaisedBy` types.
- Backend: 339 tests pass (25 new for `apps.reviews`/`apps.complaints`),
  91.82% coverage (gate 85%), Ruff lint+format clean, no migration drift.
  Frontend: 88 tests pass (3 new, 1 pre-existing test repointed from the
  customer to the seller portal since Phase 12 leaves the customer nav
  with no pending items to assert on), TypeScript/ESLint/Prettier clean,
  production build OK.

### Added - Phase 11 (Communication and notifications), communications half
- New `apps.communications` app closes the gap flagged below: admin-mediated
  messaging threads, one `CommunicationThread` per `RequirementAssignment`
  (created lazily on first message). D-05's "customer and seller never
  communicate directly" is enforced structurally via `Message.audience`:
  a customer/seller-authored message always gets its own side's audience,
  forced server-side; it reaches the other party only if Super Admin
  re-posts it with an explicit `audience` (`customer`/`seller`/`both`), or
  keeps it `internal`. New endpoints: `GET/POST
  communications/mine/assignments/{id}/messages/` (customer),
  `GET/POST communications/seller/assignments/{id}/messages/` (seller),
  `GET communications/admin/` + `GET/POST
  communications/admin/assignments/{id}/messages/` (Super Admin - sees
  every message, is the only caller who may choose an audience; relaying
  is audited). Added `assignment_id` to `CustomerQuotationSerializer` (a
  bare UUID, no new identity exposure) so the customer can address their
  own thread.
- Frontend: a reusable `MessageThread` component (list + compose, admin-only
  audience selector) dropped into seller `CustomerRequestsPage`, customer
  `QuotationsPage`, and admin `QuotationReviewPage` - no new pages/routes.
  7 new RTK Query endpoints/hooks; new `Message`/`AdminMessage`/
  `AdminThread`/`MessageAudience` types.
- Known scope limitation: the customer can only reach a thread once that
  seller's quotation exists; seller/admin can reach it from assignment
  time. Deliberate, to avoid a new customer-facing assignment endpoint.
- Backend: 314 tests pass (13 new for `apps.communications`), 91.77%
  coverage (gate 85%), Ruff lint+format clean, no migration drift.
  Frontend: 85 tests pass (4 new for `MessageThread`), TypeScript/
  ESLint/Prettier clean, production build OK.

### Added - Phase 11 (Communication and notifications), notifications half
- D-16 resolved: (1) email - dev-only console/Mailpit backend, built
  provider-agnostically so a real provider plugs in later via settings
  only; (2) SMS/WhatsApp - deferred, stay behind the existing
  `FEATURE_WHATSAPP` flag; (3) notification scope - key status changes
  only, not every audit-logged action.
- Backend: new `apps.notifications` app (`Notification` model, `notify()`/
  `mark_read()`/`mark_all_read()` services, a Celery email task mirroring
  `apps.accounts.tasks.send_account_email`). Added
  `apps.organizations.selectors.organization_owner()` to resolve a
  notification's recipient. Hooked `notify()` into the seven key status
  changes via the established deferred-cross-app-import pattern:
  `assign_sellers`, `share_quotation`, `confirm_order_from_quotation`,
  `mark_payment_failed`, `dispatch_order`, `mark_shipment_delivered`,
  `complete_order` - each notifying the other party to the transition.
  New endpoints: `GET notifications/mine/`, `GET
  notifications/mine/unread-count/`, `POST notifications/mine/{id}/read/`,
  `POST notifications/mine/read-all/` (any signed-in role; scoped to the
  caller's own notifications, cross-user access 404s).
- Frontend: a `NotificationBell` in the shared `PortalLayout` header
  (identical across all three portals) - unread badge, dropdown list,
  mark-read/mark-all-read, empty state. Removed the customer/seller
  portals' "Notifications" pending nav placeholders now that the feature
  lives in the header. 4 new RTK Query endpoints/hooks; new
  `Notification`/`NotificationType` types.
- SMS/WhatsApp (FR-COM-02) remain deferred behind `FEATURE_WHATSAPP`. The
  `communications` app (admin-mediated messaging) was built in a follow-up
  pass the same day - see the entry above.
- Backend: 301 tests pass (14 new for `apps.notifications`), 91.68%
  coverage (gate 85%), Ruff lint+format clean, no migration drift.
  Frontend: 81 tests pass (4 new for the notification bell), TypeScript/
  ESLint/Prettier clean, production build OK.

### Added - Phase 10 (Dispatch and delivery)
- No open business decision blocked this phase. D-07's "cancellable until
  dispatch" rule now has a real boundary enforced in code and tested:
  `dispatched` and every status after it are no longer cancellable. D-05: no
  delivery address is modelled - only shipment status, carrier name and
  tracking reference are tracked, both free text; the legal
  delivery-exception list in D-05 remains a separate open item.
- Backend: `Order.status` gained `dispatched -> in_transit -> delivered ->
  completed`, with `delivery_failed` branching back to `dispatched` on
  redispatch (matches the state diagram in `business-workflow.md`).
  `apps.orders.services` gained matching transition functions, each
  guarding its own precondition and writing to the existing
  `OrderStatusHistory`. New `apps.logistics` app: `Shipment` (one row per
  dispatch attempt - a plain `ForeignKey` to `Order`, not a
  `OneToOneField`, since a failed delivery is redispatched as a **new** row
  so the full attempt history survives) and `DeliveryRecord` (append-only
  tracking log per shipment). `apps.logistics.services` calls
  `apps.orders.services` via the same deferred cross-app import pattern
  used since Phase 8/9. No courier/ERP integration exists or is planned
  without further approval - carrier/tracking fields are free text entered
  by whoever dispatches. New endpoints let the seller dispatch and fulfil
  their own orders end to end (dispatch, mark in transit/delivered, mark
  delivery failed, redispatch), the customer read tracking and confirm
  receipt once delivered, and Super Admin monitor every order and override
  any step.
- Frontend: extended the existing three order pages in place rather than
  adding new ones, since dispatch/tracking is part of the order lifecycle -
  seller `OrdersPage` gained dispatch/in-transit/delivered/delivery-failed/
  redispatch actions, customer `MyOrdersPage` gained read-only tracking and
  a "Confirm receipt" action, admin `OrdersPage` gained shipment history and
  a "Mark completed" override, plus the five new statuses in filters and
  status labels across all affected pages (including the Phase 9 customer
  `PaymentsPage`, which also types against `OrderStatus`).
- Backend: 287 tests pass (15 new for `apps.logistics`), 91.52% coverage
  (gate 85%), Ruff lint+format clean, no migration drift. Frontend: 77 tests
  pass (5 new for dispatch/tracking/delivery-failure/redispatch/confirm-
  receipt/admin-complete), TypeScript/ESLint/Prettier clean, production
  build OK.

### Added - Phase 9 (Payments, invoices, commission)
- Decisions applied: **D-01** (invoicing model) - resolved as **platform
  invoices**: the platform issues one invoice per order to the customer,
  referencing the seller by organisation name (per D-05); sellers do not
  issue their own invoices through the platform. **D-02** (tax obligations,
  **placeholder - no tax advisor was consulted**) - a single flat,
  Super Admin-configurable GST percentage is applied to every order's
  invoice; no HSN-specific rates, no TCS/TDS, no place-of-supply logic; must
  be revisited with real tax advice before reliance on it for filings.
  **D-03** (payment settlement model) - resolved as **platform collects,
  manual payout later**: the customer pays the platform via Razorpay; a
  seller's payout is marked paid manually by Super Admin, with no automated
  payout/escrow integration. **D-04** (commission structure) - resolved as a
  single, Super Admin-configurable, flat percentage applied platform-wide,
  charged at the moment payment is confirmed.
- Backend: new `apps.payments` app. `Payment` (one row per `Order` via a
  `OneToOneField` idempotency anchor, same pattern as `Order` itself;
  `created -> paid`/`failed`), `Invoice` (one row per `Order`, year-scoped
  public ID `INV-YYYY-xxxxx`, PDF stored in the same private, non-web-served
  storage used for KYC documents since Phase 3), `SellerPayout` (one row per
  `Order`, `pending -> paid` manual-only). GST/commission rates reuse the
  existing, previously-unused generic `apps.core.models.PlatformSetting`
  key/value store rather than a new dedicated settings model. Razorpay is
  gated by the existing `FEATURE_FLAGS['RAZORPAY']` (default `False`): with
  it off, a clearly-labelled local stub order id and unverified payment
  acceptance are used instead of calling Razorpay - never presented as a
  verified payment in that mode; the real-credentials code path (Razorpay
  SDK order creation and signature verification) is written but not
  exercised in this environment. Confirming a payment snapshots the
  then-current GST/commission rates, moves the order to `processing` (via
  `apps.orders.services.mark_payment_confirmed()`), generates the invoice
  PDF, and queues the seller's payout for the net amount - all idempotent on
  repeat calls. New endpoints: `payments/mine/orders/{id}/create|confirm|
  invoice/` (customer, own orders only), `payments/admin/` (list),
  `payments/admin/orders/{id}/invoice|fail/`, `payments/admin/payouts/` +
  `.../mark-paid/`, `payments/admin/settings/` (GET/PUT) - all Super Admin.
  Added the `razorpay` PyPI package (hashes regenerated via
  `uv pip compile`; only its real transitive dependencies were pulled in).
- Frontend: customer `PaymentsPage` (`/customer/payments-invoices` -
  dev-stub "Pay now" flow, invoice download link once paid), admin
  `PaymentsPage` (`/admin/payments-commission` - payments list with full
  GST/commission breakdown and invoice download, seller payout queue with a
  mark-paid action, and a GST%/commission% settings form). Previously
  `Pending · Phase 9` navigation items for both portals are now live.
  Invoice downloads use a plain link to the API, the same pattern as
  Phase 3's KYC document downloads, since the response is a binary file.
- Backend: 272 tests pass (13 new for `apps.payments`), 91.75% coverage
  (gate 85%), Ruff lint+format clean, no migration drift. Frontend: 72 tests
  pass (4 new for the two payment pages, 1 routing fixture update),
  TypeScript/ESLint/Prettier clean, production build OK.

### Added - Phase 8 (Orders)
- Decisions applied: **D-07** (cancellation policy) - resolved as cancellable
  (by the customer or Super Admin) at any status this phase has (`confirmed`,
  `payment_pending`, `payment_failed`, `processing`); no refund automation yet
  (Razorpay is Phase 9). **D-09** (payment timing) - resolved as payment
  required before processing: an order stays `payment_pending` until payment
  is confirmed manually by Super Admin, then moves to `processing`. **D-05,
  now fully resolved** - once an order is confirmed, each side sees the
  other's organisation **name** (needed for delivery/invoicing); phone,
  email, address and other contact details stay permanently hidden and
  admin-mediated, as before.
- Backend retrofit to Phase 7: `Quotation` gained a required `listing` FK to
  the seller's exact `SellerListing` (validated against the assigned seller
  and the requirement's grade/category at submission time) - needed so order
  confirmation knows unambiguously which listing's inventory to reserve.
- Backend: new `apps.orders` app. `Order` (one row per `Quotation` via a
  `OneToOneField` that doubles as the idempotency anchor; `confirmed ->
  payment_pending -> processing`, with `payment_failed` retry back to
  `payment_pending`, and `cancelled` from any pre-processing/processing
  status; append-only `OrderStatusHistory`; year-scoped public ID
  `ORD-YYYY-xxxxx`). `apps.inventory.services` gained row-locked
  `reserve_inventory()`/`release_inventory()`. `apps.quotations.services.
  approve_quotation()` now confirms an order in the same transaction as the
  approval, via a deferred cross-app import - a repeated call is a no-op
  (same order returned, no double reservation). `orders/mine/` +
  `.../cancel/` (customer), `orders/seller/` (seller, read-only),
  `orders/admin/` + `.../cancel|confirm-payment|fail-payment|retry-payment/`
  (Super Admin). Per-audience serializers enforce D-05: only the admin
  serializer exposes both parties' public IDs.
- Verified end-to-end against the real stack (`manage.py shell`, not mocks):
  approving a quotation confirmed an order and reserved exactly the quoted
  quantity; calling the confirmation service again returned the same order
  with no second reservation; the full payment state machine (`pending ->
  failed -> pending -> processing`) and cancellation (inventory fully
  released) were exercised; customer/seller serializers were confirmed to
  show the other's organisation name with no `email`/`phone` keys present.
- Frontend: customer `MyOrdersPage` (`/customer/orders`), seller
  `SellerOrdersPage` (`/seller/orders`, read-only this phase), admin
  `OrdersPage` (`/admin/orders` - cancel, confirm/fail/retry payment);
  previously `Pending · Phase 8` navigation items for all three portals are
  now live. Fixed a frontend/backend contract gap this phase's own backend
  retrofit introduced: `SellerQuotesPage`'s quote submission form gained a
  required listing picker so it keeps sending a valid `listing` id, matching
  the now-required field on `Quotation`.
- Backend: 259 tests pass (19 new for `apps.orders`), 92.02% coverage (gate
  85%), Ruff lint+format clean, no migration drift. Frontend: 68 tests pass
  (5 new - 3 for the order pages, 1 for the listing picker, 1 routing fixture
  update), TypeScript/ESLint/Prettier clean, production build OK.

### Added - Phase 7 (Quotations)
- Decisions applied: **D-06** (seller anonymity in quotations) - resolved as
  public ID only: the customer sees each quotation labelled by the seller's
  public ID (`SLxxxx`), never the seller's organisation name; the admin sees
  full seller identity for internal review. **D-08** (quotation validity) -
  resolved as a fixed 7-day validity from the moment a quotation is shared,
  auto-expired by an hourly Celery Beat job.
- Backend: new `apps.quotations` app. `Quotation` (one row per
  `RequirementAssignment`, `submitted -> revision_requested -> submitted`
  (versioned) `-> shared -> approved`/`rejected`/`expired`; append-only
  `QuotationStatusHistory` recording each version's transitions; year-scoped
  public ID `QT-YYYY-xxxxx`). A revision reuses the same row and increments
  `version` rather than creating a new quotation, so its full history is
  preserved. `quotations/mine/` + `.../assignments/{id}/submit/` (seller
  submit/resubmit against their own accepted assignment only),
  `quotations/admin/` + `.../request-revision|share/` (Super Admin review -
  sharing sets `shared_at`/`expires_at`), `quotations/customer/` +
  `.../approve|reject/` (customer compare/approve - only ever sees `shared`
  status or later; `submitted`/`revision_requested` stay internal to the
  seller/admin workflow). Approving an expired-but-not-yet-swept quotation is
  rejected with a clear error without mutating its state out from under the
  Celery Beat job, which remains the sole owner of the `shared -> expired`
  transition. Added `apps.organizations.selectors.owner_public_id()` - the
  organisation's owner's public ID, the only identity ever shown to the
  other party in a transaction (D-05/D-06).
- Backend: `apps.quotations.tasks.expire_due_quotations_task` runs hourly via
  `CELERY_BEAT_SCHEDULE` (D-08's 7-day validity makes hourly granularity more
  than sufficient); idempotent - a quotation the customer already responded
  to in the same window is left untouched.
- Frontend: seller `SellerQuotesPage` (`/seller/quotations` - quote an
  accepted assignment, resubmit after a requested revision), admin
  `QuotationReviewPage` (`/admin/quotations` - request revision or share),
  customer `QuotationsPage` (`/customer/quotations` - compare and
  approve/reject); previously `Pending · Phase 7` navigation items for all
  three portals are now live. Order creation on customer approval is
  honestly labelled `Pending · Phase 8`.
- Verified end-to-end against the real stack (curl, not mocks, on a
  verification-only port): seller submitted a quote; admin requested a
  revision; seller resubmitted (version incremented 1 -> 2, same quotation
  row); admin shared it (`expires_at` confirmed exactly 7 days after
  `shared_at`); customer's view showed only `seller_public_id` - the
  seller's organisation name was verified absent - then the customer
  approved it; the Celery Beat task was run directly and confirmed it leaves
  an already-approved quotation untouched (only `shared` quotations past
  validity are swept). All synthetic verification data was deleted
  afterward.
- Backend: 240 tests pass (21 new for `apps.quotations`), 92.11% coverage
  (gate 85%), Ruff lint+format clean. Frontend: 63 tests pass (3 new),
  lint/format/typecheck/build all clean.

### Added - Phase 6 (Booking Mode B: customer-selected seller)
- Backend: `Requirement` gained a `booking_mode` field (`mode_a`/`mode_b`,
  default `mode_a`). A customer may now submit a requirement directly to a
  specific seller via an optional `seller_profile` field on
  `requirements/mine/` (POST) - `submit_requirement()` then calls the exact
  same `assign_sellers()` service Mode A's admin uses, inside the same
  `transaction.atomic` block, so an ineligible seller rolls back the whole
  submission - nothing is left half-created (CLAUDE.md: "same services, no
  duplicated logic" for booking modes). `category` may now be omitted from
  requirement submission when `grade` is given (the serializer derives it) -
  needed because the Mode B "Request this seller" flow only has a listing's
  grade.
- Backend: `apps.assignments.selectors` refactored so the admin's
  eligible-sellers picker (Mode A) and a new single-candidate
  `seller_matches_requirement()` check share one base queryset;
  `assign_sellers()` now enforces this eligibility check for every caller,
  strengthening Mode A's existing admin-assignment validation as a deliberate
  side effect, not just enabling Mode B.
- Backend: `ListingBrowseSerializer` (the Phase 4 catalog browse endpoint,
  reused rather than building a separate seller-directory endpoint) now
  exposes `seller_profile_id`, so the frontend can target a specific seller's
  listing for a Mode B request.
- Frontend: `MaterialsSellersPage` gained a "Request this seller" action per
  listing, reusing the same `useSubmitRequirementMutation()` already built
  for Mode A - no new RTK Query endpoint needed. `MyRfqsPage` and
  `RfqAssignmentPage` show a "Direct request" badge on Mode B requirements so
  the admin can monitor them (admin may still escalate/cancel/reassign a
  Mode B request).
- Verified end-to-end against the real stack (curl, not mocks, on a
  verification-only port to avoid an unrelated local Docker container bound
  to 8000): a customer submitted a requirement directly to an eligible
  seller - it was immediately `assigned` with a `pending` assignment,
  `booking_mode: "mode_b"`; submitting to a seller with no matching listing
  returned 400 and left **no** stray requirement row; logging in as the
  Mode B seller confirmed the assignment response still showed only
  `customer_public_id`, never the customer's organisation name (D-05 holds
  for Mode B exactly as it does for Mode A). All synthetic verification data
  was deleted afterward.
- Backend: 219 tests pass (8 new), 92.06% coverage (gate 85%), Ruff
  lint+format clean. Frontend: 60 tests pass (1 new), lint/format/typecheck/
  build all clean.

### Added - Phase 5 (RFQ and Booking Mode A)
- Backend: two new apps. `apps.requirements` - `Requirement` (a customer's RFQ;
  `submitted -> assigned -> accepted`, plus `cancelled`; append-only
  `RequirementStatusHistory`; year-scoped public ID `RFQ-YYYY-xxxxx` via a new
  `next_year_scoped_public_id()` helper in `apps.core.ids`). `apps.assignments`
  - `RequirementAssignment` (one seller's assignment to one requirement;
    `pending -> accepted`/`rejected`; unique per requirement+seller); an
  eligible-sellers selector matches a requirement's category/grade against
  sellers with an approved, active listing. `requirements/mine/` (customer
  submit/list/retrieve/cancel own), `requirements/admin/` +
  `.../cancel|escalate/` (Super Admin review queue - escalation is a flag, not
  a status, so it never blocks admin action), `assignments/admin/
  requirements/{id}/eligible-sellers|assign/` (assign 1..n sellers in one
  call), `assignments/mine/` + `.../accept|reject/` (seller response).
  Rejecting the only active assignment reverts the requirement to
  `submitted` so the admin can reassign; accepting moves it to `accepted`
  (multiple sellers may still accept, ready for Phase 7 quotations).
- Frontend: customer `MyRfqsPage` (`/customer/my-rfqs` - submit a requirement,
  track status, cancel), seller `CustomerRequestsPage`
  (`/seller/customer-requests` - accept/reject an assigned requirement),
  admin `RfqAssignmentPage` (`/admin/rfqs-assignment` - review, assign
  eligible sellers, escalate, cancel); previously `Pending · Phase 5`
  navigation items are now live. Quoting is honestly labelled
  `Pending · Phase 7` on all three pages, since this marketplace is
  quotation-driven and Phase 5 only covers the RFQ/assignment step.
- Decision applied: D-05 partially resolved (Phase 5 scope only) - when the
  admin assigns a requirement to a seller, the seller sees only the
  customer's **public ID**, never their business name, GST, address or
  contact details; the customer stays anonymous to the seller until an order
  is confirmed in a later phase. Whether/when business name is revealed after
  order confirmation (Phase 8) remains open.
- Verified end-to-end against the real stack (curl, not mocks): a customer
  submitted a requirement (`RFQ-2026-00001`); the admin listed eligible
  sellers (correctly matched by category/active-listing), assigned one, and
  confirmed the requirement moved to `assigned`; logged in as that seller and
  confirmed the assignment response showed only `customer_public_id`
  (`CU00001`) - never the customer's organisation name - then accepted it,
  confirming the requirement moved to `accepted`.
- Backend: 211 tests pass (25 new for `apps.requirements`/`apps.assignments`),
  91.95% branch coverage (gate 85%), Ruff lint+format clean, Bandit 0
  findings. Frontend: 59 tests pass (4 new), lint/format/typecheck/build all
  clean.

### Added - Phase 4 (catalog and inventory)
- Backend: new `catalog` app - canonical reference data kept separate from seller
  listings (per architecture constraints): `MaterialCategory`, `MaterialAttribute`
  (global or per-category; text/number/choice), `MaterialGrade` (unique per
  category; TDS/SDS files in the Phase 3 private storage, never public),
  `MaterialSpecification` (EAV-style grade↔attribute values, so attributes are
  data, never hard-coded). `catalog/categories|attributes|grades/` (any
  authenticated role may read; Super Admin only may write, via a new reusable
  `IsAuthenticatedReadSuperAdminWrite` permission), `grades/{id}/specifications/`,
  `grades/{id}/documents/` (multipart TDS/SDS upload), `grades/{id}/tds|sds/`
  (authenticated streaming download, no public URL).
- Backend: new `inventory` app - `SellerListing` (`pending_approval` ->
  `approved`/`rejected` state machine, separate `is_active` pause/resume that
  never re-triggers approval; price/kg, MOQ, packaging, lead time, HSN code -
  editing these never requires re-approval), `Inventory` + append-only
  `InventoryTransaction` ledger (row-level locking via `select_for_update`,
  balance snapshot per entry, negative balance rejected).
  `listings/` (catalog browse, any authenticated role, filters: category, grade,
  price range, state/city, numeric attribute range e.g. MFI), `listings/mine/`
  (seller create/list/update own listings only), `listings/mine/{id}/active/`,
  `listings/mine/{id}/inventory/` (restock/adjust + ledger read),
  `listings/admin/` + `.../approve|reject/` (Super Admin only, audited).
  Customer/seller-facing serializers never expose reviewer identity or
  rejection reasons on the public browse endpoint (per-audience allow-lists,
  matching the Phase 3 privacy pattern).
- Decisions: D-13 resolved - catalog and listing browse (price, MOQ, packaging,
  lead time included) is visible only to signed-in accounts, never anonymous
  visitors. D-15 resolved - kilogram (kg, 3 decimal places) is the canonical
  unit for all stored quantities; MT is a display-only conversion for sellers,
  never stored.
- Verified end-to-end against the real stack: created a category, a numeric
  attribute (MFI), and a grade via curl as Super Admin; set and re-set a
  specification value (caught and fixed a prefetch-cache staleness bug where the
  API response didn't reflect the just-written value - added a regression test);
  uploaded and downloaded a TDS file, confirming it is rejected anonymously and
  streams correctly when authenticated; approved the dev seller's KYC directly
  (Phase 3 already verified that flow), logged in as that seller and created a
  listing, restocked its inventory, approved the listing as Super Admin, then
  logged in as the dev customer and confirmed the approved listing appears on
  the browse endpoint with the correct fields and none of the admin-only ones.
- Frontend: seller `ProductListingsPage` (`/seller/product-listings` - create a
  listing, pause/resume, restock stock with ledger history), admin `CatalogPage`
  (`/admin/catalog` - category/attribute/grade management, TDS/SDS upload,
  listing approval/rejection), customer `MaterialsSellersPage`
  (`/customer/materials-sellers` - browse with category/price filters; the
  purchase action is honestly labelled `Pending · Phase 5`, since buying is a
  quotation flow, not "buy now"); previously `Pending · Phase 4` navigation
  items are now live. 6 new Vitest tests in `frontend/tests/catalog.test.tsx`;
  full frontend suite (55 tests), lint, format, typecheck and production build
  all pass.

### Added - Phase 3 (seller onboarding and verification)
- Backend: new `sellers` app - `SellerProfile` state machine (`pending_submission` ->
  `under_review` -> `approved`/`rejected`/`resubmission_required` -> `suspended` ->
  `approved`, with append-only `SellerStatusHistory`); `KycDocument` (PAN, GST
  certificate, business registration proof - one per type, re-upload replaces it)
  stored in a new private, non-web-served filesystem storage
  (`apps.core.storage.private_storage`, under `PRIVATE_MEDIA_ROOT`); server-side
  upload validation (size/magic-bytes/extension) plus malware scanning via a new
  `apps.core.malware_scan` module (ClamAV/clamd, fail-closed - a scan failure or an
  unreachable scanner is never treated as clean); `sellers/me/`,
  `sellers/me/documents/` (seller self-service, upload auto-advances to
  `under_review` once all three required documents are present and clean);
  `sellers/admin/` list + detail, `.../documents/{id}/download/` (audited, streams
  the private file), `.../approve|reject|request-resubmission|suspend|reinstate/`
  (Super Admin only, reason required where the seller will see it). Reviewer
  identity and admin notes are never exposed to the seller (serializer allow-lists
  per audience), matching the platform's admin-mediated privacy rule.
- Frontend: seller `VerificationPage` (`/seller/business-verification` - status,
  per-document upload) and admin `SellersPage` (`/admin/sellers-kyc` - filterable
  list, document download, approve/reject/request-resubmission/suspend/reinstate);
  previously `Pending · Phase 3` navigation items are now live.
- Decisions: D-10 resolved - KYC document list is PAN + GST certificate + business
  registration proof; verification is manual Super Admin review only (no
  third-party provider approved). Retention period remains open (D-11).
- Verified end-to-end against the real stack (not mocks): registered a seller via
  curl and in a live browser, uploaded all three documents (auto-submitted for
  review), confirmed the private file is not served under `/media/` and streams
  byte-for-byte only through the audited admin download endpoint, approved via the
  Super Admin portal, and exercised suspend/reinstate and reject/resubmission.
  **ClamAV is not installed in this local macOS environment** (confirmed: no
  `clamd`/`clamscan`/`freshclam` binaries, no Homebrew package); uploads here are
  honestly marked `skipped_dev`, never `clean` - `MALWARE_SCAN_ENABLED` defaults to
  on and production refuses to start with it off, so real scanning only needs a
  clamd daemon (e.g. Docker) to be exercised, with no code change.

### Added - Phase 2 (identity and access management)
- Backend: customer/seller self-registration (`auth/register/`) creating the user and its owning
  organisation in one transaction; `EmailOTP` model and service for email verification and
  password reset (6-digit, hashed, single-use, rate-limited); `auth/email/verify/request|confirm/`,
  `auth/password/reset/request|confirm/`, `auth/password/change/`; `auth/me/` now supports `PATCH`
  for the caller's own `full_name`; `auth/admin/users/` Super Admin read-only account directory;
  `OrganizationProfile` (GST, PAN, registered/billing address) with `organizations/{id}/profile/`
  (owner/Super-Admin-only GET/PUT, 404 for non-members); async OTP/registration email via a new
  Celery task.
- Frontend: `RegisterPage`, `ForgotPasswordPage`, `ResetPasswordPage`, portal `AccountPage`
  (email verification, profile, change password, business profile) and admin `CustomersPage`;
  previously `Pending · Phase 2` navigation items are now live.
- Decisions: D-12 resolved (single `super_admin` role retained; granular roles deferred); admin
  MFA explicitly deferred by instruction (admin login stays password-only).

### Added - Phase 0 (requirements and architecture)
- Product, functional and non-functional requirements; business workflows (Mermaid); open business decision register.
- System architecture, ADRs, folder structure, ERD and data dictionary, API standards.
- Threat model, security checklist, role-permission matrix, testing strategy.
- Implementation roadmap (Phases 0-15) and project status tracking.

### Added - Phase 1 (foundation and DevOps)
- Django 5.2 LTS / DRF backend: `core`, `accounts`, `organizations`, `audit` apps; cookie-JWT authentication with refresh rotation, CSRF, lockout and throttling; RBAC permission classes; organization isolation; append-only audit log; public ID sequences; platform settings; upload validation; structured redacted logging with request IDs; uniform error envelope; health/readiness; OpenAPI docs; Prometheus metrics; Celery + Beat configuration.
- React 19 / Vite / Tailwind v4 frontend: design system, auth layout, login, protected routes, three portal shells with role-based navigation, loading/empty/error states, error boundary, 403/404 pages, RTK Query client with CSRF + single-flight refresh.
- Docker (backend, edge), Compose (dev, production, optional monitoring), Nginx (bootstrap + HTTPS templates), Prometheus/Grafana config.
- CI (backend, frontend, infrastructure), weekly security workflow, **disabled** production deploy workflow (OIDC + SSM).
- AWS CloudFormation drafts (EC2 stack, GitHub OIDC role) - not provisioned; EC2 init/deploy/backup/restore/rollback scripts.
- Pre-commit hooks, Makefile, issue/PR templates, SECURITY.md, CONTRIBUTING.md, CLAUDE.md, AGENTS.md.
