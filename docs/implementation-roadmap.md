# Implementation Roadmap

Rule: complete and verify one phase, update `docs/project-status.md`, then wait for approval before the next. Phase 0-10 are complete; **Phase 11's notification half is done, its `communications` (admin-mediated messaging) half is not built yet - see `docs/project-status.md`. Phase 12 has not been started.**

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
| **11 - Communication and notifications** ⚠ partial | In-app + email, admin-mediated messages, provider interfaces/flags; SMS/WhatsApp when approved | `communications` (not built), `notifications` ✅ | D-16 (resolved) |
| **12 - Ratings, complaints, disputes** | Verified reviews, complaints, dispute resolution, admin intervention | `reviews`, `complaints` | D-14 |
| **13 - Advanced admin and analytics** | KPI dashboards (Recharts), reports/exports, settings UI, rules-based matching | `analytics` | - |
| **14 - Security, performance, QA** | Full security/authorization/privacy testing, pen test, load + concurrency tests, UI/UX review, E2E, **backup restore drill** | reports, fixes | D-18 |
| **15 - Production deployment and UAT** | Approved AWS provisioning, deployment, domain, HTTPS, monitoring, UAT, handover, release docs | live system | D-17, D-19, D-21 |

## Standing requirements for every phase
Privacy gate (see security checklist) · tests incl. cross-tenant + privacy · audit of sensitive actions · Decimal money · docs + status + changelog updated · CI green · no production deployment without explicit approval.

## Deferred from Phase 1 (tracked)
Recharts (first used by Phase 13 dashboards; not installed to avoid dead dependency) · Redis `requirepass` review · DB-level audit immutability · Dependabot configuration · baseline load-test execution on Linux · Docker image build/scan runs (need Docker/CI).
