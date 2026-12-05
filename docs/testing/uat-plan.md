# User Acceptance Testing (UAT) Plan

**Status: drafted in Phase 15 prep; not yet executed.** UAT requires a deployed staging or
production environment with real client testers - neither exists yet (blocked on D-17: AWS
account/region/budget; D-21: whether a staging environment is provisioned before
production). This plan is the checklist to run once that environment exists.

## 1. Purpose and entry criteria
UAT confirms the system meets the client's actual business needs, as distinct from the
automated test suites (which confirm the code does what the code was written to do). Entry
criteria before scheduling UAT:
- A deployed environment reachable by the client's named testers (staging if D-21 approves
  one, otherwise a production environment with no real customer traffic yet).
- Phase 0-14 automated gates green (see `docs/project-status.md`'s "Test and quality
  results").
- Synthetic test accounts seeded for each role (`seed_dev_users` or an equivalent UAT seed
  command) - **UAT must never use real customer data** (CLAUDE.md: synthetic data only).
- This plan reviewed and the scenario list below agreed with the client.

## 2. Testers and roles
| Tester role | Portal(s) | Who |
|---|---|---|
| Customer tester | Customer | client-nominated, or a stand-in if unavailable |
| Seller tester | Seller | client-nominated, or a stand-in |
| Admin tester | Super Admin | the client's designated platform operator |

Each tester gets a dedicated synthetic account, never a shared login (so audit-log
traceability during UAT matches production usage).

## 3. Scenario checklist
Each row is pass/fail with a note field for defects found. Re-run failed scenarios after a
fix before sign-off.

### Customer portal
- [ ] Register, verify email via OTP, log in, log out.
- [ ] Complete organisation business profile (GST/PAN/address).
- [ ] Browse the catalog, filter by category/grade; submit an RFQ (Booking Mode A).
- [ ] Browse sellers directly and submit a requirement to a chosen seller (Booking Mode B).
- [ ] Compare quotations received for an RFQ; approve one.
- [ ] Confirm an order forms from the approved quotation; view its status history.
- [ ] Pay for an order (dev-stub path, since no real Razorpay credentials exist yet - see
  known limitations).
- [ ] Track dispatch/delivery; confirm receipt.
- [ ] Leave a review on a completed order.
- [ ] Raise a complaint on a delivered/completed order.
- [ ] Message the seller through the admin-mediated thread; confirm no seller contact
  detail (phone/email) is ever visible.
- [ ] Receive in-app/email notifications for the key status changes.

### Seller portal
- [ ] Register, submit KYC documents, see the application move to Super Admin review.
- [ ] Create/edit a listing against the canonical catalog; see admin-approval gating.
- [ ] Adjust stock via the inventory ledger.
- [ ] Receive an admin-assigned RFQ; accept or reject it.
- [ ] Submit a quotation (with a revision) against an assigned/selected requirement.
- [ ] Dispatch a confirmed order; mark in-transit, delivered.
- [ ] View KPI dashboard and export an orders CSV.
- [ ] Respond to a customer complaint through the admin-mediated channel.

### Super Admin portal (React console)
- [ ] Review and approve/reject a seller's KYC application.
- [ ] Approve/reject a new seller listing.
- [ ] Assign an RFQ to one or more sellers (Mode A); monitor a customer-selected request
  (Mode B); reassign/cancel/escalate.
- [ ] Review and share a quotation with the customer.
- [ ] Confirm a payment manually (dev-stub path) and verify commission/invoice generation.
- [ ] Mark a seller payout as paid.
- [ ] Monitor dispatch/delivery; override a stuck shipment.
- [ ] Moderate a review (hide/unhide); resolve a complaint/dispute.
- [ ] View the platform KPI dashboard; export an orders CSV; view the audit log and filter
  it; edit a generic platform setting.
- [ ] Confirm every cross-tenant view that should return 404 does (spot-check with two
  different test organisations).

### Cross-cutting
- [ ] Confirm a customer never sees a seller's phone/email/bank details, and vice versa, at
  any point in the flow above.
- [ ] Confirm public IDs (`CUxxxxx`/`SLxxxx`/`ORD-...`/`RFQ-...`/`QT-...`) are what each
  party sees of the other, never an internal UUID.
- [ ] Mobile responsiveness: repeat at least the customer RFQ flow and the admin RFQ
  assignment flow on a phone-width viewport.
- [ ] Error states: submit invalid input on at least one form per portal; confirm a clear,
  non-technical error message, not a stack trace.

## 4. Defect severity and exit criteria
| Severity | Definition | Exit requirement |
|---|---|---|
| Blocker | Data loss, privacy leak (D-05 violation), security issue, cannot complete a core flow | Zero open blockers |
| Major | Core flow works but with a significant defect/workaround needed | Client and Super Admin sign off on each open major defect explicitly |
| Minor | Cosmetic, non-blocking | Logged for a post-launch fix; does not block go-live |

UAT sign-off requires a written acknowledgement from the client (email or ticket is
sufficient) naming the environment and commit/release tested, before `docs/project-status.md`
can honestly mark Phase 15 as UAT-complete.

## 5. What this plan does not cover
- Load/concurrency testing - separate deliverable, `backend/locust/`, still **NOT RUN**
  (needs a real Linux deployment target; see Phase 14 in `docs/project-status.md`).
- Independent penetration testing - separate deliverable, still **NOT RUN** (needs an
  independent third party).
- Automated regression testing - covered by the existing pytest/Vitest/Playwright suites,
  not duplicated here.
