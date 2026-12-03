# Changelog

Format: [Keep a Changelog](https://keepachangelog.com), Conventional Commits, SemVer once released.

## [Unreleased]

### Security
- Backend image: apply Debian security updates and remove pip from the runtime image (fixes the HIGH findings from the first CI Trivy scan).
- Edge image: move from `nginx:1.28-alpine` to `nginx:1.30-alpine` and apply Alpine security updates.

### Added - Phase 0 (requirements and architecture)
- Product, functional and non-functional requirements; business workflows (Mermaid); open business decision register.
- System architecture, ADRs, folder structure, ERD and data dictionary, API standards.
- Threat model, security checklist, role-permission matrix, testing strategy.
- Implementation roadmap (Phases 0-15) and project status tracking.

### Added - Phase 1 (foundation and DevOps)
- Django 5.2 LTS / DRF backend: `core`, `accounts`, `organizations`, `audit` apps; cookie-JWT authentication with refresh rotation, CSRF, lockout and throttling; RBAC permission classes; organization isolation; append-only audit log; public ID sequences; platform settings; upload validation; structured redacted logging with request IDs; uniform error envelope; health/readiness; OpenAPI docs; Prometheus metrics; Celery + Beat configuration.
- React 19 / Vite / Tailwind v4 frontend: design system, auth layout, login, protected routes, three portal shells with role-based navigation, loading/empty/error states, error boundary, 403/404 pages, RTK Query client with CSRF + single-flight refresh.
- Docker (backend, edge), Compose (dev, production, optional monitoring), Nginx (bootstrap + HTTPS templates), Prometheus/Grafana config.
- CI (backend, frontend, infrastructure), weekly security workflow, **disabled** production deploy workflow (OIDC + SSM).
- AWS CloudFormation drafts (EC2 stack, GitHub OIDC role) - not provisioned; EC2 init/deploy/backup/restore/rollback scripts.
- Pre-commit hooks, Makefile, issue/PR templates, SECURITY.md, CONTRIBUTING.md, CLAUDE.md, AGENTS.md.
