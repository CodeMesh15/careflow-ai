"""Reviewer assignment, SLA, workload, escalation, and notification operations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from persistence.models import (
    OfflineDraftRecord, ReviewAssignment, ReviewNotification, ReviewSlaPolicy,
)
from security import Actor
from services.audit_log import append_audit_event


DEFAULT_SLA_MINUTES = {"urgent": 30, "high": 120, "normal": 480, "low": 1440}
PRIORITIES = tuple(DEFAULT_SLA_MINUTES)


@dataclass(frozen=True)
class AssignmentVersionConflict(Exception):
    current_version: int


class AssignmentNotFound(Exception):
    pass


class AssignmentForbidden(Exception):
    pass


def _utc(value: datetime | None = None) -> datetime:
    value = value or datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _is_overdue(assignment: ReviewAssignment, now: datetime | None = None) -> bool:
    return assignment.status == "assigned" and _utc(assignment.due_at) <= _utc(now)


def assignment_payload(assignment: ReviewAssignment | None, now: datetime | None = None) -> dict | None:
    if assignment is None:
        return None
    return {
        "assignment_id": assignment.id,
        "assignee_id": assignment.assignee_id,
        "priority": assignment.priority,
        "due_at": _utc(assignment.due_at).isoformat(),
        "status": assignment.status,
        "version": assignment.version,
        "assigned_by": assignment.assigned_by,
        "overdue": _is_overdue(assignment, now),
        "completed_by": assignment.completed_by,
        "completed_at": _utc(assignment.completed_at).isoformat() if assignment.completed_at else None,
    }


def assignment_map(session: Session, tenant_id: str) -> dict[str, ReviewAssignment]:
    rows = session.execute(select(ReviewAssignment).where(
        ReviewAssignment.tenant_id == tenant_id
    )).scalars().all()
    return {row.record_id: row for row in rows}


def require_assignment_access(
    session: Session, *, record_id: str, actor: Actor,
) -> ReviewAssignment | None:
    assignment = session.execute(select(ReviewAssignment).where(
        ReviewAssignment.tenant_id == actor.tenant_id,
        ReviewAssignment.record_id == record_id,
        ReviewAssignment.status == "assigned",
    )).scalar_one_or_none()
    if actor.role != "admin" and (
        assignment is None or assignment.assignee_id != actor.actor_id
    ):
        raise AssignmentForbidden
    return assignment


def ensure_sla_policies(
    session: Session, tenant_id: str, actor_id: str = "system-default",
) -> list[ReviewSlaPolicy]:
    rows = session.execute(select(ReviewSlaPolicy).where(
        ReviewSlaPolicy.tenant_id == tenant_id
    )).scalars().all()
    by_priority = {row.priority: row for row in rows}
    for priority, minutes in DEFAULT_SLA_MINUTES.items():
        if priority not in by_priority:
            row = ReviewSlaPolicy(
                id=str(uuid4()), tenant_id=tenant_id, priority=priority,
                target_minutes=minutes, version=1, updated_by=actor_id,
            )
            session.add(row)
            by_priority[priority] = row
    session.flush()
    return [by_priority[priority] for priority in PRIORITIES]


def list_sla_policy(session: Session, actor: Actor) -> dict:
    rows = ensure_sla_policies(session, actor.tenant_id, actor.actor_id)
    return {
        "tenant_id": actor.tenant_id,
        "policies": [{
            "priority": row.priority, "target_minutes": row.target_minutes,
            "version": row.version, "updated_by": row.updated_by,
            "updated_at": _utc(row.updated_at).isoformat(),
        } for row in rows],
    }


def update_sla_policy(
    session: Session, *, priority: str, target_minutes: int,
    expected_version: int, actor: Actor,
) -> dict:
    if priority not in PRIORITIES:
        raise ValueError("Unsupported review priority.")
    rows = ensure_sla_policies(session, actor.tenant_id, actor.actor_id)
    row = next(item for item in rows if item.priority == priority)
    if row.version != expected_version:
        raise AssignmentVersionConflict(row.version)
    row.target_minutes = target_minutes
    row.version += 1
    row.updated_by = actor.actor_id
    append_audit_event(
        session, aggregate_type="review_sla_policy", aggregate_id=row.id,
        action="review.sla.updated", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"priority": priority, "target_minutes": target_minutes, "version": row.version},
    )
    session.flush()
    return {
        "priority": row.priority, "target_minutes": row.target_minutes,
        "version": row.version, "updated_by": row.updated_by,
    }


def _create_notification(
    session: Session, *, recipient_id: str, record_id: str,
    assignment: ReviewAssignment, kind: str, dedupe_key: str,
) -> ReviewNotification | None:
    existing = session.execute(select(ReviewNotification).where(
        ReviewNotification.tenant_id == assignment.tenant_id,
        ReviewNotification.recipient_id == recipient_id,
        ReviewNotification.dedupe_key == dedupe_key,
    )).scalar_one_or_none()
    if existing:
        return None
    row = ReviewNotification(
        id=str(uuid4()), tenant_id=assignment.tenant_id, recipient_id=recipient_id,
        record_id=record_id, assignment_id=assignment.id, kind=kind,
        dedupe_key=dedupe_key, status="unread",
    )
    session.add(row)
    session.flush()
    return row


def assign_record(
    session: Session, *, record_id: str, assignee_id: str, priority: str,
    due_at: datetime | None, expected_assignment_version: int, actor: Actor,
) -> dict:
    if priority not in PRIORITIES:
        raise ValueError("Unsupported review priority.")
    if actor.role != "admin" and assignee_id != actor.actor_id:
        raise AssignmentForbidden
    record = session.execute(select(OfflineDraftRecord).where(
        OfflineDraftRecord.tenant_id == actor.tenant_id,
        OfflineDraftRecord.id == record_id,
    )).scalar_one_or_none()
    if record is None:
        raise AssignmentNotFound
    if record.status in {"approved", "rejected"}:
        raise ValueError("Completed review records cannot be assigned.")
    assignment = session.execute(select(ReviewAssignment).where(
        ReviewAssignment.tenant_id == actor.tenant_id,
        ReviewAssignment.record_id == record_id,
    )).scalar_one_or_none()
    current_version = assignment.version if assignment else 0
    if current_version != expected_assignment_version:
        raise AssignmentVersionConflict(current_version)
    if due_at is None:
        policies = ensure_sla_policies(session, actor.tenant_id, actor.actor_id)
        target = next(row.target_minutes for row in policies if row.priority == priority)
        due_at = _utc() + timedelta(minutes=target)
    else:
        due_at = _utc(due_at)
    if assignment is None:
        assignment = ReviewAssignment(
            id=str(uuid4()), tenant_id=actor.tenant_id, record_id=record_id,
            assignee_id=assignee_id, priority=priority, due_at=due_at,
            status="assigned", version=1, assigned_by=actor.actor_id,
        )
        session.add(assignment)
    else:
        assignment.assignee_id = assignee_id
        assignment.priority = priority
        assignment.due_at = due_at
        assignment.status = "assigned"
        assignment.version += 1
        assignment.assigned_by = actor.actor_id
        assignment.completed_by = None
        assignment.completed_at = None
    session.flush()
    _create_notification(
        session, recipient_id=assignee_id, record_id=record_id,
        assignment=assignment, kind="review_assigned",
        dedupe_key=f"assigned:{assignment.id}:v{assignment.version}",
    )
    append_audit_event(
        session, aggregate_type="review_assignment", aggregate_id=assignment.id,
        action="review.assignment.updated", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={
            "record_id": record_id, "assignee_id": assignee_id,
            "priority": priority, "due_at": due_at.isoformat(),
            "assignment_version": assignment.version,
        },
    )
    session.flush()
    return assignment_payload(assignment)


def complete_record_assignment(
    session: Session, *, record_id: str, actor: Actor, outcome: str,
) -> ReviewAssignment | None:
    assignment = session.execute(select(ReviewAssignment).where(
        ReviewAssignment.tenant_id == actor.tenant_id,
        ReviewAssignment.record_id == record_id,
        ReviewAssignment.status == "assigned",
    )).scalar_one_or_none()
    if assignment is None:
        return None
    assignment.status = "completed"
    assignment.completed_by = actor.actor_id
    assignment.completed_at = _utc()
    append_audit_event(
        session, aggregate_type="review_assignment", aggregate_id=assignment.id,
        action="review.assignment.completed", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"record_id": record_id, "outcome": outcome, "assignment_version": assignment.version},
    )
    session.flush()
    return assignment


def scan_escalations(
    session: Session, actor: Actor, now: datetime | None = None,
) -> dict:
    now = _utc(now)
    assignments = session.execute(select(ReviewAssignment).where(
        ReviewAssignment.tenant_id == actor.tenant_id,
        ReviewAssignment.status == "assigned",
        ReviewAssignment.due_at <= now,
    )).scalars().all()
    created = []
    for assignment in assignments:
        notification = _create_notification(
            session, recipient_id=assignment.assignee_id, record_id=assignment.record_id,
            assignment=assignment, kind="review_overdue",
            dedupe_key=f"overdue:{assignment.id}:v{assignment.version}",
        )
        if notification:
            created.append(notification)
            append_audit_event(
                session, aggregate_type="review_assignment", aggregate_id=assignment.id,
                action="review.assignment.overdue", actor_id=actor.actor_id, actor_role=actor.role,
                tenant_id=actor.tenant_id,
                metadata={
                    "record_id": assignment.record_id, "assignee_id": assignment.assignee_id,
                    "priority": assignment.priority, "due_at": _utc(assignment.due_at).isoformat(),
                    "assignment_version": assignment.version,
                },
            )
    session.flush()
    return {"overdue_count": len(assignments), "notifications_created": len(created), "scanned_at": now.isoformat()}


def list_notifications(
    session: Session, actor: Actor, status: str = "unread", limit: int = 50,
) -> dict:
    statement = select(ReviewNotification).where(
        ReviewNotification.tenant_id == actor.tenant_id,
        ReviewNotification.recipient_id == actor.actor_id,
    )
    if status != "all":
        statement = statement.where(ReviewNotification.status == status)
    rows = session.execute(
        statement.order_by(ReviewNotification.created_at.desc()).limit(limit)
    ).scalars().all()
    return {
        "notifications": [{
            "notification_id": row.id, "record_id": row.record_id,
            "assignment_id": row.assignment_id, "kind": row.kind,
            "status": row.status, "created_at": _utc(row.created_at).isoformat(),
            "read_at": _utc(row.read_at).isoformat() if row.read_at else None,
        } for row in rows],
        "unread_count": session.execute(select(ReviewNotification).where(
            ReviewNotification.tenant_id == actor.tenant_id,
            ReviewNotification.recipient_id == actor.actor_id,
            ReviewNotification.status == "unread",
        )).scalars().all().__len__(),
        "recipient_id": actor.actor_id,
    }


def mark_notification_read(
    session: Session, notification_id: str, actor: Actor,
) -> dict:
    row = session.execute(select(ReviewNotification).where(
        ReviewNotification.tenant_id == actor.tenant_id,
        ReviewNotification.recipient_id == actor.actor_id,
        ReviewNotification.id == notification_id,
    )).scalar_one_or_none()
    if row is None:
        raise AssignmentNotFound
    if row.status == "unread":
        row.status = "read"
        row.read_at = _utc()
    session.flush()
    return {"notification_id": row.id, "status": row.status, "read_at": _utc(row.read_at).isoformat()}


def workload_summary(session: Session, actor: Actor) -> dict:
    assignments = session.execute(select(ReviewAssignment).where(
        ReviewAssignment.tenant_id == actor.tenant_id,
        ReviewAssignment.status == "assigned",
    )).scalars().all()
    grouped: dict[str, dict] = {}
    for assignment in assignments:
        row = grouped.setdefault(assignment.assignee_id, {
            "assignee_id": assignment.assignee_id, "assigned": 0,
            "overdue": 0, "urgent": 0, "high": 0,
        })
        row["assigned"] += 1
        row["overdue"] += int(_is_overdue(assignment))
        if assignment.priority in {"urgent", "high"}:
            row[assignment.priority] += 1
    return {
        "reviewers": sorted(grouped.values(), key=lambda item: (-item["overdue"], -item["assigned"], item["assignee_id"])),
        "total_assigned": len(assignments),
        "total_overdue": sum(_is_overdue(item) for item in assignments),
        "tenant_id": actor.tenant_id,
    }
