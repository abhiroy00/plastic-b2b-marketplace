# System Architecture

## 1. Style

**Modular monolith**: one Django project, separate Django apps with explicit boundaries, a versioned REST API (`/api/v1/`) consumed by one React SPA that contains three portal shells. No microservices (see [ADR-001](architecture-decisions.md)).

## 2. Runtime view (production, single EC2 instance)

```mermaid
flowchart LR
    U[Browser<br/>React SPA] -->|HTTPS 443| N
    subgraph EC2["Single EC2 instance (Ubuntu LTS, Docker Compose)"]
      N[Nginx<br/>TLS, static SPA, rate limits, headers]
      N -->|/api/*| B[Gunicorn + Django + DRF]
      N -->|/static/| S[(static volume)]
      B --> PG[(PostgreSQL<br/>EBS volume)]
      B --> R[(Redis<br/>cache + broker)]
      W[Celery worker] --> PG
      W --> R
      BE[Celery Beat] --> R
      B --> M[(media / private_media volumes)]
      subgraph MON["optional profile: monitoring"]
        P[Prometheus] --> B
        P --> NE[node / postgres / redis / celery exporters]
        G[Grafana<br/>127.0.0.1 only]
        G --> P
      end
    end
    ADM[Admin via AWS SSM<br/>port-forward / session] -.-> G
    GH[GitHub Actions] -->|OIDC + SSM RunCommand| EC2
```

Only Nginx publishes ports (80 for ACME/redirect, 443). PostgreSQL, Redis, Prometheus and the app containers have **no published ports**; Grafana binds to `127.0.0.1` and is reached through an SSM port-forward.

## 3. Request flow and cross-cutting concerns

```mermaid
sequenceDiagram
    participant B as Browser
    participant N as Nginx
    participant D as Django
    B->>N: HTTPS request (cookies)
    N->>D: proxy + X-Request-ID, X-Forwarded-*
    D->>D: RequestID mw -> CSRF -> CookieJWT auth -> permission class
    D->>D: thin view -> service/selector -> ORM (PostgreSQL)
    D-->>N: JSON, uniform error envelope, security headers, X-Request-ID
    N-->>B: response
```

- **Auth**: short-lived access JWT (15 min) + rotating refresh JWT (7 days) in HttpOnly SameSite=Lax cookies; refresh tokens blacklisted on rotation/logout; CSRF token required for state-changing cookie-authenticated requests; never in `localStorage`.
- **Errors**: single envelope `{"error": {code, message, details, request_id}}`.
- **Logging**: JSON lines with correlation ID and a redaction filter (secrets, tokens, emails).
- **Config**: environment variables only; production settings refuse unsafe values.

## 4. Backend module map

| App | Phase | Responsibility |
|---|---|---|
| `core` | 1 ✅ | Base models, public-ID sequences, platform settings, middleware, logging, exceptions, pagination, permissions, upload validation, health/portal probes, Celery tasks |
| `accounts` | 1 ✅ | User model (email login, role, public ID), cookie-JWT authentication, login lockout, auth endpoints |
| `organizations` | 1 ✅ | Organizations, memberships, tenant-isolation selector |
| `audit` | 1 ✅ | Append-only audit log |
| `customers`, `sellers` | 2-3 | Profiles, KYC, onboarding |
| `catalog`, `inventory` | 4 | Canonical catalog, seller listings, stock ledger |
| `requirements`, `assignments` | 5-6 | RFQs, assignment, Mode A/B services |
| `quotations` | 7 | Quotations, versions, expiry |
| `orders` | 8 | Orders, state machine, reservation |
| `payments`, `invoices`, `commissions` | 9 | Payments, Razorpay, tax, PDFs, commission |
| `logistics` | 10 | Shipments, delivery |
| `communications`, `notifications` | 11 | Providers, threads, notifications |
| `reviews`, `complaints` | 12 | Reviews, complaints, disputes |
| `analytics` | 13 | Dashboards, reports |

Layering inside each app: `models` → `selectors` (read queries, tenant scoping) → `services` (business operations, transactions) → thin `views`/`serializers`. Cross-app calls go through services, not by reaching into another app's models.

## 5. Frontend architecture

- Vite + React 19 + TypeScript, Tailwind CSS v4 with shadcn/ui-style components, Redux Toolkit store, **RTK Query** for all API calls (single `baseQuery` handles cookies, CSRF header, 15 s timeout, single-flight refresh-and-retry).
- Session state is derived from `GET /auth/me/`; nothing is persisted client-side.
- React Router with route-level `lazy()` code splitting; guards (`RequirePortal`) provide UI gating only - **the API enforces authorization**.
- `src/portals/config.ts` defines the three portals and role-based navigation; unbuilt modules are listed as *Pending · Phase N*.

## 6. Deployment topology and limits

All services on one instance means a **single point of failure**: instance failure, AZ outage, disk corruption, or a bad deploy takes the platform down. Mitigations: EBS-encrypted data volume, daily dumps, optional S3/EBS snapshots, health checks with restart policies, scripted rollback, CloudWatch status alarms. Recovery objective is "rebuild from backups" (RTO in hours). Moving PostgreSQL to RDS, adding a second app node, or an ALB are documented future steps, not part of the initial scope. Staging does not exist in the initial plan (see D-21).

## 7. Observability

`/metrics` (django-prometheus) is reachable only inside the Docker network (Nginx returns 404 externally; Django also hides it when `X-Forwarded-For` is present). Metrics carry no PII in labels. Dashboards: request rate, 5xx rate, p95 latency, CPU, memory, disk, Postgres connections, Redis clients, Celery task rates. Alerts: target down, error rate, latency, disk, memory, DB connections.
