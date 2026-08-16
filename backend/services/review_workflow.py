"""Tenant-scoped reviewer queue, decisions, and offline conflict resolution."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from persistence.models import (
    OfflineConflictRecord, OfflineDraftRecord, ReviewDecision,
)
from security import Actor
from services.audit_log import append_audit_event
from services.field_encryption import EncryptedJson, decrypt_json, encrypt_json
from services.review_operations import (
    assignment_map, assignment_payload, complete_record_assignment,
    require_assignment_access,
)


DECISION_STATUSES = {
    "approve": "approved",
    "reject": "rejected",
    "request_changes": "changes_requested",
}
RESOLUTIONS = {"keep_server", "accept_offline"}


@dataclass(frozen=True)
class ReviewVersionConflict(Exception):
    current_version: int
    current_status: str


class ReviewNotFound(Exception):
    pass


def _payload(row: OfflineDraftRecord | OfflineConflictRecord, purpose: str) -> dict:
    return decrypt_json(
        EncryptedJson(
            ciphertext=row.payload_ciphertext,
            payload_nonce=row.payload_nonce,
            encrypted_data_key=row.encrypted_data_key,
            key_wrap_nonce=row.key_wrap_nonce,
            key_id=row.encryption_key_id,
            version=row.encryption_version,
        ),
        tenant_id=row.tenant_id, purpose=purpose, record_id=row.id,
    )


def _note(row: ReviewDecision) -> str:
    value = decrypt_json(
        EncryptedJson(
            ciphertext=row.note_ciphertext,
            payload_nonce=row.payload_nonce,
            encrypted_data_key=row.encrypted_data_key,
            key_wrap_nonce=row.key_wrap_nonce,
            key_id=row.encryption_key_id,
            version=row.encryption_version,
        ),
        tenant_id=row.tenant_id, purpose="review-note", record_id=row.id,
    )
    return str(value.get("note", ""))


def _summary(payload: dict) -> dict:
    transcript = str(payload.get("transcript", "")).strip()
    return {
        "resident_reference": str(payload.get("resident_reference", ""))[:120],
        "category": str(payload.get("category", ""))[:80],
        "locale": str(payload.get("locale", ""))[:10],
        "captured_at": payload.get("datetime"),
        "transcript_excerpt": transcript[:220],
    }


def _decision(
    session: Session, *, row: OfflineDraftRecord, actor: Actor, action: str,
    note: str, conflict_id: str | None = None,
) -> ReviewDecision:
    decision = ReviewDecision(
        id=str(uuid4()), tenant_id=actor.tenant_id, record_id=row.id,
        conflict_id=conflict_id, record_version=row.version, action=action,
        note_ciphertext="", encryption_version=1, encryption_key_id="",
        encrypted_data_key="", key_wrap_nonce="", payload_nonce="",
        actor_id=actor.actor_id, actor_role=actor.role,
    )
    encrypted = encrypt_json(
        {"note": note}, tenant_id=actor.tenant_id,
        purpose="review-note", record_id=decision.id,
    )
    decision.note_ciphertext = encrypted.ciphertext
    decision.encryption_version = encrypted.version
    decision.encryption_key_id = encrypted.key_id
    decision.encrypted_data_key = encrypted.encrypted_data_key
    decision.key_wrap_nonce = encrypted.key_wrap_nonce
    decision.payload_nonce = encrypted.payload_nonce
    session.add(decision)
    return decision


def list_review_queue(session: Session, actor: Actor, limit: int = 100) -> dict:
    tenant_id = actor.tenant_id
    records = session.execute(
        select(OfflineDraftRecord).where(OfflineDraftRecord.tenant_id == tenant_id)
        .order_by(OfflineDraftRecord.updated_at.desc()).limit(limit)
    ).scalars().all()
    conflicts = session.execute(
        select(OfflineConflictRecord).where(
            OfflineConflictRecord.tenant_id == tenant_id,
            OfflineConflictRecord.status == "open",
        ).order_by(OfflineConflictRecord.created_at.desc()).limit(limit)
    ).scalars().all()
    assignments = assignment_map(session, tenant_id)
    items = []
    for row in records:
        assignment = assignment_payload(assignments.get(row.id))
        items.append({
            "kind": "draft", "record_id": row.id, "client_id": row.client_id,
            "version": row.version, "status": row.status, "assignment": assignment,
            "submitted_at": row.updated_at.isoformat(), "summary": _summary(_payload(row, "offline-draft")),
        })
    conflict_items = []
    for conflict in conflicts:
        row = next((item for item in records if item.id == conflict.record_id), None)
        if row is None:
            row = session.execute(select(OfflineDraftRecord).where(
                OfflineDraftRecord.tenant_id == tenant_id,
                OfflineDraftRecord.id == conflict.record_id,
            )).scalar_one_or_none()
        if row is None:
            continue
        conflict_items.append({
            "kind": "conflict", "conflict_id": conflict.id, "record_id": row.id,
            "client_id": conflict.client_id, "base_version": conflict.base_version,
            "server_version": conflict.server_version, "status": conflict.status,
            "assignment": assignment_payload(assignments.get(row.id)),
            "submitted_at": conflict.created_at.isoformat(),
            "server_summary": _summary(_payload(row, "offline-draft")),
            "offline_summary": _summary(_payload(conflict, "offline-conflict")),
        })
    counts = {
        "pending": sum(row.status in {"pending_review", "changes_requested"} for row in records),
        "approved": sum(row.status == "approved" for row in records),
        "rejected": sum(row.status == "rejected" for row in records),
        "conflicts": len(conflict_items),
        "mine": sum(
            row.status in {"pending_review", "changes_requested"}
            and assignments.get(row.id) is not None
            and assignments[row.id].status == "assigned"
            and assignments[row.id].assignee_id == actor.actor_id
            for row in records
        ),
        "unassigned": sum(
            row.status in {"pending_review", "changes_requested"}
            and (assignments.get(row.id) is None or assignments[row.id].status != "assigned")
            for row in records
        ),
        "overdue": sum(
            assignment_payload(assignments.get(row.id)) is not None
            and assignment_payload(assignments.get(row.id))["overdue"]
            for row in records
        ),
    }
    return {
        "items": conflict_items + items, "counts": counts,
        "tenant_id": tenant_id, "actor_id": actor.actor_id, "actor_role": actor.role,
    }


def get_review_record(session: Session, tenant_id: str, record_id: str) -> dict:
    row = session.execute(select(OfflineDraftRecord).where(
        OfflineDraftRecord.tenant_id == tenant_id,
        OfflineDraftRecord.id == record_id,
    )).scalar_one_or_none()
    if row is None:
        raise ReviewNotFound
    conflicts = session.execute(select(OfflineConflictRecord).where(
        OfflineConflictRecord.tenant_id == tenant_id,
        OfflineConflictRecord.record_id == row.id,
    ).order_by(OfflineConflictRecord.created_at.desc())).scalars().all()
    decisions = session.execute(select(ReviewDecision).where(
        ReviewDecision.tenant_id == tenant_id,
        ReviewDecision.record_id == row.id,
    ).order_by(ReviewDecision.created_at.desc())).scalars().all()
    assignment = assignment_payload(assignment_map(session, tenant_id).get(row.id))
    return {
        "record_id": row.id, "client_id": row.client_id, "device_id": row.device_id,
        "version": row.version, "status": row.status, "content_hash": row.content_hash,
        "payload": _payload(row, "offline-draft"), "updated_at": row.updated_at.isoformat(),
        "assignment": assignment,
        "conflicts": [{
            "conflict_id": conflict.id, "base_version": conflict.base_version,
            "server_version": conflict.server_version, "status": conflict.status,
            "resolution": conflict.resolution,
            "payload": _payload(conflict, "offline-conflict"),
            "created_at": conflict.created_at.isoformat(),
        } for conflict in conflicts],
        "decisions": [{
            "decision_id": decision.id, "action": decision.action,
            "record_version": decision.record_version, "note": _note(decision),
            "actor_id": decision.actor_id, "actor_role": decision.actor_role,
            "created_at": decision.created_at.isoformat(),
        } for decision in decisions],
    }


def decide_record(
    session: Session, *, record_id: str, expected_version: int,
    action: str, note: str, actor: Actor,
) -> dict:
    if action not in DECISION_STATUSES:
        raise ValueError("Unsupported review decision.")
    row = session.execute(select(OfflineDraftRecord).where(
        OfflineDraftRecord.tenant_id == actor.tenant_id,
        OfflineDraftRecord.id == record_id,
    )).scalar_one_or_none()
    if row is None:
        raise ReviewNotFound
    if row.version != expected_version:
        raise ReviewVersionConflict(row.version, row.status)
    require_assignment_access(session, record_id=row.id, actor=actor)
    row.status = DECISION_STATUSES[action]
    decision = _decision(session, row=row, actor=actor, action=action, note=note)
    complete_record_assignment(session, record_id=row.id, actor=actor, outcome=action)
    append_audit_event(
        session, aggregate_type="offline_draft", aggregate_id=row.id,
        action=f"review.draft.{action}", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"decision_id": decision.id, "record_version": row.version, "status": row.status},
    )
    session.flush()
    return {
        "decision_id": decision.id, "record_id": row.id,
        "version": row.version, "status": row.status,
    }


def resolve_conflict(
    session: Session, *, conflict_id: str, expected_server_version: int,
    resolution: str, note: str, actor: Actor,
) -> dict:
    if resolution not in RESOLUTIONS:
        raise ValueError("Unsupported conflict resolution.")
    conflict = session.execute(select(OfflineConflictRecord).where(
        OfflineConflictRecord.tenant_id == actor.tenant_id,
        OfflineConflictRecord.id == conflict_id,
    )).scalar_one_or_none()
    if conflict is None:
        raise ReviewNotFound
    row = session.execute(select(OfflineDraftRecord).where(
        OfflineDraftRecord.tenant_id == actor.tenant_id,
        OfflineDraftRecord.id == conflict.record_id,
    )).scalar_one_or_none()
    if row is None:
        raise ReviewNotFound
    if conflict.status != "open" or row.version != expected_server_version:
        raise ReviewVersionConflict(row.version, row.status)
    require_assignment_access(session, record_id=row.id, actor=actor)
    if resolution == "accept_offline":
        candidate = _payload(conflict, "offline-conflict")
        encrypted = encrypt_json(
            candidate, tenant_id=actor.tenant_id, purpose="offline-draft", record_id=row.id
        )
        row.version += 1
        row.device_id = conflict.device_id
        row.content_hash = conflict.client_content_hash
        row.payload_ciphertext = encrypted.ciphertext
        row.encryption_version = encrypted.version
        row.encryption_key_id = encrypted.key_id
        row.encrypted_data_key = encrypted.encrypted_data_key
        row.key_wrap_nonce = encrypted.key_wrap_nonce
        row.payload_nonce = encrypted.payload_nonce
        row.actor_id = actor.actor_id
    row.status = "pending_review"
    conflict.status = "resolved"
    conflict.resolution = resolution
    conflict.resolved_by = actor.actor_id
    conflict.resolved_at = datetime.now(timezone.utc)
    decision = _decision(
        session, row=row, actor=actor, action=f"conflict.{resolution}",
        note=note, conflict_id=conflict.id,
    )
    append_audit_event(
        session, aggregate_type="offline_conflict", aggregate_id=conflict.id,
        action=f"review.conflict.{resolution}", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"decision_id": decision.id, "record_id": row.id, "record_version": row.version},
    )
    session.flush()
    return {
        "decision_id": decision.id, "conflict_id": conflict.id,
        "record_id": row.id, "version": row.version,
        "record_status": row.status, "conflict_status": conflict.status,
        "resolution": conflict.resolution,
    }
