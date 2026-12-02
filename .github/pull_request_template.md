## Summary
<!-- What changed and why. Link the roadmap phase / issue. -->

## Type
- [ ] feat  - [ ] fix  - [ ] refactor  - [ ] docs  - [ ] test  - [ ] ci/build  - [ ] chore

## Checklist (Definition of Done)
- [ ] Follows the architecture and privacy rules in `CLAUDE.md` (no contact/KYC/bank data exposed across parties)
- [ ] Tests added/updated; backend and frontend suites pass locally
- [ ] Authorization covered (role, object-level, organisation isolation) where relevant
- [ ] Money/quantities use `Decimal`; state changes go through the central state machine
- [ ] Migrations are forward-safe and reviewed (no destructive change without a plan)
- [ ] No secrets, `.env` files, real customer data or PII in code, tests, logs or fixtures
- [ ] Docs updated (`docs/`, `docs/project-status.md`, `CHANGELOG.md`)
- [ ] CI is green (lint, tests, security, container scans)

## Security / privacy impact
<!-- New endpoints, serializers, exports, logs, notifications: what can each role see? -->

## Deployment notes
<!-- Migrations, env vars, backfills, rollback considerations. -->
