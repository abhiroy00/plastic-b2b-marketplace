# Open Business Decisions

Nothing below has been assumed in code. Each item blocks or shapes the listed phase. **Owner** = who must decide (client unless stated). Update this register as decisions are made.

| # | Decision | Why it matters | Blocks | Status |
|---|---|---|---|---|
| D-01 | **Invoicing model**: does the platform invoice the customer (marketplace-as-seller / agent) or does each seller invoice? | Determines GST treatment, invoice PDF content, and what customer/seller details must appear | Phase 9 | Open |
| D-02 | **Tax obligations** (GST rates by polymer HSN, TCS/TDS on marketplace sales, place-of-supply) | Tax engine rules; legal liability | Phase 9 | Open - needs tax advisor |
| D-03 | **Payment settlement model** (funds flow, who holds money, payout timing). Automated payouts/escrow are out of scope | Razorpay configuration, reconciliation, commission accounting | Phase 9 | Open |
| D-04 | **Commission** structure (percentage vs fixed, per category/seller, when charged) | Commission records and reports | Phase 9 | Open |
| D-05 | **Which identity details are shown to whom, and when** (e.g., seller legal name after order confirmation?) Required-by-law delivery/billing/tax exceptions list | Core privacy rule; serializers, PDFs, notifications | Phases 5-10 | Open - **must be documented before Phase 5** |
| D-06 | Seller anonymity in quotations: seller **public ID/display name** vs fully anonymous options | Quotation comparison UX | Phase 7 | Open |
| D-07 | Cancellation and refund policy per order stage; who bears costs | State machine, refunds | Phase 8-9 | Open |
| D-08 | Quotation validity period defaults and auto-expiry behaviour | Celery Beat jobs | Phase 7 | Open |
| D-09 | Credit/advance/COD terms: is payment required before processing? | Order state `PaymentPending -> Processing` rule | Phase 8-9 | Open |
| D-10 | KYC document list, retention period, who may view, verification method (manual vs third-party) | Phase 3 data model; DPDP obligations | Phase 3 | Open |
| D-11 | Data retention and deletion rules (users, RFQs, audit logs, documents) | Retention tasks; legal compliance | Phase 2+ | Open |
| D-12 | Admin role granularity (support, finance, catalog manager, ...) | RBAC matrix | Phase 2 | Open |
| D-13 | Which seller listings are visible to anonymous visitors; price/MOQ visibility rules | Public catalog API | Phase 4 | Open |
| D-14 | Review eligibility and moderation policy | Reviews | Phase 12 | Open |
| D-15 | Unit conventions (kg vs MT canonical unit), rounding rules, minimum packaging units | Decimal arithmetic, pricing | Phase 4 | Open |
| D-16 | Email provider (SES vs other), sender domain, SMS/WhatsApp provider and budget | Communication phase | Phase 11 | Open |
| D-17 | Production domain name, AWS account/region approval (preferred ap-south-1), budget | Deployment | Phase 15 | Open |
| D-18 | Backup requirements (RPO/RTO), off-instance backup (S3/EBS snapshots) and associated cost | Backup design | Phase 14-15 | Open |
| D-19 | **Licence/ownership**: terms under which the client may use/own the code. No open-source licence applied | Repository licensing | Handover | Open |
| D-20 | GitHub organisation vs personal account for the repository | Repo ownership, branch protection availability | Now | Open - repo not yet created (see project status) |
| D-21 | Staging environment: needed before production? (single-EC2 plan has none) | Release risk | Phase 15 | Open |
