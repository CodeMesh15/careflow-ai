# Security Model

## Scope

This repository is a synthetic prototype, not an approved clinical system. Do not enter real resident, employee, or facility data.

## Implemented controls

- Tenant-scoped persistence and role checks
- Token and OIDC verification modes
- AES-256-GCM envelope encryption for protected payloads
- Tamper-evident, tenant-bound audit history
- Optimistic locking and idempotency controls
- Production rejection of demo mode and development keys
- Request IDs, no-store API caching, MIME sniffing protection, referrer restrictions, and permissions policy
- Python and Node dependency vulnerability audits enforced in CI

## Known deployment requirements

A production threat model, facility IdP, managed-device policy, CSP tuning, KMS/HSM adapter, retention and deletion policy, backup restoration exercises, container and operating-system scanning, penetration testing, incident response, and approved clinical validation remain mandatory.

## Reporting

Until a public repository and security contact exist, keep findings private and do not attach clinical data. The deployment phase must add a monitored security-reporting address before external access is enabled.
