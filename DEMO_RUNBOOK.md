# Dexter Hiring Demo Runbook

## Five-minute flow

### 0:00 - Product framing

Open the operational dashboard. State that every resident reference is synthetic and every outbound integration is a sandbox. Show API v2.9 readiness, schema head, identity mode, and live workload counts.

### 0:40 - Reviewable documentation

Open Voice Documentation, load the example, and create a draft. Point to field-level evidence, quality checks, editable output, and the professional approval boundary.

### 1:40 - Offline and reviewer operations

Return to the dashboard and reset the pilot. Open Review Inbox. Show the urgent overdue assignment, the unassigned item, the two-device wound conflict, workload distribution, SLA targets, and recipient-scoped notifications.

### 3:00 - Evaluation honesty

Open Clinical AI Lab. Contrast `clinical-risk-v1.0.0` with `clinical-challenge-v1.0.0`. The first is a deterministic regression gate; the second intentionally exposes negation, history, third-party, spelling, and indirect-cue failures. Do not describe either set as clinical validation.

### 4:00 - Delivery and boundaries

Open Integration Hub. Show the encrypted queue, idempotency key, 202 sandbox receipt, and payload-hash reconciliation. State that MEDIFOX, Vivendi, KIM, and ePA adapters remain disabled pending agreements and approved infrastructure.

### 4:40 - Hiring close

Position the work as a reliability and operations layer around Dexter's existing voice, SIS, offline, and integration workflows. Ask which production constraint currently costs their team the most engineering time: evaluation, review operations, offline conflict recovery, or connector observability.

## Reset contract

The reset button deletes and rebuilds data only for the authenticated development tenant. It is unavailable outside development and production startup fails if demo mode is enabled.

Expected seeded state:

- 4 encrypted draft records
- 3 pending reviews
- 2 active assignments
- 1 overdue urgent assignment
- 1 open two-device conflict
- 1 approved decision history
- 1 persisted 200-case regression run
- 1 reconciled sandbox FHIR delivery

## Claims to avoid

- Do not claim medical-device status, certification, or clinical effectiveness.
- Do not present synthetic metrics as resident or facility outcomes.
- Do not imply access to Dexter source code, customers, or vendor credentials.
- Do not call sandbox delivery a production TI or care-system integration.
