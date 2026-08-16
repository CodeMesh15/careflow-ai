"""Durable, tenant-scoped connector queue with receipts and reconciliation."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from persistence.models import IntegrationConnector, IntegrationDelivery, IntegrationMapping, IntegrationReceipt
from security import Actor
from services.audit_log import append_audit_event
from services.field_encryption import EncryptedJson, decrypt_json, encrypt_json


class IntegrationConflict(ValueError):
    pass


class IntegrationNotFound(KeyError):
    pass


@dataclass(frozen=True)
class AdapterResult:
    external_id: str
    response_code: int
    payload_hash: str
    details: dict


class DeliveryFailure(RuntimeError):
    def __init__(self, code: str, retryable: bool = True):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


class ConnectorAdapter(Protocol):
    def deliver(self, payload: dict, payload_hash: str, idempotency_key: str) -> AdapterResult: ...


class SandboxFhirAdapter:
    def deliver(self, payload: dict, payload_hash: str, idempotency_key: str) -> AdapterResult:
        if payload.get("resourceType") != "Bundle" or payload.get("type") != "document":
            raise DeliveryFailure("invalid_fhir_document", retryable=False)
        return AdapterResult(
            external_id=f"sandbox-{idempotency_key[:32]}",
            response_code=202,
            payload_hash=payload_hash,
            details={"environment": "sandbox", "accepted": True},
        )


_adapters: dict[str, ConnectorAdapter] = {"sandbox-fhir": SandboxFhirAdapter()}


def register_connector_adapter(connector_key: str, adapter: ConnectorAdapter | None) -> None:
    if adapter is None:
        _adapters.pop(connector_key, None)
    else:
        _adapters[connector_key] = adapter


CONNECTOR_DEFAULTS = (
    ("sandbox-fhir", "FHIR R4 Sandbox", "fhir-r4", "sandbox", "active", ["document-write", "receipt"]),
    ("medifox-partner", "MEDIFOX DAN Partner API", "vendor-api", "partner", "disabled", ["mapping"]),
    ("vivendi-partner", "Vivendi Partner API", "vendor-api", "partner", "disabled", ["mapping"]),
)


def _canonical(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def ensure_connectors(session: Session, tenant_id: str) -> None:
    existing = set(session.execute(select(IntegrationConnector.connector_key).where(
        IntegrationConnector.tenant_id == tenant_id
    )).scalars())
    for key, name, connector_type, mode, status, capabilities in CONNECTOR_DEFAULTS:
        if key not in existing:
            session.add(IntegrationConnector(
                id=str(uuid4()), tenant_id=tenant_id, connector_key=key, name=name,
                connector_type=connector_type, mode=mode, status=status,
                capabilities_json=_canonical({"capabilities": capabilities}),
            ))
    session.flush()


def serialize_connector(row: IntegrationConnector) -> dict:
    return {
        "key": row.connector_key, "name": row.name, "type": row.connector_type,
        "mode": row.mode, "status": row.status,
        "capabilities": json.loads(row.capabilities_json)["capabilities"],
        "last_success_at": row.last_success_at.isoformat() if row.last_success_at else None,
    }


def list_connectors(session: Session, tenant_id: str) -> list[dict]:
    ensure_connectors(session, tenant_id)
    rows = session.execute(select(IntegrationConnector).where(
        IntegrationConnector.tenant_id == tenant_id
    ).order_by(IntegrationConnector.mode, IntegrationConnector.name)).scalars().all()
    return [serialize_connector(row) for row in rows]


def upsert_mapping(session: Session, connector_key: str, resource_type: str, mappings: dict, actor: Actor) -> dict:
    ensure_connectors(session, actor.tenant_id)
    connector = session.execute(select(IntegrationConnector).where(
        IntegrationConnector.tenant_id == actor.tenant_id,
        IntegrationConnector.connector_key == connector_key,
    )).scalar_one_or_none()
    if not connector:
        raise IntegrationNotFound(connector_key)
    row = session.execute(select(IntegrationMapping).where(
        IntegrationMapping.tenant_id == actor.tenant_id,
        IntegrationMapping.connector_id == connector.id,
        IntegrationMapping.resource_type == resource_type,
    )).scalar_one_or_none()
    if row:
        row.version += 1
        row.mappings_json = _canonical(mappings)
        row.actor_id = actor.actor_id
    else:
        row = IntegrationMapping(
            id=str(uuid4()), tenant_id=actor.tenant_id, connector_id=connector.id,
            resource_type=resource_type, version=1, mappings_json=_canonical(mappings),
            actor_id=actor.actor_id,
        )
        session.add(row)
    session.flush()
    append_audit_event(
        session, aggregate_type="integration_mapping", aggregate_id=row.id,
        action="integration.mapping.updated", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"connector_key": connector_key, "resource_type": resource_type, "version": row.version},
    )
    return {"connector_key": connector_key, "resource_type": resource_type, "version": row.version, "mappings": mappings}


def list_mappings(session: Session, tenant_id: str) -> list[dict]:
    ensure_connectors(session, tenant_id)
    connectors = {row.id: row.connector_key for row in session.execute(select(IntegrationConnector).where(
        IntegrationConnector.tenant_id == tenant_id
    )).scalars()}
    rows = session.execute(select(IntegrationMapping).where(
        IntegrationMapping.tenant_id == tenant_id
    ).order_by(IntegrationMapping.updated_at.desc())).scalars().all()
    return [{"connector_key": connectors[row.connector_id], "resource_type": row.resource_type,
             "version": row.version, "mappings": json.loads(row.mappings_json)}
            for row in rows]


def _delivery_payload(row: IntegrationDelivery) -> dict:
    return decrypt_json(EncryptedJson(
        ciphertext=row.payload_ciphertext, payload_nonce=row.payload_nonce,
        encrypted_data_key=row.encrypted_data_key, key_wrap_nonce=row.key_wrap_nonce,
        key_id=row.encryption_key_id, version=row.encryption_version,
    ), tenant_id=row.tenant_id, purpose="integration-delivery", record_id=row.id)


def enqueue_delivery(session: Session, connector_key: str, idempotency_key: str, bundle: dict, actor: Actor) -> tuple[dict, bool]:
    ensure_connectors(session, actor.tenant_id)
    connector = session.execute(select(IntegrationConnector).where(
        IntegrationConnector.tenant_id == actor.tenant_id,
        IntegrationConnector.connector_key == connector_key,
    )).scalar_one_or_none()
    if not connector:
        raise IntegrationNotFound(connector_key)
    if connector.status != "active":
        raise IntegrationConflict("Connector is disabled until partner credentials and approval are configured.")
    payload_hash = hashlib.sha256(_canonical(bundle).encode()).hexdigest()
    existing = session.execute(select(IntegrationDelivery).where(
        IntegrationDelivery.tenant_id == actor.tenant_id,
        IntegrationDelivery.idempotency_key == idempotency_key,
    )).scalar_one_or_none()
    if existing:
        if existing.payload_hash != payload_hash or existing.connector_id != connector.id:
            raise IntegrationConflict("Idempotency key was already used for a different delivery.")
        return serialize_delivery(session, existing), False
    delivery_id = str(uuid4())
    encrypted = encrypt_json(bundle, tenant_id=actor.tenant_id, purpose="integration-delivery", record_id=delivery_id)
    row = IntegrationDelivery(
        id=delivery_id, tenant_id=actor.tenant_id, connector_id=connector.id,
        idempotency_key=idempotency_key, payload_type="fhir-document-bundle",
        payload_hash=payload_hash, payload_ciphertext=encrypted.ciphertext,
        encryption_version=encrypted.version, encryption_key_id=encrypted.key_id,
        encrypted_data_key=encrypted.encrypted_data_key, key_wrap_nonce=encrypted.key_wrap_nonce,
        payload_nonce=encrypted.payload_nonce, status="queued", attempt_count=0,
        max_attempts=3, created_by=actor.actor_id,
    )
    session.add(row)
    append_audit_event(
        session, aggregate_type="integration_delivery", aggregate_id=delivery_id,
        action="integration.delivery.queued", actor_id=actor.actor_id, actor_role=actor.role,
        tenant_id=actor.tenant_id,
        metadata={"connector_key": connector_key, "payload_hash": payload_hash, "idempotency_key": idempotency_key},
    )
    session.flush()
    return serialize_delivery(session, row), True


def serialize_delivery(session: Session, row: IntegrationDelivery) -> dict:
    connector = session.get(IntegrationConnector, row.connector_id)
    receipts = session.execute(select(IntegrationReceipt).where(
        IntegrationReceipt.delivery_id == row.id, IntegrationReceipt.tenant_id == row.tenant_id
    ).order_by(IntegrationReceipt.attempt_number.desc())).scalars().all()
    return {
        "id": row.id, "connector_key": connector.connector_key if connector else "unknown",
        "idempotency_key": row.idempotency_key, "payload_type": row.payload_type,
        "payload_hash": row.payload_hash, "status": row.status,
        "attempt_count": row.attempt_count, "max_attempts": row.max_attempts,
        "error_code": row.error_code, "created_at": row.created_at.isoformat(),
        "receipts": [{
            "attempt": receipt.attempt_number, "status": receipt.status,
            "external_id": receipt.external_id, "response_code": receipt.response_code,
            "error_code": receipt.error_code, "created_at": receipt.created_at.isoformat(),
        } for receipt in receipts],
    }


def list_deliveries(session: Session, tenant_id: str, limit: int = 50) -> list[dict]:
    rows = session.execute(select(IntegrationDelivery).where(
        IntegrationDelivery.tenant_id == tenant_id
    ).order_by(IntegrationDelivery.created_at.desc()).limit(limit)).scalars().all()
    return [serialize_delivery(session, row) for row in rows]


def dispatch_delivery(session: Session, delivery_id: str, actor: Actor) -> dict:
    row = session.execute(select(IntegrationDelivery).where(
        IntegrationDelivery.id == delivery_id, IntegrationDelivery.tenant_id == actor.tenant_id
    )).scalar_one_or_none()
    if not row:
        raise IntegrationNotFound(delivery_id)
    if row.status == "delivered":
        return serialize_delivery(session, row)
    if row.status == "failed" and row.attempt_count >= row.max_attempts:
        raise IntegrationConflict("Delivery exhausted its retry budget.")
    connector = session.get(IntegrationConnector, row.connector_id)
    adapter = _adapters.get(connector.connector_key if connector else "")
    if not adapter:
        raise IntegrationConflict("No approved adapter is configured for this connector.")
    row.attempt_count += 1
    try:
        result = adapter.deliver(_delivery_payload(row), row.payload_hash, row.idempotency_key)
        reconciled = result.payload_hash == row.payload_hash
        row.status = "delivered" if reconciled else "reconciliation_required"
        row.error_code = None if reconciled else "payload_hash_mismatch"
        if reconciled and connector:
            connector.last_success_at = datetime.now(timezone.utc)
        receipt = IntegrationReceipt(
            id=str(uuid4()), tenant_id=actor.tenant_id, delivery_id=row.id,
            attempt_number=row.attempt_count, status=row.status, external_id=result.external_id,
            response_code=result.response_code, payload_hash=result.payload_hash,
            error_code=row.error_code, details_json=_canonical(result.details),
        )
    except DeliveryFailure as exc:
        row.status = "queued" if exc.retryable and row.attempt_count < row.max_attempts else "failed"
        row.error_code = exc.code
        receipt = IntegrationReceipt(
            id=str(uuid4()), tenant_id=actor.tenant_id, delivery_id=row.id,
            attempt_number=row.attempt_count, status=row.status, external_id=None,
            response_code=None, payload_hash=row.payload_hash, error_code=exc.code,
            details_json=_canonical({"retryable": exc.retryable}),
        )
    session.add(receipt)
    append_audit_event(
        session, aggregate_type="integration_delivery", aggregate_id=row.id,
        action=f"integration.delivery.{row.status}", actor_id=actor.actor_id,
        actor_role=actor.role, tenant_id=actor.tenant_id,
        metadata={"attempt": row.attempt_count, "status": row.status, "error_code": row.error_code},
    )
    session.flush()
    return serialize_delivery(session, row)


def retry_delivery(session: Session, delivery_id: str, actor: Actor) -> dict:
    row = session.execute(select(IntegrationDelivery).where(
        IntegrationDelivery.id == delivery_id, IntegrationDelivery.tenant_id == actor.tenant_id
    )).scalar_one_or_none()
    if not row:
        raise IntegrationNotFound(delivery_id)
    if row.status not in {"failed", "reconciliation_required"}:
        raise IntegrationConflict("Only failed or unreconciled deliveries can be retried.")
    row.status = "queued"
    row.error_code = None
    row.attempt_count = 0
    session.flush()
    return serialize_delivery(session, row)
