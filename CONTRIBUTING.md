# Contributing

Private project of Innovative AI Solutions. Read `CLAUDE.md` (rules) and `docs/project-status.md` (state) first.

## Branches
`main` production · `develop` integration · `feature/<topic>` · `fix/<topic>` · `release/<x.y.z>` · `hotfix/<topic>`. Open pull requests into `develop` (hotfixes into `main` and back-merged). Squash or rebase to keep history readable.

## Commits
[Conventional Commits](https://www.conventionalcommits.org): `feat(auth): ...`, `fix(orders): ...`, `docs: ...`, `test`, `refactor`, `ci`, `build`, `chore`. Enforced by the `commit-msg` pre-commit hook.

## Setup
```bash
pip install pre-commit && pre-commit install && pre-commit install --hook-type commit-msg
```
Then follow the local commands in `CLAUDE.md`.

## Pull requests
Use the template. Required: green **CI passed**, tests for new behaviour (incl. authorization and privacy), docs/status/changelog updated, no secrets. Reviewers check the privacy rules explicitly.

## Ownership and licence
All rights reserved by Innovative AI Solutions (see `LICENSE`). Do not add third-party code without checking its licence; do not apply an open-source licence without written approval.
