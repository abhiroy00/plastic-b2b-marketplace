# Functional Requirements

IDs are stable references for traceability. **Status** shows delivery against the roadmap: ✅ done in Phase 1, ⏳ planned phase.

## FR-AUTH Identity and access

| ID | Requirement | Phase | Status |
|---|---|---|---|
| FR-AUTH-01 | Email + password login with HttpOnly JWT cookies, refresh rotation, revocation on logout | 1 | ✅ |
| FR-AUTH-02 | Roles: customer, seller, super_admin; role-gated portal APIs | 1 | ✅ |
| FR-AUTH-03 | Unique public IDs (CU/SL/AD sequences) | 1 | ✅ |
| FR-AUTH-04 | Customer and seller self-registration | 2 | ✅ |
| FR-AUTH-05 | Email verification and email OTP; password reset | 2 | ✅ |
| FR-AUTH-06 | SMS OTP behind feature flag | 11/adv. | ⏳ |
| FR-AUTH-07 | Admin account management (profile, password); granular admin roles deferred (D-12) | 2 | ✅ (partial, see D-12) |
| FR-ORG-01 | Organizations + memberships with tenant isolation | 1 (foundation) | ✅ |
| FR-ORG-02 | Business profile, GST, addresses, billing details | 2 | ✅ |

## FR-SELL Seller lifecycle
| FR-SELL-01 | Seller approval workflow, business verification, KYC upload (private storage, malware scan) | 3 | ✅ |
|---|---|---|---|
| FR-SELL-02 | Seller account lifecycle (suspend, reinstate) with audit | 3 | ✅ |

## FR-CAT Catalog and inventory
| FR-CAT-01 | Configurable categories, polymer types, attributes, grades, specs, TDS/SDS | 4 | ✅ |
|---|---|---|---|
| FR-CAT-02 | Seller listings (price/kg, price/MT, MOQ, packaging, lead time, tax), admin approval | 4 | ✅ |
| FR-CAT-03 | Inventory with transaction ledger; reservation | 4/8 | ✅ (ledger done; order-driven reservation lands in Phase 8) |
| FR-CAT-04 | Search and filters (category, grade, MFI, price, location) with server-side pagination | 4 | ✅ |

## FR-RFQ / FR-QT / FR-ORD Transaction flow
| FR-RFQ-01 | Requirement/RFQ submission and tracking (Mode A) | 5 | ✅ |
|---|---|---|---|
| FR-RFQ-02 | Admin review, single/multiple seller assignment, reassign/escalate/cancel | 5 | ✅ |
| FR-RFQ-03 | Seller accept/reject with reason | 5 | ✅ |
| FR-RFQ-04 | Seller discovery/comparison and customer-selected seller (Mode B) | 6 | ✅ |
| FR-QT-01 | Quotations with line items and versions; expiry | 7 | ✅ |
| FR-QT-02 | Admin review/approve/forward; customer comparison and approval | 7 | ✅ |
| FR-ORD-01 | Idempotent order creation from approved quotation with inventory reservation | 8 | ✅ |
| FR-ORD-02 | Central state machine with status history, cancellation | 8 | ✅ |
| FR-LOG-01 | Dispatch, shipment records, delivery confirmation, completion | 10 | ✅ |

## FR-PAY Payments and finance
| FR-PAY-01 | Payment transaction record (`Payment`) with status (`created -> paid`/`failed`), idempotent creation/confirmation | 9 | ✅ |
|---|---|---|---|
| FR-PAY-02 | Razorpay order creation and payment confirmation (feature-flagged; dev-stub when no real credentials, as in this environment); signature verification path written for when real credentials are configured | 9 | **PARTIAL** - a Razorpay webhook receiver was not built (confirmation is client-driven only); never exercised against the real Razorpay API |
| FR-PAY-03 | Flat, configurable GST calculation (Decimal) and PDF invoices (ReportLab) ✅; flat, configurable commission charged at payment confirmation ✅; manual seller payout tracking ✅ | 9 | **PARTIAL** - reconciliation and refund tracking not built (out of scope per the current scope boundary - no automated payouts/escrow) |

## FR-COM Communication
| FR-COM-01 | In-app + email notifications, message history, admin-mediated messaging | 11 | ✅ |
|---|---|---|---|
| FR-COM-02 | SMS, real-time messaging, WhatsApp via provider interfaces and flags | adv. | ⏳ |

## FR-QA Reviews, complaints, disputes
| FR-QA-01 | Verified order reviews (completed orders only, auto-published, admin hide/unhide); complaints/disputes (customer or seller raised, delivered/completed orders only, admin-mediated resolution) | 12 | ✅ |
|---|---|---|---|

## FR-ADM Super Admin
| FR-ADM-01 | KPI dashboards (Recharts), CSV reports/exports, configurable settings UI, rules-based matching (eligible-seller suggestion with a stock-sufficiency signal, admin still assigns manually) | 13 | ✅ |
|---|---|---|---|
| FR-ADM-02 | Audit log of sensitive actions (append-only) | 1 (foundation) | ✅ |
| FR-ADM-03 | Platform settings model with admin-configurable values | 1 (model) | ✅ |

## FR-PRIV Privacy (cross-cutting, every phase)
| FR-PRIV-01 | No cross-party exposure of phone/email/bank/KYC/admin notes in any output channel | all | ⏳ enforced per feature |
|---|---|---|---|
| FR-PRIV-02 | Each documented legal/operational exception is recorded and reviewed | all | ⏳ |
