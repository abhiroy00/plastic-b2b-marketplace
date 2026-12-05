# Handover Document

**Status: drafted in Phase 15 prep. The system has not gone live, so this is a template to
complete at actual handover, not a record of a completed handover.** Fill in every `TBD`
before treating this as final.

## 1. What is being handed over
A Django 5.2 / React 19 modular-monolith B2B marketplace (plastic raw materials), Phases
0-14 built and tested in this development environment; Phase 15 (AWS provisioning,
deployment, UAT) not yet executed - see `docs/project-status.md` for the authoritative
current state.

## 2. Repository and access
| Item | Value |
|---|---|
| Repository | `plastic-b2b-marketplace` on GitHub, owner: TBD (depends on D-20: org vs personal account) |
| Branches | `main` (production), `develop` (integration), `feature/*`/`fix/*`/`release/*`/`hotfix/*` |
| Required reviews | `main`/`develop`: PR + "CI passed" status check required; `main` additionally requires 1 approving review |
| Licence/ownership | TBD - see D-19, still open |
| Who holds admin rights on the repo after handover | TBD |

## 3. Infrastructure (once Phase 15 provisions it - fill in then)
| Item | Value |
|---|---|
| AWS account ID | TBD |
| Region | TBD (preferred: `ap-south-1`) |
| EC2 instance ID | TBD |
| Domain / DNS registrar | TBD |
| Elastic IP | TBD |
| S3 backup bucket (if provisioned) | TBD |
| Who holds the AWS root/IAM credentials after handover | TBD - **never share root credentials; the deploy role uses GitHub OIDC, no stored AWS keys** |

## 4. Secrets and credentials
- **No secret is stored in this repository or in any document** - `.env.production` lives
  only on the instance (mode 600) and in the client's own secret manager, never committed
  (`CLAUDE.md`: "no `.env`, keys, credentials or real data committed").
- `DJANGO_SECRET_KEY`, DB password, Razorpay keys, email provider credentials: hand these
  over via the client's own password manager or AWS SSM SecureString, documented at
  handover time in `docs/deployment/environment-variables.md`'s companion (not duplicated
  here).
- Rotate every credential this project's builders had access to immediately after
  handover, as standard practice for any contractor engagement.

## 5. Known limitations at handover (do not let these be forgotten)
- **D-02 tax placeholder**: GST is a single flat configurable percentage, not a real HSN
  rate table; **no tax advisor was consulted**. Must be revisited before relying on
  invoices for actual filings.
- **D-03/D-04 settlement**: manual payout only, no automated escrow/payout integration (by
  design, matches the agreed scope boundary).
- **Razorpay**: only the dev-stub code path has been exercised; no real Razorpay Checkout
  widget has been tested against live credentials.
- **Independent penetration test: NOT RUN.** Required before go-live; must be commissioned
  separately (it cannot be performed by the people who built the system).
- **Linux/Gunicorn load testing: NOT RUN.** Must be executed against the real deployment
  target before go-live; the Locust scenario exists at `backend/locust/` but has never been
  executed.
- **Malware scanning**: the design is fail-closed and ClamAV-based, but no ClamAV daemon
  has been exercised against a real virus sample in this environment; verify once deployed
  (Docker/CI environment only).
- **D-11 data retention/deletion policy**: still open; must be decided before the platform
  holds real user data for any meaningful period.
- **D-05's legal delivery/billing/tax exception list**: a separate open item within the
  resolved D-05 identity-reveal rule; confirm with the client's legal/tax advisor before
  go-live whether any delivery, billing or tax document must break the usual
  customer/seller anonymity.

## 6. Support model after handover
- **On-call / support contact**: TBD - the client must name who responds to production
  incidents once live.
- **Escalation path for a security incident**: TBD.
- **Backup verification cadence**: see `docs/deployment/backup-and-restore.md` - a drill
  should be re-run periodically (suggested: before every major release, and at least
  annually), not only once at go-live.

## 7. Documentation map for whoever takes this over
Read in this order: `CLAUDE.md` (binding project rules) → `docs/project-status.md`
(current, authoritative state) → `AI.md` (a narrative walkthrough for a new AI or
engineer) → `docs/implementation-roadmap.md` → `docs/requirements/open-business-decisions.md`
(every decision still open) → `docs/security/security-checklist.md` →
`docs/deployment/` (this folder: EC2 setup, CI/CD, backup/restore, rollback, release
checklist) → `docs/testing/uat-plan.md`.

## 8. Sign-off
| Role | Name | Date | Signature/confirmation |
|---|---|---|---|
| Client representative | TBD | TBD | TBD |
| Developer representative (Innovative AI Solutions) | TBD | TBD | TBD |

This document is not complete, and the project is not handed over, until every `TBD`
above is filled in and both parties have signed off.
