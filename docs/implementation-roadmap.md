# Implementation Roadmap

Rule: complete and verify one phase, update `docs/project-status.md`, then wait for approval before the next. Phase 0-14 are complete to the extent a single sandboxed environment allows (Phase 14's pen test and Linux load test are honestly NOT RUN). **Phase 15 is PREP-ONLY** (UAT plan, release checklist, handover template drafted; no AWS resource provisioned, no deployment attempted) **- its actual deliverable (a live system) has not been started**, pending D-17/D-19/D-20/D-21 and explicit deployment approval.

| Phase | Scope | Key deliverables | Depends on decisions |
|---|---|---|---|
| **0 - Requirements and architecture** ✅ | Requirements, workflows, architecture, DB design, security model, tech validation, roadmap, decision register | All docs under `docs/` | - |
| **1 - Foundation and DevOps** ✅ (see status for blockers) | Django + React foundations, PostgreSQL/Redis/Celery, auth, RBAC, portal shells, Docker, Git, CI, prepared CD, AWS prep, security/testing foundations | Running app, tests, pipelines, docs | - |
| **2 - Identity and access management** ✅ | Customer/seller registration, email verification + OTP, password reset, business profiles, organization management, account management | Customer/Seller profile models, OTP service | D-12 (resolved); D-11 still open, deferred (Phase 2+) |
| **3 - Seller onboarding and verification** ✅ | Approval workflow, business verification, KYC upload with malware scanning and private storage, seller lifecycle | `sellers` app, ClamAV, document viewer API | D-10 (resolved) |
| **4 - Catalog and inventory** ✅ | Configurable categories/attributes/grades/specs, seller listings, pricing, MOQ, stock ledger, search/filters | `catalog`, `inventory` | D-13, D-15 (resolved) |
| **5 - RFQ and Booking Mode A** ✅ | Requirement submission, admin review, seller assignment, seller responses, tracking, RFQ state machine | `requirements`, `assignments` | **D-05** (partially resolved for this phase's scope) |
| **6 - Booking Mode B** ✅ | Seller discovery/comparison, customer-selected seller, admin monitoring (reusing Phase 5 services) | seller directory API/UI | D-05, D-13 (resolved for this phase's scope) |
| **7 - Quotations** ✅ | Single/multi-seller quotes, versions, admin approval, comparison, customer approval, expiry | `quotations`, Celery expiry | D-06, D-08 (resolved) |
| **8 - Orders** ✅ | Idempotent confirmation, inventory reservation, order state machine, history, cancellation | `orders` | D-07, D-09 |
| **9 - Payments, invoices, commission** ✅ | Razorpay payment (dev-stub pending real credentials), flat configurable GST, ReportLab PDF invoices, flat configurable commission, manual seller payout tracking | `payments` | **D-01..D-04** (resolved) |
| **10 - Dispatch and delivery** ✅ | Shipments, delivery tracking and confirmation, completion | `logistics` | - |
| **11 - Communication and notifications** ✅ | In-app + email, admin-mediated messages, provider interfaces/flags; SMS/WhatsApp when approved | `communications` ✅, `notifications` ✅ | D-16 (resolved) |
| **12 - Ratings, complaints, disputes** ✅ | Verified reviews (auto-published, admin hide/unhide), complaints/disputes (customer or seller raised, admin-mediated resolution) | `reviews` ✅, `complaints` ✅ | **D-14** (resolved) |
| **13 - Advanced admin and analytics** ✅ | KPI dashboards (Recharts), CSV reports/exports, audit log UI, generic settings UI, rules-based matching (suggestion only) | `analytics` ✅ | - |
| **14 - Security, performance, QA** ⚠️ PARTIAL | Security/authorization/privacy re-audit ✅, backup restore drill ✅ (dev-scale), E2E expanded ✅, UI/UX review ✅; pen test ❌ NOT RUN (needs an independent third party) and Linux/Gunicorn load test ❌ NOT RUN (needs Phase 15's deployment target) - both deferred to Phase 15 before go-live | reports, fixes | D-18 (resolved) |
| **15 - Production deployment and UAT** ⚠️ PREP-ONLY | UAT plan ✅ drafted, release checklist ✅ drafted, handover template ✅ drafted, existing CloudFormation/CI-CD re-confirmed (`cfn-lint` clean) ✅; **AWS provisioning, deployment, domain, HTTPS, monitoring, real UAT ❌ NOT STARTED** - blocked on D-17/D-19/D-20/D-21 and explicit deployment approval (no AWS command has been run) | live system | D-17, D-19, D-20, D-21 |

## Standing requirements for every phase
Privacy gate (see security checklist) · tests incl. cross-tenant + privacy · audit of sensitive actions · Decimal money · docs + status + changelog updated · CI green · no production deployment without explicit approval.

## Deferred from Phase 1 (tracked)
Recharts (first used by Phase 13 dashboards; not installed to avoid dead dependency) · Redis `requirepass` review · DB-level audit immutability · Dependabot configuration · baseline load-test execution on Linux · Docker image build/scan runs (need Docker/CI).
