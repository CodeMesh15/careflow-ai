# CareFlow AI

[![CareFlow verification](https://github.com/CodeMesh15/careflow-ai/actions/workflows/evaluation-regression.yml/badge.svg)](https://github.com/CodeMesh15/careflow-ai/actions/workflows/evaluation-regression.yml)
[![Container delivery](https://github.com/CodeMesh15/careflow-ai/actions/workflows/delivery.yml/badge.svg)](https://github.com/CodeMesh15/careflow-ai/actions/workflows/delivery.yml)

CareFlow AI implements reviewable clinical-AI workflows for nursing teams. The product remains usable without an external model provider and keeps every generated artifact in a human-review state.

![CareFlow AI operational dashboard](docs/careflow-dashboard.png)

The clinical evaluation workspace separates a strict 200-case regression gate from a 24-case adversarial limitation probe, making known model weaknesses visible by language pattern rather than hiding them behind one aggregate score.

![Clinical AI limitation evidence](docs/clinical-limitations.png)

## What works

- Live microphone dictation through the browser speech API
- Audio upload and server transcription when an OpenAI key is configured
- Manual transcript entry and an offline demo example
- German and English documentation workflows
- Conservative structuring into observation, actions, response, follow-up, and risk flags
- Editable human review, clinical approval, copy, and text export
- No automatic storage of resident or transcript data
- Local rule-based fallback when OpenAI is unavailable
- Documentation quality scoring with explainable checks
- Risk-prioritized shift handover with unresolved-action tracking
- Source-grounding evaluation with field-level evidence quotes
- Versioned 200-case German/English evaluation dataset with stable checksums
- A separate 24-case adversarial limitation probe with negation, history, third-party, spelling, and indirect-cue slices
- Persisted evaluation runs with precision, recall, F1, groundedness, and CI regression gates
- Role-gated evaluation APIs and an HMAC-SHA256 hash-chained clinical audit trail
- Tenant-isolated evaluation and audit history with signed, expiring bearer-token support
- Alembic-managed schema migrations for existing SQLite and PostgreSQL deployments
- AES-256-GCM envelope encryption for new audit metadata with per-event data keys
- Hash-preserving data-key rewrapping and an injectable external KMS/HSM provider boundary
- Direct OIDC access-token verification through discovery or cached, rotation-aware JWKS
- Tenant-scoped Integration Hub with encrypted FHIR delivery queue, idempotency, retries, and receipts
- Offline-first voice capture with encrypted IndexedDB drafts and conflict-safe synchronization receipts
- Reviewer inbox with encrypted conflict candidates, immutable decisions, and optimistic locking
- Reviewer operations with ownership, tenant SLA targets, workload lanes, overdue escalation, and notifications
- Deterministic tenant-scoped pilot reset with real encrypted records, conflicts, evaluation history, and delivery receipts
- Dependency-aware readiness checks, request correlation, and defensive API response headers
- FHIR R4 document Bundle export with provenance hashes and structural validation
- Explainable medication exceptions and resident-history vital trend checks
- Editable six-domain SIS drafts linked back to conversation evidence
- Qualification-aware shift scheduling with coverage and fairness reporting

## Run locally

Backend:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn main:app --reload
```

The OpenAI key is optional. Without it, live browser dictation or manual text input and local structuring remain available.

SQLite is used locally by default. Set `DATABASE_URL` to a PostgreSQL SQLAlchemy URL for a shared deployment. MLflow tracking is optional through `MLFLOW_TRACKING_URI`; evaluation runs remain persisted in the application database when MLflow is unavailable.

Database migrations run automatically at backend startup. They can also be applied explicitly with `python -m alembic upgrade head` from `backend`.

## Container delivery

The production image builds the Vite application and serves it from FastAPI as one non-root container. Build it with docker build -t careflow-ai . and run it on port 8000.

GitHub Actions verifies the application, smoke-tests the container, generates SBOM and provenance attestations, and publishes ghcr.io/codemesh15/careflow-ai:latest. A hosting provider can pull that image. Add its HTTPS deployment hook as the DEPLOY_HOOK_URL repository secret to trigger the hosted rollout after a successful push to main.

For any non-development deployment, configure PostgreSQL, token or OIDC authentication, unique signing and encryption keys, explicit CORS origins, and DEMO_MODE=false. The public portfolio demo may contain synthetic data only.

### Render with PostgreSQL

Create a Render PostgreSQL database and a Docker web service from this repository in the same region. Set DATABASE_URL to the database's Internal Database URL. The container includes the psycopg driver and GitHub Actions applies every migration against PostgreSQL before delivery.

For a synthetic portfolio preview, use ENVIRONMENT=development, DEMO_MODE=true, and AUTH_MODE=development. Never enter real clinical data in this mode. A production deployment must use ENVIRONMENT=production, DEMO_MODE=false, and token or OIDC authentication.

## Authentication modes

`AUTH_MODE=development` accepts `X-Actor-Id`, `X-Actor-Role`, and `X-Tenant-Id` headers. For a trusted gateway deployment, set `AUTH_MODE=token` and configure a unique `ACCESS_TOKEN_SECRET` of at least 32 characters, plus `TOKEN_ISSUER` and `TOKEN_AUDIENCE`.

Issue a short-lived integration token:

```powershell
python scripts\issue_access_token.py --actor gateway-admin --role admin --tenant facility-17
```

For direct identity-provider verification, set `AUTH_MODE=oidc`, `OIDC_ISSUER`, and `OIDC_AUDIENCE`. CareFlow discovers `jwks_uri` from the issuer unless `OIDC_JWKS_URL` is explicitly configured. Only `RS256`, `PS256`, and `ES256` are accepted; HTTPS is mandatory outside localhost development. Map provider roles with `OIDC_ROLE_MAP_JSON` and configure nested claim paths through `OIDC_ROLE_CLAIM` and `OIDC_TENANT_CLAIM`.

The frontend reads a bearer token from `sessionStorage.careflow_access_token`; development mode uses the selected local tenant. A rejected bearer token is removed and emits `careflow:authentication-required`. `GET /api/session` returns the verified actor, role, tenant, and active authentication mode.

## Field encryption and key rotation

New audit metadata is encrypted before persistence using AES-256-GCM. Each event receives a random data-encryption key; only the wrapped data key, ciphertext, and nonces are stored. Tenant id, field purpose, and event id are authenticated as associated data, preventing ciphertext from being moved between tenants or records.

Local development uses `KEY_PROVIDER=local`. Non-development startup rejects the documented default key. External KMS/HSM integrations implement the `KeyProvider` protocol in `services/key_management.py` and register the adapter before application startup.

For local master-key rotation, stop writes and back up the database first. Supply key material through environment variables rather than command-line arguments:

```powershell
$env:OLD_ENCRYPTION_MASTER_KEY_B64='<old-base64-key>'
$env:NEW_ENCRYPTION_MASTER_KEY_B64='<new-base64-key>'
python scripts\rotate_encryption_key.py --tenant facility-17 --old-key-id local-v1 --new-key-id local-v2
```

The rotation command unwraps and rewraps data keys, then verifies the tenant audit chain with the new provider. It does not alter ciphertext, payload hashes, event hashes, or chain links. Update `ENCRYPTION_MASTER_KEY_B64` and `ENCRYPTION_KEY_ID` to the new values before restarting.

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173/#/voice-doc`. Chrome or Edge provides the best live-dictation support.

## API

- `GET /health/live` reports process liveness.
- `GET /health/ready` verifies database connectivity and the current Alembic head.
- `GET /api/demo` reports synthetic pilot state in development mode.
- `POST /api/demo/reset` rebuilds the authenticated development tenant's synthetic scenario.
- `GET /api/voice/capabilities` reports available transcription and structuring engines.
- `GET /api/session` returns the authenticated identity boundary used by workflow requests.
- `POST /api/voice/transcribe` accepts audio up to 20 MB and requires `OPENAI_API_KEY`.
- `POST /api/voice/structure` returns an editable draft with `human_review_required: true`.
- `POST /api/quality/audit` evaluates a draft against practical quality principles.
- `POST /api/quality/handover` groups source entries into urgent, watch, and routine lanes.
- `POST /api/clinical/evaluate` traces draft fields back to the source transcript.
- `POST /api/clinical/benchmark` evaluates risk extraction on labeled synthetic cases.
- `GET /api/evaluations/datasets` lists immutable evaluation dataset versions.
- `POST /api/evaluations/runs` executes and persists a regression-gated evaluation.
- `GET /api/evaluations/runs` returns evaluation history.
- `POST /api/audit/events` appends an allowlisted clinical event to the signed chain.
- `GET /api/audit/verify` verifies every event hash and chain link.
- `POST /api/fhir/export` creates a preliminary FHIR R4 document Bundle.
- `POST /api/fhir/validate` performs local structural and reference validation.
- `GET /api/integrations/connectors` reports sandbox and partner connector readiness.
- `PUT /api/integrations/mappings/{connector_key}` versions a tenant field mapping.
- `POST /api/integrations/deliveries` securely enqueues an idempotent FHIR document export.
- `POST /api/integrations/deliveries/{id}/dispatch` runs an approved adapter and stores its receipt.
- `POST /api/offline/sync` synchronizes a versioned client draft and returns a deletion receipt.
- `GET /api/offline/records` lists tenant-scoped sync metadata without returning clinical payloads.
- `GET /api/reviews/queue` returns the reviewer-only draft and conflict queue.
- `GET /api/reviews/records/{id}` decrypts a tenant-scoped draft for authorized review.
- `POST /api/reviews/records/{id}/decisions` records a version-locked approval, rejection, or change request.
- `POST /api/reviews/conflicts/{id}/resolve` keeps the server version or promotes the encrypted offline candidate.
- `PUT /api/reviews/records/{id}/assignment` claims or distributes version-locked review work.
- `GET /api/reviews/workload` reports active and overdue workload by reviewer.
- `GET /api/reviews/sla-policy` and `PUT /api/reviews/sla-policy/{priority}` expose tenant deadline targets.
- `POST /api/reviews/escalations/scan` creates idempotent overdue notifications and audit events.
- `GET /api/reviews/notifications` and `POST /api/reviews/notifications/{id}/read` operate a recipient-scoped inbox.
- `POST /api/safety/analyze` detects vital-sign and medication administration exceptions.
- `POST /api/sis/generate` and `/api/sis/evaluate` create and assess SIS drafts.
- `POST /api/shift/generate` produces a qualification-aware schedule draft.

See `DEXTER_PRODUCT_RESEARCH.md` for the evidence-backed product roadmap and integration boundaries.

## Verify

```powershell
.\scripts\verify-local.ps1
# Browser matrix after Playwright Chromium is installed:
.\scripts\verify-local.ps1 -E2E
```

The standard check runs all backend tests, the locked 200-case regression command, six frontend unit tests, and the production build. Playwright runs eight seeded lifecycle and limitation-evidence checks at desktop and 390px mobile widths.

Development mode uses explicit local identity headers; token and OIDC modes validate signed identity, role, tenant, issuer, audience, and expiry claims. OIDC additionally enforces an asymmetric algorithm allowlist and a provider signing-key id. The local FHIR validator and sandbox delivery adapter are demonstration boundaries, not certification or a production vendor/TI connection. Partner connectors stay disabled until approved infrastructure, credentials, and agreements exist. Safety thresholds are configurable demonstration defaults, not treatment advice or a medical device. A qualified professional must review every draft and exception before use.

Offline drafts use AES-GCM in IndexedDB with a non-extractable Web Crypto key, and are envelope-encrypted again after synchronization. Local ciphertext is deleted only after a matching server receipt. This reduces casual at-rest exposure but does not protect an unlocked device from compromised same-origin JavaScript; production rollout still requires managed devices, remote wipe, retention policy, CSP hardening, and a completed threat model.

Stale offline edits are retained as encrypted conflict candidates rather than silently overwriting the server record. Reviewer notes are independently envelope-encrypted, decisions are append-only, and every action requires the current record version. Production policy must additionally define reviewer assignment, escalation timing, dual-control cases, and retention.

Operational review metadata contains record identifiers, ownership, priority, deadlines, and notification state, but no clinical transcript. Reviewers must claim an active assignment before deciding or resolving; administrators retain distribution and override authority. Default SLA targets are demonstration policy and must be approved per facility before deployment.

See `ARCHITECTURE.md`, `DEMO_RUNBOOK.md`, `PRESENTATION_BRIEF.md`, `SECURITY.md`, and `PORTFOLIO_CASE_STUDY.md` for architecture, demo, safety, and interview evidence.
