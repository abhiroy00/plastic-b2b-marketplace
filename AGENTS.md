# AGENTS.md

Instructions for any AI coding agent working in this repository.

1. **Read `CLAUDE.md` and `docs/project-status.md` first.** They are authoritative for scope, stack, privacy rules and current status.
2. Implement only the phase the user has approved (see `docs/implementation-roadmap.md`). Currently: Phase 0-1 complete; wait for explicit instruction before Phase 2.
3. Never commit secrets, `.env` files, real customer data or production data. Use synthetic data (`@example.test`).
4. Never weaken or skip tests, linters, or security scans to make CI pass; report failures honestly.
5. Do not provision AWS resources, enable `PRODUCTION_DEPLOY_ENABLED`, or deploy without explicit approval.
6. Preserve the privacy rules: no cross-party exposure of contact, KYC, bank or admin-note data in any output channel.
7. After each completed task update `docs/project-status.md` and `CHANGELOG.md`; mark unverified work BLOCKED or FAILED, never "done".
8. Run before finishing: `cd backend && ruff check . && ruff format --check . && pytest --cov` and `cd frontend && npm run lint && npm run typecheck && npm run test && npm run build`.
