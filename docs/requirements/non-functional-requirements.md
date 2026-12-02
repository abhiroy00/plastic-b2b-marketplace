# Non-Functional Requirements

Targets are **engineering goals to be validated**, not guarantees.

| ID | Area | Requirement | Verification |
|---|---|---|---|
| NFR-01 | Performance | Simple read API p95 < 300 ms; standard write API p95 < 500 ms under the documented baseline workload (see [testing-strategy](../testing/testing-strategy.md)) | Locust baseline, recorded with environment specs |
| NFR-02 | Performance | Long-running work (PDFs, emails, reports) runs asynchronously in Celery | Code review + tests |
| NFR-03 | Performance | No unbounded list queries; server-side pagination (max page size 100) | Pagination test; review checklist |
| NFR-04 | Performance | No N+1 on critical endpoints (`select_related`/`prefetch_related`) | `django_assert_max_num_queries` tests |
| NFR-05 | Scalability | Modular monolith; stateless web tier; Redis cache; vertical scaling first; path to split DB/worker later | Architecture review |
| NFR-06 | Availability | Single EC2 instance: **single point of failure is accepted** for the initial deployment; health/readiness probes, restart policies, graceful shutdown, backups | Documented in [system-architecture](../architecture/system-architecture.md) |
| NFR-07 | Reliability | Idempotent tasks and webhooks, retry with exponential backoff, atomic transactions, DB constraints | Tests (Phase 8-9) |
| NFR-08 | Security | OWASP Top 10 controls; see [threat-model](../security/threat-model.md), [checklist](../security/security-checklist.md) | Tests + scans + independent review before go-live |
| NFR-09 | Privacy | Opposite-party contact/KYC/bank data never exposed | Per-feature privacy tests |
| NFR-10 | Data integrity | Decimal arithmetic for money/quantity; UTC storage; configurable display TZ (default Asia/Kolkata); INR default | Model/service tests |
| NFR-11 | Observability | Structured JSON logs with request IDs, redaction, Prometheus metrics, Grafana dashboards (optional profile) | Tests + runtime check |
| NFR-12 | Maintainability | Ruff, ESLint, Prettier, type hints on business logic, ≥85% meaningful coverage (higher for auth) | CI |
| NFR-13 | Reproducibility | Hash-pinned Python lock, `package-lock.json`, pinned container tags and Action SHAs | CI |
| NFR-14 | Recoverability | Daily DB + media backups, tested restore procedure, application rollback separate from DB rollback | Phase 14 restore drill |
| NFR-15 | Accessibility/UX | Responsive (desktop-first), keyboard-accessible, labelled controls, clear loading/empty/error states | Component tests + UI review |
| NFR-16 | Browser support | Current evergreen browsers (Chrome, Edge, Firefox, Safari) | E2E smoke on Chromium; broader in Phase 14 |
| NFR-17 | Compliance | Data-protection and tax/invoice obligations to be confirmed with the client before payment/KYC go-live | [open-business-decisions](open-business-decisions.md) |
| NFR-18 | Cost | Initial footprint fits one modest EC2 instance; monitoring is an optional profile | Resource limits in compose |
