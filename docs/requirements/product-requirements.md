# Product Requirements

Project: **Plastic Raw Material B2B Marketplace** (`plastic-b2b-marketplace`) · Developer: Innovative AI Solutions · Status: Phase 0 baseline

## 1. Business objective

A centralised, multi-vendor B2B marketplace where industrial customers buy plastic raw materials from **verified sellers** through a **quotation-driven procurement process**, with the platform (Super Admin) retaining control of the whole transaction and of all identity/contact information.

Supported parties: raw-material manufacturers, industrial buyers, suppliers, distributors, dealers, wholesalers, recycled-material suppliers, manufacturing companies.

Delivery form: a responsive **web** platform. No native Android/iOS apps.

## 2. Portals

| Portal | Audience | Core purpose |
|---|---|---|
| Customer Portal | Industrial buyers | Discover materials/sellers, raise RFQs, compare and approve quotations, pay, track orders, support, reviews |
| Seller Portal | Verified sellers | Onboarding/KYC, listings, stock, respond to requests, quote, fulfil and dispatch, reports |
| Super Admin Portal | Platform operator | Central control: approvals, assignment, quotation review, orders, payments, disputes, commission, analytics, audit, settings |

Each portal is independently secured (separate role checks, navigation and APIs). Django Admin is retained only for restricted technical administration; the React Super Admin Portal is the business console.

## 3. Principal capabilities (full product)

**Customer**: registration/login, email verification + OTP, individual and business profiles, GST/billing details, material browsing/search/filters, technical specs, verified-seller discovery, ratings, price/MOQ visibility as permitted, RFQ submission, admin-assisted or self-selected seller, quotation comparison/approval/rejection, order confirmation, payment status, tracking, delivery status, invoices, complaints/tickets, verified reviews, notifications, history.

**Seller**: registration/login, business profile, approval/onboarding, business verification, KYC (advanced scope), GST/registration details, listings, grades/specs, MOQ, pricing, stock, receive requirements, accept/reject assignments, quotation prepare/revise, order management, dispatch/delivery updates, sales reports, notifications, commission reports (advanced), verified reviews.

**Super Admin**: KPI dashboard, customer/seller management, verification/KYC, catalog (categories, products, grades) and listing approval, requirement/RFQ management, manual (and later rules-based) seller assignment, single/multiple assignment, acceptance monitoring, quotation review/forwarding, order/payment/dispatch/delivery monitoring, cancellation and disputes, complaints, commission configuration/reports, communication controls, notifications, roles/permissions, audit logs, analytics, exports, settings.

## 4. Catalog scope

Configurable (never hard-coded) polymer categories including HDPE, LDPE, LLDPE, PP, PVC, PET, ABS, PS, HIPS, GPPS, Nylon, Polycarbonate, EVA, engineering plastics, recycled/virgin granules, masterbatch, additives and other configurable types. Attributes (polymer type, grade, brand, manufacturer, origin, virgin/recycled, colour, MFI, density, application, specs, TDS/SDS, packaging, price/kg and per tonne, MOQ, stock, warehouse, lead time, tax) are configurable. **Canonical catalog is separate from seller-specific listings.** All quantities/money use decimals.

## 5. Two booking modes

Both modes reuse the same RFQ, assignment, quotation and order services (see [business-workflow.md](business-workflow.md)).

- **Mode A - Admin-assisted assignment**: customer submits → admin reviews → admin assigns one or more sellers → sellers accept/reject → accepted sellers quote → admin reviews → admin shares approved options → customer approves → order.
- **Mode B - Customer-selected seller**: customer browses approved sellers → selects → submits → admin monitors → seller accepts/rejects → seller quotes → admin reviews → customer approves → order.

## 6. Identity, privacy and platform control (mandatory)

- Public IDs: `CUxxxxx`, `SLxxxx`, `ORD-YYYY-xxxxx`, `RFQ-YYYY-xxxxx`, `QT-YYYY-xxxxx`; secure UUID internal keys.
- Customers and sellers never communicate directly and never see each other's personal phone/email, private contacts, bank details, KYC documents or internal admin notes. Public seller profiles contain only explicitly approved fields.
- Exposure is prevented across serializers, responses, frontend state, search, PDFs, reports, attachments, logs, exports and notifications.
- Minimum legally required delivery/billing/tax details are shared only through authorised workflows; each such exception is documented (see [open-business-decisions.md](open-business-decisions.md)).
- Object-level authorization, RBAC and organization-level isolation; audit trail for every sensitive admin action.

## 7. Out of scope (unless separately approved)

Automated seller payouts, escrow, courier/carrier APIs, ERP integrations, AI recommendations, automated logistics networks, native mobile apps.

## 8. Delivery phases

See [../implementation-roadmap.md](../implementation-roadmap.md). Phase 0 (analysis/architecture) and Phase 1 (foundation) are complete; business modules begin in Phase 2.
