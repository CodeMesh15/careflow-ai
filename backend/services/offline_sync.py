"""Conflict-safe synchronization for encrypted point-of-care drafts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from persistence.models import OfflineConflictRecord, OfflineDraftRecord, OfflineSyncReceipt
from security import Actor
from services.audit_log import append_audit_event
from services.field_encryption import encrypt_json


@dataclass(frozen=True)
class SyncConflict(Exception):
    current_version: int
    current_hash: str


def _canonical(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _receipt(row: OfflineDraftRecord, replay: bool) -> dict:
    return {
        "record_id": row.id, "client_id": row.client_id, "version": row.version,
        "content_hash": row.content_hash, "status": "synced",
        "idempotent_replay": replay, "delete_local": True,
    }


def sync_draft(
    session: Session, *, client_id: str, device_id: str, base_version: int,
    payload: dict, actor: Actor,
) -> dict:
    content_hash = hashlib.sha256(_canonical(payload).encode()).hexdigest()
    row = session.execute(select(OfflineDraftRecord).where(
        OfflineDraftRecord.tenant_id == actor.tenant_id,
        OfflineDraftRecord.client_id == client_id,
    )).scalar_one_or_none()
    replay = False
    if row:
        if row.content_hash == content_hash:
            replay = True
        elif base_version != row.version:
            raise SyncConflict(row.version, row.content_hash)
        else:
            row.version += 1
    else:
        if base_version != 0:
            raise SyncConflict(0, "")
        row = OfflineDraftRecord(
            id=str(uuid4()), tenant_id=actor.tenant_id, client_id=client_id,
            device_id=device_id, version=1, content_hash=content_hash,
            payload_ciphertext="", encryption_version=1, encryption_key_id="",
            encrypted_data_key="", key_wrap_nonce="", payload_nonce="",
            status="pending_review", actor_id=actor.actor_id,
        )
        session.add(row)
    if not replay:
        encrypted = encrypt_json(
            payload, tenant_id=actor.tenant_id, purpose="offline-draft", record_id=row.id
        )
        row.device_id = device_id
        row.content_hash = content_hash
        row.payload_ciphertext = encrypted.ciphertext
        row.encryption_version = encrypted.version
        row.encryption_key_id = encrypted.key_id
        row.encrypted_data_key = encrypted.encrypted_data_key
        row.key_wrap_nonce = encrypted.key_wrap_nonce
        row.payload_nonce = encrypted.payload_nonce
        row.actor_id = actor.actor_id
        row.status = "pending_review"
    session.flush()
    receipt = OfflineSyncReceipt(
        id=str(uuid4()), tenant_id=actor.tenant_id, record_id=row.id,
        client_id=client_id, device_id=device_id, version=row.version,
        content_hash=row.content_hash, idempotent_replay=replay, actor_id=actor.actor_id,
    )
    session.add(receipt)
    append_audit_event(
        session, aggregate_type="offline_draft", aggregate_id=row.id,
        action="offline.draft.synced", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"client_id": client_id, "device_id": device_id, "version": row.version,
                  "content_hash": row.content_hash, "idempotent_replay": replay},
    )
    session.flush()
    return _receipt(row, replay)


def capture_sync_conflict(
    session: Session, *, client_id: str, device_id: str, base_version: int,
    payload: dict, actor: Actor, current_version: int,
) -> OfflineConflictRecord | None:
    row = session.execute(select(OfflineDraftRecord).where(
        OfflineDraftRecord.tenant_id == actor.tenant_id,
        OfflineDraftRecord.client_id == client_id,
    )).scalar_one_or_none()
    if row is None or row.version != current_version:
        return None
    content_hash = hashlib.sha256(_canonical(payload).encode()).hexdigest()
    existing = session.execute(select(OfflineConflictRecord).where(
        OfflineConflictRecord.tenant_id == actor.tenant_id,
        OfflineConflictRecord.record_id == row.id,
        OfflineConflictRecord.server_version == row.version,
        OfflineConflictRecord.client_content_hash == content_hash,
    )).scalar_one_or_none()
    if existing:
        return existing
    conflict = OfflineConflictRecord(
        id=str(uuid4()), tenant_id=actor.tenant_id, record_id=row.id,
        client_id=client_id, device_id=device_id, base_version=base_version,
        server_version=row.version, client_content_hash=content_hash,
        payload_ciphertext="", encryption_version=1, encryption_key_id="",
        encrypted_data_key="", key_wrap_nonce="", payload_nonce="",
        status="open", resolution=None, actor_id=actor.actor_id,
    )
    encrypted = encrypt_json(
        payload, tenant_id=actor.tenant_id, purpose="offline-conflict", record_id=conflict.id
    )
    conflict.payload_ciphertext = encrypted.ciphertext
    conflict.encryption_version = encrypted.version
    conflict.encryption_key_id = encrypted.key_id
    conflict.encrypted_data_key = encrypted.encrypted_data_key
    conflict.key_wrap_nonce = encrypted.key_wrap_nonce
    conflict.payload_nonce = encrypted.payload_nonce
    session.add(conflict)
    append_audit_event(
        session, aggregate_type="offline_conflict", aggregate_id=conflict.id,
        action="offline.conflict.detected", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"record_id": row.id, "client_id": client_id, "base_version": base_version,
                  "server_version": row.version, "client_content_hash": content_hash},
    )
    session.flush()
    return conflict


def list_sync_records(session: Session, tenant_id: str, limit: int = 50) -> list[dict]:
    rows = session.execute(select(OfflineDraftRecord).where(
        OfflineDraftRecord.tenant_id == tenant_id
    ).order_by(OfflineDraftRecord.updated_at.desc()).limit(limit)).scalars().all()
    return [{
        "record_id": row.id, "client_id": row.client_id, "device_id": row.device_id,
        "version": row.version, "content_hash": row.content_hash, "status": row.status,
        "updated_at": row.updated_at.isoformat(),
    } for row in rows]
