"""Offline synchronization encryption, replay, conflict, and isolation tests."""

import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from persistence.models import Base, OfflineDraftRecord, OfflineSyncReceipt
from security import Actor
from services.offline_sync import SyncConflict, list_sync_records, sync_draft


class OfflineSyncTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine, expire_on_commit=False)
        self.actor = Actor("nurse-a", "nurse", "tenant-a")
        self.payload = {
            "resident_reference": "resident-secret-14",
            "transcript": "Pain in right knee during transfer.",
            "category": "mobility",
        }

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_new_draft_is_encrypted_and_receipted(self):
        result = sync_draft(
            self.session, client_id="client-draft-001", device_id="device-001",
            base_version=0, payload=self.payload, actor=self.actor,
        )
        row = self.session.execute(select(OfflineDraftRecord)).scalar_one()
        receipts = self.session.execute(select(OfflineSyncReceipt)).scalars().all()
        self.assertEqual(result["version"], 1)
        self.assertTrue(result["delete_local"])
        self.assertNotIn("resident-secret-14", row.payload_ciphertext)
        self.assertEqual(len(receipts), 1)

    def test_identical_retry_is_idempotent(self):
        first = sync_draft(
            self.session, client_id="client-draft-002", device_id="device-001",
            base_version=0, payload=self.payload, actor=self.actor,
        )
        second = sync_draft(
            self.session, client_id="client-draft-002", device_id="device-001",
            base_version=0, payload=self.payload, actor=self.actor,
        )
        self.assertEqual(first["record_id"], second["record_id"])
        self.assertEqual(second["version"], 1)
        self.assertTrue(second["idempotent_replay"])

    def test_stale_base_version_returns_conflict(self):
        sync_draft(
            self.session, client_id="client-draft-003", device_id="device-001",
            base_version=0, payload=self.payload, actor=self.actor,
        )
        with self.assertRaises(SyncConflict) as conflict:
            sync_draft(
                self.session, client_id="client-draft-003", device_id="device-002",
                base_version=0, payload={**self.payload, "transcript": "Changed offline"},
                actor=self.actor,
            )
        self.assertEqual(conflict.exception.current_version, 1)

    def test_current_base_version_creates_next_version(self):
        sync_draft(
            self.session, client_id="client-draft-004", device_id="device-001",
            base_version=0, payload=self.payload, actor=self.actor,
        )
        result = sync_draft(
            self.session, client_id="client-draft-004", device_id="device-001",
            base_version=1, payload={**self.payload, "transcript": "Reviewed update"},
            actor=self.actor,
        )
        self.assertEqual(result["version"], 2)

    def test_record_metadata_is_tenant_isolated(self):
        sync_draft(
            self.session, client_id="client-draft-005", device_id="device-001",
            base_version=0, payload=self.payload, actor=self.actor,
        )
        self.assertEqual(len(list_sync_records(self.session, "tenant-a")), 1)
        self.assertEqual(list_sync_records(self.session, "tenant-b"), [])


if __name__ == "__main__":
    unittest.main()
