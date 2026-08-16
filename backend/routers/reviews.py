"""Reviewer inbox and conflict-resolution APIs."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from persistence.database import session_scope
from security import Actor, require_roles
from services.review_workflow import (
    ReviewNotFound, ReviewVersionConflict, decide_record, get_review_record,
    list_review_queue, resolve_conflict,
)
from services.review_operations import (
    AssignmentForbidden, AssignmentNotFound, AssignmentVersionConflict,
    assign_record, list_notifications, list_sla_policy, mark_notification_read,
    scan_escalations, update_sla_policy, workload_summary,
)


router = APIRouter(prefix="/api/reviews", tags=["review workflow"])


class DecisionRequest(BaseModel):
    expected_version: int = Field(ge=1)
    action: Literal["approve", "reject", "request_changes"]
    note: str = Field(default="", max_length=2000)


class ResolutionRequest(BaseModel):
    expected_server_version: int = Field(ge=1)
    resolution: Literal["keep_server", "accept_offline"]
    note: str = Field(default="", max_length=2000)


class AssignmentRequest(BaseModel):
    assignee_id: str = Field(min_length=1, max_length=120)
    priority: Literal["urgent", "high", "normal", "low"] = "normal"
    due_at: datetime | None = None
    expected_assignment_version: int = Field(default=0, ge=0)


class SlaPolicyRequest(BaseModel):
    target_minutes: int = Field(ge=15, le=10080)
    expected_version: int = Field(ge=1)


def _conflict(exc: ReviewVersionConflict) -> HTTPException:
    return HTTPException(status_code=409, detail={
        "message": "The review item changed. Refresh before deciding.",
        "current_version": exc.current_version,
        "current_status": exc.current_status,
    })


@router.get("/queue")
async def queue(
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
    limit: int = Query(default=100, ge=1, le=200),
):
    with session_scope() as session:
        return list_review_queue(session, actor, limit)


@router.get("/workload")
async def workload(actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))]):
    with session_scope() as session:
        return workload_summary(session, actor)


@router.get("/sla-policy")
async def sla_policy(actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))]):
    with session_scope() as session:
        return list_sla_policy(session, actor)


@router.put("/sla-policy/{priority}")
async def save_sla_policy(
    priority: Literal["urgent", "high", "normal", "low"], request: SlaPolicyRequest,
    actor: Annotated[Actor, Depends(require_roles("admin"))],
):
    try:
        with session_scope() as session:
            return update_sla_policy(
                session, priority=priority, target_minutes=request.target_minutes,
                expected_version=request.expected_version, actor=actor,
            )
    except AssignmentVersionConflict as exc:
        raise HTTPException(status_code=409, detail={
            "message": "The SLA policy changed. Refresh before saving.",
            "current_version": exc.current_version,
        }) from exc


@router.put("/records/{record_id}/assignment")
async def assignment(
    record_id: str, request: AssignmentRequest,
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
):
    try:
        with session_scope() as session:
            return assign_record(
                session, record_id=record_id, assignee_id=request.assignee_id,
                priority=request.priority, due_at=request.due_at,
                expected_assignment_version=request.expected_assignment_version, actor=actor,
            )
    except AssignmentNotFound as exc:
        raise HTTPException(status_code=404, detail="Review record not found.") from exc
    except AssignmentForbidden as exc:
        raise HTTPException(status_code=403, detail="Reviewers may only assign work to themselves.") from exc
    except AssignmentVersionConflict as exc:
        raise HTTPException(status_code=409, detail={
            "message": "The assignment changed. Refresh before saving.",
            "current_version": exc.current_version,
        }) from exc


@router.post("/escalations/scan")
async def escalation_scan(
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
):
    with session_scope() as session:
        return scan_escalations(session, actor)


@router.get("/notifications")
async def notifications(
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
    status: Literal["unread", "all"] = "unread",
    limit: int = Query(default=50, ge=1, le=100),
):
    with session_scope() as session:
        return list_notifications(session, actor, status, limit)


@router.post("/notifications/{notification_id}/read")
async def read_notification(
    notification_id: str,
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
):
    try:
        with session_scope() as session:
            return mark_notification_read(session, notification_id, actor)
    except AssignmentNotFound as exc:
        raise HTTPException(status_code=404, detail="Notification not found.") from exc


@router.get("/records/{record_id}")
async def record(
    record_id: str,
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
):
    try:
        with session_scope() as session:
            return get_review_record(session, actor.tenant_id, record_id)
    except ReviewNotFound as exc:
        raise HTTPException(status_code=404, detail="Review record not found.") from exc


@router.post("/records/{record_id}/decisions")
async def decision(
    record_id: str, request: DecisionRequest,
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
):
    try:
        with session_scope() as session:
            return decide_record(
                session, record_id=record_id, expected_version=request.expected_version,
                action=request.action, note=request.note, actor=actor,
            )
    except ReviewNotFound as exc:
        raise HTTPException(status_code=404, detail="Review record not found.") from exc
    except AssignmentForbidden as exc:
        raise HTTPException(status_code=403, detail="Claim this review assignment before deciding.") from exc
    except ReviewVersionConflict as exc:
        raise _conflict(exc) from exc


@router.post("/conflicts/{conflict_id}/resolve")
async def resolve(
    conflict_id: str, request: ResolutionRequest,
    actor: Annotated[Actor, Depends(require_roles("reviewer", "admin"))],
):
    try:
        with session_scope() as session:
            return resolve_conflict(
                session, conflict_id=conflict_id,
                expected_server_version=request.expected_server_version,
                resolution=request.resolution, note=request.note, actor=actor,
            )
    except ReviewNotFound as exc:
        raise HTTPException(status_code=404, detail="Conflict not found.") from exc
    except AssignmentForbidden as exc:
        raise HTTPException(status_code=403, detail="Claim this review assignment before resolving.") from exc
    except ReviewVersionConflict as exc:
        raise _conflict(exc) from exc
