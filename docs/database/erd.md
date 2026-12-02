# Entity Relationship Diagram

Legend: **[P1]** implemented in Phase 1 (migrations exist) · others are designed, not yet built. All tables use UUID primary keys unless stated; timestamps are UTC (`timestamptz`).

## 1. Phase 1 (implemented)

```mermaid
erDiagram
    USER ||--o{ ORGANIZATION_MEMBERSHIP : has
    ORGANIZATION ||--o{ ORGANIZATION_MEMBERSHIP : has
    USER ||--o{ AUDIT_LOG : "acts in"
    USER {
        uuid id PK
        string email UK "case-insensitive unique"
        string public_id UK "CUxxxxx|SLxxxx|ADxxxx"
        string role "customer|seller|super_admin (CHECK)"
        bool is_active
        bool is_staff "CHECK: only super_admin"
        datetime email_verified_at
    }
    ORGANIZATION {
        uuid id PK
        string name
        string org_type "customer|seller (CHECK)"
        bool is_active
    }
    ORGANIZATION_MEMBERSHIP {
        uuid id PK
        uuid user_id FK
        uuid organization_id FK
        string role "owner|member (CHECK)"
    }
    AUDIT_LOG {
        uuid id PK
        uuid actor_id FK "nullable, SET NULL"
        string actor_public_id
        string action
        string target_type
        string target_id
        json metadata "no raw PII"
        inet ip_address
        string request_id
    }
    ID_SEQUENCE { string key PK "prefix, e.g. CU, ORD-2026-" bigint last_value }
    PLATFORM_SETTING { uuid id PK string key UK json value bool is_public }
```

Unique/Check constraints: `user_email_ci_unique` (lower(email)), `user_role_valid`, `user_staff_only_super_admin`, `org_type_valid`, `membership_user_org_unique`, `membership_role_valid`, `idseq_last_value_gte_0`. Indexes: `(role,is_active)`, `(org_type,is_active)`, `(organization,role)`, audit `(action,-created_at)`, `(target_type,target_id)`, `(actor,-created_at)`. (`token_blacklist_*` tables come from simplejwt.)

## 2. Full target model (future phases)

```mermaid
erDiagram
    USER ||--o| CUSTOMER_PROFILE : has
    USER ||--o| SELLER_PROFILE : has
    ORGANIZATION ||--o{ BUSINESS_ADDRESS : has
    SELLER_PROFILE ||--o{ SELLER_VERIFICATION_DOCUMENT : submits
    ORGANIZATION ||--o| SELLER_PROFILE : "seller org"

    MATERIAL_CATEGORY ||--o{ MATERIAL_GRADE : contains
    MATERIAL_ATTRIBUTE ||--o{ MATERIAL_SPECIFICATION : defines
    MATERIAL_GRADE ||--o{ MATERIAL_SPECIFICATION : has
    MATERIAL_GRADE ||--o{ SELLER_LISTING : "listed as"
    SELLER_PROFILE ||--o{ SELLER_LISTING : offers
    SELLER_LISTING ||--|| INVENTORY : tracks
    INVENTORY ||--o{ INVENTORY_TRANSACTION : ledger

    CUSTOMER_PROFILE ||--o{ CUSTOMER_REQUIREMENT : submits
    CUSTOMER_REQUIREMENT ||--|| RFQ : becomes
    RFQ ||--o{ SELLER_ASSIGNMENT : "assigned to"
    SELLER_PROFILE ||--o{ SELLER_ASSIGNMENT : receives
    SELLER_ASSIGNMENT ||--o{ QUOTATION : yields
    QUOTATION ||--o{ QUOTATION_VERSION : revisions
    QUOTATION ||--o{ QUOTATION_LINE_ITEM : lines
    QUOTATION ||--o| ORDER : "approved into"
    ORDER ||--o{ ORDER_LINE_ITEM : lines
    ORDER ||--o{ ORDER_STATUS_HISTORY : history
    RFQ ||--o{ RFQ_STATUS_HISTORY : history
    ORDER ||--o{ PAYMENT : paid_by
    PAYMENT ||--o{ PAYMENT_EVENT : webhooks
    ORDER ||--o| INVOICE : billed
    ORDER ||--o{ COMMISSION_RECORD : earns
    ORDER ||--o{ SHIPMENT : ships
    SHIPMENT ||--o{ DELIVERY_RECORD : tracked
    ORDER ||--o{ REVIEW : rated
    ORDER ||--o{ COMPLAINT : raises
    COMPLAINT ||--o| DISPUTE : escalates
    USER ||--o{ NOTIFICATION : receives
    COMMUNICATION_THREAD ||--o{ MESSAGE : contains
    USER ||--o{ AUDIT_LOG : acts
```

## 3. Design rules for future entities

- **Public IDs**: `Customer CUxxxxx`, `Seller SLxxxx`, `ORD-YYYY-xxxxx`, `RFQ-YYYY-xxxxx`, `QT-YYYY-xxxxx` as unique columns fed by `IdSequence` (per-year key).
- **Money/quantity**: `NUMERIC(14,2)` money, `NUMERIC(14,3)` quantities, `NUMERIC(5,2)` rates; never floats. `CHECK (amount >= 0)` and `CHECK (moq <= available)` style constraints where applicable.
- **Financial snapshots**: quotation/order/invoice lines copy price, tax rate, commission rate and seller/customer billing details at the time of the event; later catalog or profile edits never rewrite history.
- **Status history**: append-only `*_status_history(from_state, to_state, actor, reason, at)` for RFQ, assignment, quotation and order.
- **Idempotency**: unique `(order_id, idempotency_key)` / `payment_event.provider_event_id` to make order creation and webhooks replay-safe.
- **Soft delete only for** customer-facing drafts and catalog entries needing history; financial, audit and status-history rows are never deleted.
- **Indexes**: composite indexes matching list filters, e.g. `(seller, status, -created_at)`, `(customer, status)`, `(grade, is_active, seller)`; partial indexes for active listings.
- **Retention**: see [data-dictionary](data-dictionary.md) §4 (decisions D-10/D-11 pending).
- **Isolation**: every org-owned table carries `organization_id` (or derives it through a mandatory FK) and is queried through a selector.
