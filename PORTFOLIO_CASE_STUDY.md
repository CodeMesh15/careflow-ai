# CareFlow AI: Clinical AI Reliability Case Study

## Problem

Nursing documentation assistants can reduce typing, but an untraceable draft creates a new review burden. CareFlow AI treats model output as a preliminary artifact: every field must remain editable, source-linked, measurable, and explicitly approved by a professional.

## Implemented system

The repository now demonstrates twelve connected engineering areas:

1. Clinical text structuring with optional OpenAI enhancement and an offline deterministic fallback.
2. Field-level source grounding, unsupported-claim detection, and a labeled synthetic benchmark.
3. FHIR R4 document export with pseudonymous references, provenance hashes, and structural validation.
4. Explainable medication and vital-sign exception analysis.
5. Evidence-linked SIS planning and qualification-aware shift scheduling.
6. Persisted, regression-gated clinical AI evaluation with role-based access and tamper-evident audit history.
7. A tenant-scoped integration operations layer with encrypted delivery payloads, versioned mappings, idempotency, retries, receipts, and payload-hash reconciliation.
8. An offline-first capture path with Web Crypto, IndexedDB, service-worker shell caching, version conflicts, idempotent synchronization, and receipt-gated local deletion.
9. A reviewer operations workflow with encrypted conflict candidates, optimistic locking, immutable decisions, side-by-side resolution, and audit-chain provenance.
10. A versioned assignment and SLA layer with workload queues, deduplicated overdue notifications, recipient isolation, and automatic completion on review decisions.
11. Dependency-aware readiness, request correlation, defensive response headers, and fail-closed production/demo configuration.
12. A deterministic, tenant-scoped pilot scenario with automated desktop and mobile lifecycle verification.

## Reliability design

- Provider failures fall back to local rules without exposing credentials or provider errors.
- Missing content stays explicit instead of being filled with plausible clinical details.
- Draft observation, action, response, follow-up, and risk fields are compared with source sentences.
- Approval reruns documentation-quality and grounding checks after user edits.
- Unsupported content blocks approval until corrected.
- Stale reviewer actions fail closed, while repeated offline conflicts remain idempotent and encrypted at rest.
- Reviewers cannot bypass ownership; SLA and notification records contain operational metadata rather than clinical text.
- FHIR exports stay `preliminary`, carry `human-review-required`, and cannot write to a production system.
- Safety results expose the exact threshold, event rule, or z-score that triggered review.

## Evaluation

The evaluation registry contains a checksum-stable 200-case German/English regression set and a separate 24-case adversarial limitation probe. They report:

- Risk precision, recall, and F1
- Average source groundedness
- Persisted run metadata, engine version, dataset hash, and threshold outcomes
- Per-case expected and predicted risk flags in the detailed API response
- Field-level support scores and evidence quotes
- Error flags and slice counts for negation, historical context, third-party references, spelling variation, indirect cues, and controls

The deterministic regression set returns 100% precision, recall, F1, and average groundedness and must clear explicit minimums in CI. The adversarial set intentionally exposes current limitations: 41.2% precision, 50% recall, and 45.2% F1, with errors concentrated in negation, historical and third-party context, spelling variation, and indirect clinical cues. Together they distinguish reproducibility from limitation discovery; neither synthetic set establishes clinical performance. The next meaningful step is a clinician-reviewed dataset with confidence intervals, demographic and language slices, and independent validation.

Evaluation runs are stored through SQLAlchemy (SQLite locally, PostgreSQL-ready), optionally mirrored to MLflow, and linked to append-only HMAC-SHA256 audit events. Every query and audit chain is tenant-scoped. Alembic upgrades legacy databases without invalidating existing version-1 signatures, while new events use tenant-bound version-2 signatures.

Development headers remain available locally. Hardened modes validate signed bearer-token identity, role, tenant, issuer, audience, and expiry claims. Direct OIDC verification uses discovery or an explicit JWKS endpoint, an asymmetric algorithm allowlist, cached signing keys, and rotation-aware key lookup.

New audit metadata uses AES-256-GCM envelope encryption with random per-event data keys. Tenant, purpose, and event identity are authenticated as associated data. Data-key wrapping is isolated behind a `KeyProvider` protocol for KMS/HSM adapters, and rotation rewraps keys without modifying ciphertext or the audit hash chain. Legacy plaintext events remain readable and verifiable after migration; production environments reject the documented development master key.

## Safety boundaries

- No diagnosis or treatment recommendation
- No autonomous medication decision
- No claim of medical-device status or regulatory certification
- No raw source transcript embedded in FHIR provenance; only a SHA-256 digest
- No production TI, KIM, ePA, MEDIFOX, or Vivendi write integration; those adapters remain disabled partner boundaries
- Facility-approved thresholds and professional review required before real-world use

## Verification

- 74 Python unit tests
- Legacy-schema migration and cross-tenant denial tests
- Plaintext-leakage, wrong-tenant decryption, wrapped-key tamper, and hash-preserving rotation tests
- A 200-case CI regression command plus a 24-case limitation probe
- Python compile and FastAPI import checks
- Six Vitest checks for API identity, token expiry, pilot controls, dashboard contracts, and localization parity
- Vite production build
- API smoke tests across voice, grounding, FHIR, safety, SIS, and scheduling
- Eight Playwright lifecycle and limitation-evidence checks across desktop and 390px mobile projects
- No horizontal overflow and no browser runtime errors in the verified flows

## Relevant job signals

This work demonstrates applied AI engineering, clinical NLP evaluation, MLOps regression gates, experiment tracking, tamper-evident audit design, encrypted offline synchronization, optimistic concurrency, SLA operations, recipient-isolated notifications, healthcare interoperability, API design, safety guardrails, and end-to-end product delivery.
