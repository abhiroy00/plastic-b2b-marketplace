# Security Policy

## Reporting a vulnerability
**Do not open a public issue.** Report privately to the project owner at Innovative AI Solutions (use GitHub's *Report a vulnerability* private advisory on this repository once it exists, or the contact agreed with the client). Include affected component, reproduction steps and impact. Never include real customer data or live credentials.

Target response: acknowledgement within 3 business days; triage and remediation plan within 10 business days (to be confirmed with the client).

## Scope and posture
Phase 1 is a foundation. Security controls are documented in `docs/security/` (threat model, checklist, role matrix). **No independent security audit or penetration test has been performed**; one is required before production go-live (Phase 14-15).

## Handling secrets
- Never commit `.env` files, keys, tokens, AWS credentials or customer data. Pre-commit and CI run Gitleaks.
- If a secret is exposed: revoke/rotate it immediately, then remove it from history with the owner's approval.

## Supported versions
Only the `main` branch (production) and `develop` receive security fixes.
