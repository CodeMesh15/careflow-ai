# CareFlow AI Architecture

## System context

CareFlow AI is a synthetic clinical AI reliability prototype. It treats generated documentation as a preliminary artifact that must remain source-linked, tenant-scoped, and professionally reviewed.

```mermaid
flowchart LR
    Device[Point-of-care browser] -->|voice or typed note| API[FastAPI application]
    Device -->|AES-GCM offline draft| IDB[(IndexedDB)]
    IDB -->|idempotent sync| API
    API --> Structurer[Local rules or optional model]
    Structurer --> Evidence[Grounding and quality checks]
    Evidence --> Review[Assignment and professional review]
    Review --> FHIR[FHIR R4 preliminary bundle]
    FHIR --> Queue[Encrypted delivery queue]
    Queue --> Sandbox[Sandbox connector]
    API --> DB[(SQLite or PostgreSQL)]
    API --> Audit[Tenant-bound audit hash chain]
    Evaluation[Versioned evaluation sets] --> Structurer
    Evaluation --> Regression[CI regression and limitation slices]
```

## Trust boundaries

| Boundary | Current control | Production adapter |
| --- | --- | --- |
| Browser to API | Tenant and role identity; bearer token modes available | Facility IdP and managed devices |
| Clinical payload storage | AES-256-GCM envelope encryption | KMS or HSM key provider |
| Offline capture | Non-extractable Web Crypto key and receipt-gated deletion | MDM, remote wipe, retention policy |
| AI output | Source grounding, unsupported-claim block, human approval | Clinician-reviewed evaluation and monitoring |
| External systems | Disabled partner connectors and sandbox FHIR receipt | Approved vendor or TI infrastructure |

## Core invariants

1. Every persisted query is tenant-scoped.
2. Clinical drafts cannot be approved with unsupported generated content.
3. Reviewer mutations use assignment ownership and optimistic versions.
4. Offline retries are idempotent; divergent versions create encrypted conflicts.
5. FHIR exports stay preliminary and require human review.
6. Operational notifications contain identifiers and deadlines, not transcript text.
7. Production configuration rejects demo mode and documented development keys.

## Runtime evidence

`GET /health/live` proves the process is alive. `GET /health/ready` verifies database connectivity and that the database migration is at the repository head. API responses include request correlation, no-store caching, MIME sniffing protection, referrer restrictions, and a restrictive permissions policy.
