# Dexter Health Product Research

Research date: 16 August 2026

## Product position

Dexter publicly centers its platform on voice documentation, SIS care planning, and AI-assisted shift planning. Its newer material also describes continuous documentation audits, risk matrices, measure planning, human approval, audit trails, offline capture, and connections to existing care-documentation systems.

The practical opportunity is therefore not another generic care chatbot. It is a workflow layer that turns every captured event into a reviewed record, an actionable handover item, and an interoperable update to the facility's system of record.

## Implemented in this prototype

### Clinical AI reliability and interoperability

- Field-level source grounding with exact evidence quotes and unsupported-claim review states.
- A reproducible synthetic benchmark reporting risk precision, recall, F1, and average groundedness.
- Preliminary FHIR R4 document Bundles with pseudonymous resident identifiers, source hashes, provenance, and local reference validation.
- A separate 24-case limitation probe exposes negation, historical-context, third-party, spelling, and indirect-cue failures by slice instead of presenting the 100% regression fixture as clinical performance.

### Pilot operability

- A tenant-scoped reset builds the same encrypted review, conflict, evaluation, and delivery evidence for every demonstration.
- Liveness and dependency-aware readiness distinguish a running process from a usable database at migration head.
- Request identifiers and defensive response headers make local API behavior inspectable and deployment-aware.
- Vitest and Playwright cover the operational dashboard and the synthetic lifecycle at desktop and mobile widths.

### Medication and vital exception monitor

- Facility-configurable demonstration thresholds with separate warning and critical review levels.
- Resident-history z-score checks after a minimum baseline, with the calculation exposed in each explanation.
- Refused, omitted, unavailable, delayed, missing-timestamp, and possible duplicate administration events.
- Decision-support labeling and human review on every result.

### Documentation Quality Center

- Scores completeness, objectivity, clarity, timeliness, individualisation, and traceability.
- Identifies unresolved high-risk flags before approval.
- Preserves nurse authority: every result remains a reviewable recommendation.
- Integrates directly into the Task 1 voice-documentation result.

### Tenant security and controlled persistence

- Tenant-scoped evaluation history and independently verifiable audit chains.
- Signed, expiring bearer tokens with role, tenant, issuer, and audience validation.
- Alembic upgrades for existing SQLite and PostgreSQL-ready deployments.
- Backward-compatible versioned signatures so schema upgrades do not invalidate prior events.
- AES-256-GCM envelope encryption for new audit metadata with per-event data keys.
- External KMS/HSM provider interface and hash-preserving key-rewrapping workflow.

### Risk-prioritized shift handover

- Groups source entries into urgent, watch, and routine lanes.
- Keeps observations, follow-up, and risk flags linked to the resident reference.
- Counts unresolved actions and produces a copyable handover summary.
- Uses deterministic rules, so it does not invent clinical events.

### Integration operations

- Tenant-scoped connector registry with an active FHIR R4 sandbox and explicitly disabled partner boundaries.
- Versioned field mappings, encrypted delivery payloads, idempotent enqueueing, bounded retries, and immutable attempt receipts.
- Payload-hash reconciliation that prevents a mismatched downstream receipt from being reported as success.
- Operational queue UI for connector readiness, mapping changes, delivery state, retries, and receipts.

### Offline-first capture

- Voice drafts can be captured without network access and encrypted locally with AES-GCM in IndexedDB.
- A service worker caches the application shell, while reconnect events retry pending drafts.
- Server synchronization is tenant-scoped, envelope-encrypted, versioned, idempotent, and conflict-safe.
- Local ciphertext is removed only after a matching server receipt explicitly authorizes deletion.

### Reviewer inbox and conflict resolution

- Synchronized drafts enter a tenant-scoped professional review queue instead of becoming final records.
- Stale offline edits are preserved as idempotent, encrypted conflict candidates with side-by-side comparison.
- Reviewers can approve, reject, request changes, keep the server version, or promote the offline version.
- Every decision is version-locked, note-encrypted, and appended to the tamper-evident audit chain.
- Current ownership is versioned, reviewer decisions require an active assignment, and administrators can redistribute work.
- Tenant SLA targets derive deadlines by priority; overdue scans create deduplicated, recipient-scoped notifications.
- My, unassigned, overdue, conflict, completed, and all-work lanes expose operational load without putting transcripts in notification records.

## Ranked roadmap

| Priority | Solution | Customer problem | Recommended product slice | Delivery note |
| --- | --- | --- | --- | --- |
| P0 | Admission Copilot | New admissions require repeated intake, document review, SIS, risk analysis, and measure planning. | Upload intake documents, verify extracted fields, generate a draft SIS/risk matrix/measures, and track missing information. | SIS conversation-to-draft slice implemented; document upload remains next. |
| P0 | Integration and TI Hub | Facilities already use MEDIFOX DAN, Vivendi, and other systems. Duplicate entry destroys the value of an AI layer. | Connector status, field mapping, export queue, consent/access state, and delivery receipts for KIM/ePA or vendor APIs. | Sandbox registry, mappings, encrypted queue, retries, receipts, and reconciliation implemented. Production connectors still require approved infrastructure and vendor agreements. |
| P0 | Offline-first capture | Wi-Fi and mobile coverage are inconsistent at the point of care. | Encrypted local draft queue, conflict-safe synchronization, upload state, and explicit deletion after sync. | Prototype implemented; managed-device encryption, remote wipe, retention rules, CSP hardening, and threat modeling remain deployment requirements. |
| P0 | Reviewer inbox | Human oversight fails when drafts and sync conflicts are scattered across devices. | Tenant queue, decrypted reviewer detail, side-by-side conflict resolution, immutable decisions, assignments, SLA escalation, and workload notifications. | End-to-end operations prototype implemented; dual control, on-call routing, production identity integration, and facility-approved SLA policy remain. |
| P0 | Multilingual capture | International care teams may document more accurately in their strongest language. | Detect input language, show source and normalized German side by side, preserve clinical terms, and require approval. | Add terminology evaluation per language; never silently replace the source. |
| P0 | Medication and vital exceptions | Medication changes, missed doses, abnormal vitals, and discharge information are high-value handover signals. | Timeline, configurable thresholds, overdue follow-up, and ePA/eML/KIM source provenance. | Explainable prototype implemented; production thresholds and integrations require facility approval. |
| P1 | Wound timeline | Photos, measurements, actions, and progress are fragmented across shifts. | Consent-aware photo capture, measurement history, side-by-side comparison, and overdue review. | Medical-image storage needs strict access, encryption, retention, and device controls. |
| P1 | Acuity-aware staffing | Headcount alone misses resident needs, qualifications, preferences, and workload fairness. | Constraint-based schedule, coverage explanations, fairness metrics, and manual overrides. | Use a proven optimization engine such as OR-Tools and log every override. |
| P1 | Secure care-network inbox | Fax, phone, and scattered messages create media breaks between facilities, clinicians, pharmacies, and relatives. | KIM inbox triage, document-to-resident matching, task creation, and reply drafting. | KIM transport and ePA writes must remain in certified/approved components. |
| P2 | Quality indicator cockpit | Management needs trends for falls, pressure ulcers, mobility, and unintended weight loss. | Cohort dashboard, denominator transparency, drill-down to source records, and export preparation. | Validate definitions against current Medical Service guidance before production use. |
| P2 | In-workflow learning assistant | New staff need fast answers without leaving the resident context. | Facility-approved SOP search with citations, role-based content, and feedback. | Keep resident data out of general search indexes and log source/version. |

## Why these priorities

- The [Medical Service's station-based quality process](https://md-bund.de/themen/pflegequalitaet/qualitaetspruefungen-stationaere-pflege.html) includes facility-reported indicators such as mobility, falls, pressure ulcers, and unintended weight loss. This supports a source-linked quality cockpit rather than a generic score.
- [gematik's care overview](https://www.gematik.de/pflege) describes ePA, e-prescription, and KIM as core TI workflows. Its [2026 TI Score update](https://www.gematik.de/newsroom/news-detail/ti-score-pflege-ti-gateway-anschluss-weit-verbreitet-wenig-ruecklauf-bei-epa) also shows that ePA implementation remains uneven across care-software vendors, creating integration opportunity and delivery risk.
- [MEDIFOX DAN documentation](https://www.medifoxdan.de/software-ambulante-pflege/funktionen/dokumentation) exposes offline mobile documentation, risk traffic lights, medication management, follow-up assessments, and team information exchange.
- [Vivendi Mobil](https://vivendi.de/software/vivendi-mobil.aspx) exposes offline/mobile workflows, wound photos, signatures, Bluetooth vitals, medication scanning, handover information, and secure communication.
- [Vivendi VIVA](https://www.vivendi.de/themen/viva.aspx) adds multilingual AI, spoken SIS capture, document/card extraction, and route or support assistance.
- [Care.One](https://www.medifoxdan.de/care-one) demonstrates the value of digital intake, missing-information workflows, AI-generated SIS/measures/risk analysis, waiting lists, and integrations into major systems.
- The [EU AI Act, Article 14](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32024R1689) emphasizes effective human oversight for high-risk systems, while its record-keeping provisions support traceable inputs, outputs, verification, and overrides.

## Build versus partner

Build in Dexter:

- Capture and review UX
- Quality rules and explainable recommendations
- Shift handover and task orchestration
- Connector mapping, queues, retries, and delivery receipts
- Audit trail, permissions, tenant policy, and evaluation harnesses
- Offline draft state and synchronization UX
- Reviewer queue, decision history, and conflict-resolution UX
- Assignment, workload, SLA policy, escalation, and notification operations

Partner or certify:

- KIM transport and TI gateway operation
- ePA identity, consent, and production write access
- Vendor-specific MEDIFOX DAN or Vivendi production connectors
- Medication knowledge bases and interaction checking
- Medical-device ingestion and wound measurement algorithms

## Suggested delivery sequence

1. Pilot Quality Center and handover with synthetic data; measure false alerts, missed issues, review time, and override reasons.
2. Add audit events, role-based approval, tenant policies, and encrypted persistence. Audit, roles, tenants, migrations, application-layer audit encryption, and the external key-provider boundary are implemented; a production KMS adapter and broader encrypted clinical record store remain.
3. Connect the implemented adapter boundary to one design partner's read/write API and validate mappings against their sandbox.
4. Validate the implemented offline and reviewer workflow on managed pilot devices, including conflict recovery, then add remote-wipe and retention controls before broad mobile rollout.
5. Pilot admission intake or KIM inbox triage, whichever removes more duplicate entry for the design partner.
6. Add multilingual and image workflows only with domain-specific evaluation sets and privacy controls.

## Product metrics

- Median capture-to-approval time
- Percentage of AI drafts edited before approval
- False-positive and false-negative audit alert rates
- Unresolved handover items at shift close
- Duplicate-entry minutes avoided per shift
- Connector delivery success and reconciliation failures
- Offline sync conflicts and time to recovery
- Quality issues traced to their source record
