"""Offline draft synchronization API."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from persistence.database import session_scope
from security import Actor, require_roles
from services.offline_sync import (
    SyncConflict, capture_sync_conflict, list_sync_records, sync_draft,
)


router = APIRouter(prefix="/api/offline", tags=["offline synchronization"])


class SyncRequest(BaseModel):
    client_id: str = Field(min_length=8, max_length=80)
    device_id: str = Field(min_length=8, max_length=80)
    base_version: int = Field(default=0, ge=0)
    payload: dict[str, Any]


@router.post("/sync")
async def synchronize(
    request: SyncRequest,
    actor: Annotated[Actor, Depends(require_roles("nurse", "admin"))],
):
    conflict_detail = None
    with session_scope() as session:
        try:
            return sync_draft(
                session, client_id=request.client_id, device_id=request.device_id,
                base_version=request.base_version, payload=request.payload, actor=actor,
            )
        except SyncConflict as exc:
            conflict = capture_sync_conflict(
                session, client_id=request.client_id, device_id=request.device_id,
                base_version=request.base_version, payload=request.payload, actor=actor,
                current_version=exc.current_version,
            )
            conflict_detail = {
            "message": "Offline draft conflicts with a newer server version.",
            "current_version": exc.current_version, "current_hash": exc.current_hash,
            "conflict_id": conflict.id if conflict else None,
        }
    raise HTTPException(status_code=409, detail=conflict_detail)


@router.get("/records")
async def records(
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
    limit: int = Query(default=50, ge=1, le=100),
):
    with session_scope() as session:
        return {"records": list_sync_records(session, actor.tenant_id, limit), "tenant_id": actor.tenant_id}
