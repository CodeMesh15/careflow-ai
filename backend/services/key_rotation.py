"""Rewrap audit data keys without changing ciphertext or audit event hashes."""

from __future__ import annotations

import base64

from sqlalchemy import select
from sqlalchemy.orm import Session

from persistence.models import AuditEvent
from services.key_management import KeyProvider, WrappedKey


def rewrap_audit_keys(
    session: Session,
    *,
    tenant_id: str,
    old_provider: KeyProvider,
    new_provider: KeyProvider,
) -> dict:
    events = session.execute(
        select(AuditEvent).where(
            AuditEvent.tenant_id == tenant_id,
            AuditEvent.encryption_version > 0,
        ).order_by(AuditEvent.sequence)
    ).scalars().all()
    rotated = 0
    for event in events:
        wrapped = WrappedKey(
            event.encryption_key_id or "",
            base64.b64decode(event.encrypted_data_key or "", validate=True),
            base64.b64decode(event.key_wrap_nonce or "", validate=True),
        )
        data_key = old_provider.unwrap_data_key(wrapped, tenant_id, event.event_id)
        replacement = new_provider.wrap_data_key(data_key, tenant_id, event.event_id)
        event.encryption_key_id = replacement.key_id
        event.encrypted_data_key = base64.b64encode(replacement.ciphertext).decode("ascii")
        event.key_wrap_nonce = base64.b64encode(replacement.nonce).decode("ascii")
        rotated += 1
    session.flush()
    return {"tenant_id": tenant_id, "rotated_events": rotated}
