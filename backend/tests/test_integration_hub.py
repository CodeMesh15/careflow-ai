"""Integration queue reliability and isolation tests."""

import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from persistence.models import Base, IntegrationDelivery, IntegrationReceipt
from security import Actor
from services.integration_hub import (
    AdapterResult, DeliveryFailure, IntegrationConflict, IntegrationNotFound,
    dispatch_delivery, enqueue_delivery, list_connectors, list_deliveries,
    list_mappings, register_connector_adapter, retry_delivery, upsert_mapping,
)


def bundle(marker="resident-secret-marker"):
    return {
        "resourceType": "Bundle",
        "type": "document",
        "id": "bundle-1",
        "entry": [{"resource": {"resourceType": "Composition", "title": marker}}],
    }


class FailsOnceAdapter:
    def __init__(self):
        self.calls = 0

    def deliver(self, _payload, payload_hash, idempotency_key):
        self.calls += 1
        if self.calls == 1:
            raise DeliveryFailure("temporary_timeout")
        return AdapterResult(f"retry-{idempotency_key}", 202, payload_hash, {"accepted": True})


class MismatchAdapter:
    def deliver(self, _payload, _payload_hash, idempotency_key):
        return AdapterResult(f"mismatch-{idempotency_key}", 202, "0" * 64, {"accepted": True})


class IntegrationHubTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine, expire_on_commit=False)
        self.admin = Actor("admin-a", "admin", "tenant-a")

    def tearDown(self):
        register_connector_adapter("sandbox-fhir", None)
        from services.integration_hub import SandboxFhirAdapter
        register_connector_adapter("sandbox-fhir", SandboxFhirAdapter())
        self.session.close()
        self.engine.dispose()

    def test_connector_registry_exposes_sandbox_and_disabled_partner_boundaries(self):
        connectors = list_connectors(self.session, "tenant-a")
        self.assertEqual(len(connectors), 3)
        self.assertEqual(next(row for row in connectors if row["key"] == "sandbox-fhir")["status"], "active")
        self.assertTrue(all(
            row["status"] == "disabled" for row in connectors if row["mode"] == "partner"
        ))

    def test_mapping_versions_are_tenant_scoped(self):
        first = upsert_mapping(
            self.session, "sandbox-fhir", "Composition",
            {"resident_reference": "Composition.subject.reference"}, self.admin,
        )
        second = upsert_mapping(
            self.session, "sandbox-fhir", "Composition",
            {"resident_reference": "Composition.subject.identifier"}, self.admin,
        )
        self.assertEqual((first["version"], second["version"]), (1, 2))
        self.assertEqual(len(list_mappings(self.session, "tenant-a")), 1)
        self.assertEqual(list_mappings(self.session, "tenant-b"), [])

    def test_delivery_payload_is_encrypted_and_idempotent(self):
        created, was_created = enqueue_delivery(
            self.session, "sandbox-fhir", "admission-0001", bundle(), self.admin
        )
        replay, replay_created = enqueue_delivery(
            self.session, "sandbox-fhir", "admission-0001", bundle(), self.admin
        )
        row = self.session.get(IntegrationDelivery, created["id"])
        self.assertTrue(was_created)
        self.assertFalse(replay_created)
        self.assertEqual(replay["id"], created["id"])
        self.assertNotIn("resident-secret-marker", row.payload_ciphertext)
        with self.assertRaises(IntegrationConflict):
            enqueue_delivery(
                self.session, "sandbox-fhir", "admission-0001", bundle("different"), self.admin
            )

    def test_disabled_partner_connector_cannot_receive_data(self):
        with self.assertRaises(IntegrationConflict):
            enqueue_delivery(
                self.session, "medifox-partner", "partner-0001", bundle(), self.admin
            )

    def test_successful_dispatch_persists_delivery_receipt(self):
        delivery, _ = enqueue_delivery(
            self.session, "sandbox-fhir", "delivery-0001", bundle(), self.admin
        )
        result = dispatch_delivery(self.session, delivery["id"], self.admin)
        receipts = self.session.execute(select(IntegrationReceipt)).scalars().all()
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["attempt_count"], 1)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].payload_hash, delivery["payload_hash"])

    def test_retryable_failure_is_queued_then_delivered(self):
        adapter = FailsOnceAdapter()
        register_connector_adapter("sandbox-fhir", adapter)
        delivery, _ = enqueue_delivery(
            self.session, "sandbox-fhir", "retry-0001", bundle(), self.admin
        )
        first = dispatch_delivery(self.session, delivery["id"], self.admin)
        second = dispatch_delivery(self.session, delivery["id"], self.admin)
        self.assertEqual((first["status"], second["status"]), ("queued", "delivered"))
        self.assertEqual(second["attempt_count"], 2)
        self.assertEqual(len(second["receipts"]), 2)

    def test_hash_mismatch_requires_reconciliation_and_tenant_isolation(self):
        register_connector_adapter("sandbox-fhir", MismatchAdapter())
        delivery, _ = enqueue_delivery(
            self.session, "sandbox-fhir", "reconcile-0001", bundle(), self.admin
        )
        result = dispatch_delivery(self.session, delivery["id"], self.admin)
        self.assertEqual(result["status"], "reconciliation_required")
        self.assertEqual(result["error_code"], "payload_hash_mismatch")
        self.assertEqual(retry_delivery(self.session, delivery["id"], self.admin)["status"], "queued")
        with self.assertRaises(IntegrationNotFound):
            dispatch_delivery(
                self.session, delivery["id"], Actor("admin-b", "admin", "tenant-b")
            )
        self.assertEqual(list_deliveries(self.session, "tenant-b"), [])


if __name__ == "__main__":
    unittest.main()
