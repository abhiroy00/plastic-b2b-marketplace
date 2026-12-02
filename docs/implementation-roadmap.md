# Implementation Roadmap

Rule: complete and verify one phase, update `docs/project-status.md`, then wait for approval before the next. Phase 0-1 are complete; **Phase 2 has not been started.**

| Phase | Scope | Key deliverables | Depends on decisions |
|---|---|---|---|
| **0 - Requirements and architecture** ✅ | Requirements, workflows, architecture, DB design, security model, tech validation, roadmap, decision register | All docs under `docs/` | - |
| **1 - Foundation and DevOps** ✅ (see status for blockers) | Django + React foundations, PostgreSQL/Redis/Celery, auth, RBAC, portal shells, Docker, Git, CI, prepared CD, AWS prep, security/testing foundations | Running app, tests, pipelines, docs | - |
| **2 - Identity and access management** | Customer/seller registration, email verification + OTP, password reset, business profiles, organization management, admin permissions, account management, admin MFA | Customer/Seller profile models, OTP service, granular roles | D-11, D-12 |
| **3 - Seller onboarding and verification** | Approval workflow, business verification, KYC upload with malware scanning and private storage, seller lifecycle | `sellers` app, ClamAV, document viewer API | D-10 |
| **4 - Catalog and inventory** | Configurable categories/attributes/grades/specs, seller listings, pricing, MOQ, stock ledger, search/filters | `catalog`, `inventory` | D-13, D-15 |
| **5 - RFQ and Booking Mode A** | Requirement submission, admin review, seller assignment, seller responses, tracking, RFQ state machine | `requirements`, `assignments` | **D-05** |
| **6 - Booking Mode B** | Seller discovery/comparison, customer-selected seller, admin monitoring (reusing Phase 5 services) | seller directory API/UI | D-05, D-13 |
| **7 - Quotations** | Single/multi-seller quotes, versions, admin approval, comparison, customer approval, expiry | `quotations`, Celery expiry | D-06, D-08 |
| **8 - Orders** | Idempotent confirmation, inventory reservation, order state machine, history, cancellation | `orders` | D-07, D-09 |
| **9 - Payments, invoices, commission** | Manual payment status, Razorpay (webhooks), tax engine, ReportLab PDF invoices, commission, reconciliation, refunds tracking | `payments`, `invoices`, `commissions` | **D-01..D-04** |
| **10 - Dispatch and delivery** | Shipments, delivery tracking and confirmation, completion | `logistics` | - |
| **11 - Communication and notifications** | In-app + email, admin-mediated messages, provider interfaces/flags; SMS/WhatsApp when approved | `communications`, `notifications` | D-16 |
| **12 - Ratings, complaints, disputes** | Verified reviews, complaints, dispute resolution, admin intervention | `reviews`, `complaints` | D-14 |
| **13 - Advanced admin and analytics** | KPI dashboards (Recharts), reports/exports, settings UI, rules-based matching | `analytics` | - |
| **14 - Security, performance, QA** | Full security/authorization/privacy testing, pen test, load + concurrency tests, UI/UX review, E2E, **backup restore drill** | reports, fixes | D-18 |
| **15 - Production deployment and UAT** | Approved AWS provisioning, deployment, domain, HTTPS, monitoring, UAT, handover, release docs | live system | D-17, D-19, D-21 |

## Standing requirements for every phase
Privacy gate (see security checklist) · tests incl. cross-tenant + privacy · audit of sensitive actions · Decimal money · docs + status + changelog updated · CI green · no production deployment without explicit approval.

## Deferred from Phase 1 (tracked)
Recharts (first used by Phase 13 dashboards; not installed to avoid dead dependency) · Redis `requirepass` review · DB-level audit immutability · Dependabot configuration · baseline load-test execution on Linux · Docker image build/scan runs (need Docker/CI).
