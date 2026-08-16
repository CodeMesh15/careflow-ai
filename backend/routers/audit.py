"""Audit event history and chain verification APIs."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from persistence.database import session_scope
from persistence.models import AuditEvent
from security import Actor, require_roles
from services.audit_log import append_audit_event, read_audit_metadata, verify_audit_chain

router = APIRouter(prefix="/api/audit", tags=["audit trail"])

ALLOWED_ACTIONS = {
    "documentation.approved",
    "documentation.overridden",
    "fhir.exported",
    "safety.acknowledged",
}


class AuditEventRequest(BaseModel):
    aggregate_type: str = Field(min_length=1, max_length=80)
    aggregate_id: str = Field(min_length=1, max_length=120)
    action: str = Field(min_length=1, max_length=120)
    metadata: dict = Field(default_factory=dict)


@router.post("/events", status_code=201)
async def create_event(
    request: AuditEventRequest,
    actor: Annotated[Actor, Depends(require_roles("nurse", "reviewer", "admin"))],
):
    if request.action not in ALLOWED_ACTIONS:
        raise HTTPException(status_code=422, detail="Unsupported auditable action.")
    with session_scope() as session:
        event = append_audit_event(
            session,
            aggregate_type=request.aggregate_type,
            aggregate_id=request.aggregate_id,
            action=request.action,
            actor_id=actor.actor_id,
            actor_role=actor.role,
            tenant_id=actor.tenant_id,
            metadata=request.metadata,
        )
        return {
            "sequence": event.sequence,
            "event_id": event.event_id,
            "event_hash": event.event_hash,
            "created_at": event.created_at,
        }


@router.get("/events")
async def events(
    actor: Annotated[Actor, Depends(require_roles("evaluator", "reviewer", "admin"))],
    limit: int = Query(default=50, ge=1, le=200),
):
    with session_scope() as session:
        rows = session.execute(
            select(AuditEvent).where(AuditEvent.tenant_id == actor.tenant_id)
            .order_by(AuditEvent.sequence.desc()).limit(limit)
        ).scalars().all()
        return {
            "events": [{
                "sequence": row.sequence, "event_id": row.event_id,
                "aggregate_type": row.aggregate_type, "aggregate_id": row.aggregate_id,
                "action": row.action, "actor_id": row.actor_id, "actor_role": row.actor_role,
                "metadata": read_audit_metadata(row), "previous_hash": row.previous_hash,
                "event_hash": row.event_hash, "created_at": row.created_at,
                "signature_version": row.signature_version,
                "encryption_version": row.encryption_version,
                "encryption_key_id": row.encryption_key_id,
            } for row in rows],
            "actor_role": actor.role,
            "tenant_id": actor.tenant_id,
        }


@router.get("/verify")
async def verify(actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))]):
    with session_scope() as session:
        return {**verify_audit_chain(session, actor.tenant_id), "verified_by": actor.actor_id}
