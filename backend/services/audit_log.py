"""Append-only, HMAC hash-chained audit event service."""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from config import settings
from persistence.models import AuditEvent
from services.field_encryption import EncryptedJson, decrypt_json, encrypt_json
from services.key_management import KeyProvider


GENESIS_HASH = "0" * 64


def _json(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sign(payload: dict, key: str) -> str:
    return hmac.new(key.encode("utf-8"), _json(payload).encode("utf-8"), hashlib.sha256).hexdigest()


def append_audit_event(
    session: Session,
    *,
    aggregate_type: str,
    aggregate_id: str,
    action: str,
    actor_id: str,
    actor_role: str,
    tenant_id: str = "demo-facility",
    metadata: dict | None = None,
    signing_key: str | None = None,
    key_provider: KeyProvider | None = None,
) -> AuditEvent:
    """Append an event. Callers must commit the surrounding transaction."""
    metadata = metadata or {}
    event_id = str(uuid4())
    encrypted = encrypt_json(
        metadata,
        tenant_id=tenant_id,
        purpose="audit-metadata",
        record_id=event_id,
        provider=key_provider,
    )
    metadata_json = encrypted.ciphertext
    payload_hash = hashlib.sha256(metadata_json.encode("utf-8")).hexdigest()
    previous = session.execute(
        select(AuditEvent)
        .where(AuditEvent.tenant_id == tenant_id)
        .order_by(AuditEvent.sequence.desc()).limit(1)
    ).scalar_one_or_none()
    previous_hash = previous.event_hash if previous else GENESIS_HASH
    created_at = datetime.now(timezone.utc)
    signed_payload = {
        "event_id": event_id,
        "aggregate_type": aggregate_type,
        "aggregate_id": aggregate_id,
        "action": action,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "tenant_id": tenant_id,
        "metadata_json": metadata_json,
        "payload_hash": payload_hash,
        "previous_hash": previous_hash,
        "created_at": created_at.isoformat(),
        "encryption_version": encrypted.version,
        "payload_nonce": encrypted.payload_nonce,
    }
    event = AuditEvent(
        **{key: signed_payload[key] for key in (
            "event_id", "aggregate_type", "aggregate_id", "action", "actor_id",
            "actor_role", "metadata_json", "payload_hash", "previous_hash",
        )},
        event_hash=_sign(signed_payload, signing_key or settings.AUDIT_SIGNING_KEY),
        tenant_id=tenant_id,
        signature_version=3,
        encryption_version=encrypted.version,
        encryption_key_id=encrypted.key_id,
        encrypted_data_key=encrypted.encrypted_data_key,
        key_wrap_nonce=encrypted.key_wrap_nonce,
        payload_nonce=encrypted.payload_nonce,
        created_at=created_at.isoformat(),
    )
    session.add(event)
    session.flush()
    return event


def read_audit_metadata(event: AuditEvent, key_provider: KeyProvider | None = None) -> dict:
    if event.encryption_version == 0:
        return json.loads(event.metadata_json)
    envelope = EncryptedJson(
        ciphertext=event.metadata_json,
        payload_nonce=event.payload_nonce or "",
        encrypted_data_key=event.encrypted_data_key or "",
        key_wrap_nonce=event.key_wrap_nonce or "",
        key_id=event.encryption_key_id or "",
        version=event.encryption_version,
    )
    return decrypt_json(
        envelope,
        tenant_id=event.tenant_id,
        purpose="audit-metadata",
        record_id=event.event_id,
        provider=key_provider,
    )


def verify_audit_chain(
    session: Session,
    tenant_id: str = "demo-facility",
    signing_key: str | None = None,
    key_provider: KeyProvider | None = None,
) -> dict:
    events = session.execute(
        select(AuditEvent).where(AuditEvent.tenant_id == tenant_id).order_by(AuditEvent.sequence.asc())
    ).scalars().all()
    previous_hash = GENESIS_HASH
    failures = []
    for event in events:
        metadata_hash = hashlib.sha256(event.metadata_json.encode("utf-8")).hexdigest()
        payload = {
            "event_id": event.event_id,
            "aggregate_type": event.aggregate_type,
            "aggregate_id": event.aggregate_id,
            "action": event.action,
            "actor_id": event.actor_id,
            "actor_role": event.actor_role,
            "metadata_json": event.metadata_json,
            "payload_hash": event.payload_hash,
            "previous_hash": event.previous_hash,
            "created_at": event.created_at,
        }
        if event.signature_version >= 2:
            payload["tenant_id"] = event.tenant_id
        if event.signature_version >= 3:
            payload["encryption_version"] = event.encryption_version
            payload["payload_nonce"] = event.payload_nonce
        expected_hash = _sign(payload, signing_key or settings.AUDIT_SIGNING_KEY)
        reasons = []
        if event.previous_hash != previous_hash:
            reasons.append("previous_hash_mismatch")
        if event.payload_hash != metadata_hash:
            reasons.append("payload_hash_mismatch")
        if not hmac.compare_digest(event.event_hash, expected_hash):
            reasons.append("signature_mismatch")
        try:
            read_audit_metadata(event, key_provider)
        except Exception:
            reasons.append("decryption_failed")
        if reasons:
            failures.append({"sequence": event.sequence, "event_id": event.event_id, "reasons": reasons})
        previous_hash = event.event_hash
    return {
        "valid": not failures,
        "event_count": len(events),
        "head_hash": previous_hash,
        "failures": failures,
        "algorithm": "HMAC-SHA256-chain-v1",
        "tenant_id": tenant_id,
        "encrypted_event_count": sum(event.encryption_version > 0 for event in events),
        "encryption_algorithm": "AES-256-GCM-envelope-v1",
        "encryption_key_ids": sorted({
            event.encryption_key_id for event in events if event.encryption_key_id
        }),
    }
