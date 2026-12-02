# Business Workflows

All diagrams are Mermaid. Transitions are **proposals for Phase 5-8 implementation**; legal transitions will live in one central state-machine module and every change writes a timestamped status-history row.

## 1. Customer workflow

```mermaid
flowchart TD
    A[Register / log in<br/>email verification + OTP] --> B[Complete company profile<br/>GST + billing]
    B --> C{Choose booking mode}
    C -->|Mode A| D[Submit requirement]
    C -->|Mode B| E[Browse verified sellers<br/>compare, ratings, availability]
    E --> F[Select seller + submit requirement]
    D --> G[Wait for admin-shared quotations]
    F --> G
    G --> H[Compare quotation options]
    H --> I{Decision}
    I -->|Approve| J[Order confirmed]
    I -->|Reject / revise| G
    J --> K[Payment status]
    K --> L[Track order and delivery]
    L --> M[Download invoice]
    M --> N[Verified review]
    L -.-> O[Complaint / dispute]
```

## 2. Seller workflow

```mermaid
flowchart TD
    A[Register] --> B[Business profile + GST/registration]
    B --> C[Submit KYC documents]
    C --> D{Admin verification}
    D -->|Rejected| B
    D -->|Approved| E[Create product listings<br/>grades, MOQ, price, stock]
    E --> F{Listing approved by admin?}
    F -->|Yes| G[Receive assigned / selected requests]
    G --> H{Accept?}
    H -->|Reject| I[Request returns to admin]
    H -->|Accept| J[Prepare quotation]
    J --> K[Admin review]
    K -->|Revise| J
    K -->|Approved| L[Customer decision]
    L -->|Order| M[Process order]
    M --> N[Dispatch update]
    N --> O[Delivery update]
    O --> P[Order completed -> verified review]
```

## 3. Super Admin workflow

```mermaid
flowchart TD
    A[Dashboard / KPIs] --> B[Approve sellers + KYC]
    A --> C[Manage catalog + approve listings]
    A --> D[Review new RFQs]
    D --> E[Assign seller(s) or monitor customer-selected seller]
    E --> F[Monitor acceptance / rejection<br/>reassign, escalate, cancel]
    F --> G[Review submitted quotations]
    G --> H[Forward approved options to customer]
    H --> I[Monitor orders, payments, dispatch, delivery]
    I --> J[Handle cancellations, disputes, complaints]
    I --> K[Commission + reports + exports]
    A --> L[Roles, settings, audit logs]
```

## 4. Booking Mode A - admin-assisted assignment

```mermaid
sequenceDiagram
    actor C as Customer
    participant P as Platform (RFQ service)
    actor A as Admin
    actor S as Seller(s)
    C->>P: Submit requirement
    P-->>A: RFQ created (RFQ-YYYY-xxxxx)
    A->>P: Review, assign 1..n eligible sellers
    P-->>S: Assignment notification (customer identity withheld)
    S->>P: Accept or reject
    S->>P: Submit quotation (accepted sellers)
    A->>P: Review / request revision / approve
    P-->>C: Approved quotation options (seller identity per policy)
    C->>P: Select and approve one quotation
    P->>P: Create order (idempotent, atomic)
```

## 5. Booking Mode B - customer-selected seller

```mermaid
sequenceDiagram
    actor C as Customer
    participant P as Platform (same RFQ service)
    actor A as Admin
    actor S as Selected seller
    C->>P: Browse approved seller profiles, check suitability and ratings
    C->>P: Select eligible seller + submit requirement
    P-->>A: Visibility of request (admin monitors, may intervene)
    P-->>S: Assignment (same assignment service as Mode A)
    S->>P: Accept or reject
    S->>P: Submit quotation
    A->>P: Review quotation before release
    P-->>C: Approved quotation
    C->>P: Approve
    P->>P: Create order (same order service)
```

## 6. Order lifecycle (state machine)

```mermaid
stateDiagram-v2
    [*] --> RequirementSubmitted
    RequirementSubmitted --> AdminReview
    AdminReview --> SellerAssigned
    SellerAssigned --> SellerAccepted
    SellerAssigned --> SellerRejected
    SellerRejected --> AdminReview: reassign
    SellerAccepted --> QuotationSubmitted
    QuotationSubmitted --> QuotationInReview
    QuotationInReview --> QuotationSubmitted: revision requested
    QuotationInReview --> QuotationShared
    QuotationShared --> OrderConfirmed: customer approves
    QuotationShared --> QuotationRejected: customer rejects
    QuotationShared --> QuotationExpired: validity lapses
    QuotationRejected --> AdminReview
    OrderConfirmed --> PaymentPending
    PaymentPending --> PaymentFailed
    PaymentFailed --> PaymentPending: retry
    PaymentPending --> Processing: paid / approved credit
    Processing --> Dispatched
    Dispatched --> InTransit
    InTransit --> Delivered
    InTransit --> DeliveryFailed
    DeliveryFailed --> Dispatched: redispatch
    Delivered --> Completed
    Completed --> Reviewed
    OrderConfirmed --> Cancelled
    Processing --> Cancelled
    Delivered --> Disputed
    Disputed --> Refunded
    Disputed --> Completed
    Reviewed --> [*]
    Cancelled --> [*]
    Refunded --> [*]
```

Rules to implement in Phase 5-8: transitions defined centrally; role-gated (who may trigger which); row-level locking on the order/RFQ during transitions; idempotency keys for order creation and payment callbacks; inventory reservation inside the same transaction as order confirmation; unauthorised or invalid transitions raise a domain error and are audited.

## 7. Exception flows

Seller rejection (back to admin for reassignment) · quotation revision (versioned) · quotation expiry (Celery Beat) · requirement cancellation · order cancellation (policy per stage) · payment failure/retry · delivery failure/redispatch · disputes · refund status tracking. Exact policies are open business decisions.
