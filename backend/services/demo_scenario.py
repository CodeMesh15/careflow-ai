"""Deterministic synthetic pilot data for local demonstrations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from persistence.models import (
    AuditEvent,
    EvaluationRun,
    IntegrationConnector,
    IntegrationDelivery,
    IntegrationMapping,
    IntegrationReceipt,
    OfflineConflictRecord,
    OfflineDraftRecord,
    OfflineSyncReceipt,
    ReviewAssignment,
    ReviewDecision,
    ReviewNotification,
    ReviewSlaPolicy,
)
from security import Actor
from services.evaluation_runs import execute_evaluation_run
from services.integration_hub import (
    dispatch_delivery,
    enqueue_delivery,
    upsert_mapping,
)
from services.offline_sync import capture_sync_conflict, sync_draft
from services.review_operations import (
    assign_record,
    ensure_sla_policies,
    scan_escalations,
)
from services.review_workflow import decide_record


SCENARIO_VERSION = "dexter-pilot-v1"

TENANT_MODELS = (
    ReviewNotification,
    ReviewDecision,
    ReviewAssignment,
    ReviewSlaPolicy,
    OfflineConflictRecord,
    OfflineSyncReceipt,
    OfflineDraftRecord,
    IntegrationReceipt,
    IntegrationDelivery,
    IntegrationMapping,
    IntegrationConnector,
    EvaluationRun,
    AuditEvent,
)


def _count(session: Session, model, tenant_id: str, *criteria) -> int:
    statement = select(func.count()).select_from(model).where(model.tenant_id == tenant_id, *criteria)
    return int(session.execute(statement).scalar_one())


def scenario_status(session: Session, actor: Actor) -> dict:
    tenant_id = actor.tenant_id
    now = datetime.now(timezone.utc)
    return {
        "scenario_version": SCENARIO_VERSION,
        "tenant_id": tenant_id,
        "synthetic_data": True,
        "counts": {
            "records": _count(session, OfflineDraftRecord, tenant_id),
            "pending_review": _count(
                session,
                OfflineDraftRecord,
                tenant_id,
                OfflineDraftRecord.status.in_(("pending_review", "changes_requested")),
            ),
            "open_conflicts": _count(
                session, OfflineConflictRecord, tenant_id, OfflineConflictRecord.status == "open"
            ),
            "active_assignments": _count(
                session, ReviewAssignment, tenant_id, ReviewAssignment.status == "assigned"
            ),
            "overdue_assignments": _count(
                session,
                ReviewAssignment,
                tenant_id,
                ReviewAssignment.status == "assigned",
                ReviewAssignment.due_at <= now,
            ),
            "evaluation_runs": _count(session, EvaluationRun, tenant_id),
            "deliveries": _count(session, IntegrationDelivery, tenant_id),
            "delivered": _count(
                session, IntegrationDelivery, tenant_id, IntegrationDelivery.status == "delivered"
            ),
            "audit_events": _count(session, AuditEvent, tenant_id),
        },
    }


def _payload(reference: str, transcript: str, category: str = "Verlaufsdokumentation") -> dict:
    return {
        "resident_reference": reference,
        "category": category,
        "locale": "de",
        "datetime": datetime.now(timezone.utc).isoformat(),
        "transcript": transcript,
    }


def _sync(session: Session, actor: Actor, key: str, payload: dict, base_version: int = 0) -> dict:
    return sync_draft(
        session,
        client_id=f"pilot-{key}",
        device_id="managed-pilot-device-01",
        base_version=base_version,
        payload=payload,
        actor=actor,
    )


def reset_scenario(session: Session, actor: Actor) -> dict:
    for model in TENANT_MODELS:
        session.execute(delete(model).where(model.tenant_id == actor.tenant_id))
    session.flush()

    ensure_sla_policies(session, actor.tenant_id, actor.actor_id)

    urgent = _sync(
        session,
        actor,
        "urgent-review",
        _payload(
            "SYN-104",
            "Frau M. berichtet Schwindel beim Aufstehen. Blutdruck 92 zu 58. "
            "Sie wurde begleitet hingesetzt. Erneute Kontrolle im Spaetdienst erforderlich.",
        ),
    )
    assign_record(
        session,
        record_id=urgent["record_id"],
        assignee_id=actor.actor_id,
        priority="urgent",
        due_at=datetime.now(timezone.utc) - timedelta(minutes=20),
        expected_assignment_version=0,
        actor=actor,
    )

    unassigned = _sync(
        session,
        actor,
        "unassigned",
        _payload(
            "SYN-208",
            "Herr M. hat das Mittagessen zur Haelfte gegessen und 300 Milliliter getrunken. "
            "Keine Uebelkeit angegeben.",
        ),
    )

    conflict = _sync(
        session,
        actor,
        "offline-conflict",
        _payload(
            "SYN-311",
            "Wundverband trocken und intakt. Keine Roetung sichtbar. Kontrolle morgen.",
            "Wunddokumentation",
        ),
    )
    _sync(
        session,
        actor,
        "offline-conflict",
        _payload(
            "SYN-311",
            "Wundverband gewechselt. Wundrand reizlos. Kein Sekret sichtbar. Kontrolle morgen.",
            "Wunddokumentation",
        ),
        base_version=1,
    )
    capture_sync_conflict(
        session,
        client_id="pilot-offline-conflict",
        device_id="managed-pilot-device-02",
        base_version=1,
        payload=_payload(
            "SYN-311",
            "Offline erfasst: Wundrand leicht geroetet. Foto nach Einwilligung aufgenommen. "
            "Ruecksprache im Fruehdienst.",
            "Wunddokumentation",
        ),
        actor=actor,
        current_version=2,
    )
    assign_record(
        session,
        record_id=conflict["record_id"],
        assignee_id=actor.actor_id,
        priority="high",
        due_at=datetime.now(timezone.utc) + timedelta(minutes=90),
        expected_assignment_version=0,
        actor=actor,
    )

    approved = _sync(
        session,
        actor,
        "approved",
        _payload(
            "SYN-405",
            "Herr K. ging mit Rollator und Begleitung zehn Meter. Gangbild stabil. "
            "Keine Schmerzen angegeben.",
        ),
    )
    assign_record(
        session,
        record_id=approved["record_id"],
        assignee_id=actor.actor_id,
        priority="normal",
        due_at=datetime.now(timezone.utc) + timedelta(hours=4),
        expected_assignment_version=0,
        actor=actor,
    )
    decide_record(
        session,
        record_id=approved["record_id"],
        expected_version=1,
        action="approve",
        note="Synthetic pilot record reviewed against its source.",
        actor=actor,
    )

    scan_escalations(session, actor)
    evaluation = execute_evaluation_run(session, "clinical-risk-v1.0.0", actor)

    upsert_mapping(
        session,
        "sandbox-fhir",
        "Composition",
        {
            "resident_reference": "subject.reference",
            "transcript": "section.text.div",
            "status": "status",
        },
        actor,
    )
    bundle = {
        "resourceType": "Bundle",
        "type": "document",
        "identifier": {"system": "urn:careflow:synthetic", "value": SCENARIO_VERSION},
        "entry": [{"resource": {"resourceType": "Composition", "status": "preliminary"}}],
    }
    delivery, _ = enqueue_delivery(
        session, "sandbox-fhir", f"{SCENARIO_VERSION}-delivery", bundle, actor
    )
    delivery = dispatch_delivery(session, delivery["id"], actor)
    session.flush()

    return {
        **scenario_status(session, actor),
        "records": {
            "urgent": urgent["record_id"],
            "unassigned": unassigned["record_id"],
            "conflict": conflict["record_id"],
            "approved": approved["record_id"],
        },
        "evaluation_run_id": evaluation["id"],
        "delivery_id": delivery["id"],
    }
