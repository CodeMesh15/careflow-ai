"""Reviewer decisions, encrypted conflicts, and optimistic-lock tests."""

import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from persistence.models import (
    Base, OfflineConflictRecord, OfflineDraftRecord, ReviewDecision,
)
from security import Actor
from services.offline_sync import SyncConflict, capture_sync_conflict, sync_draft
from services.review_operations import assign_record
from services.review_workflow import (
    ReviewVersionConflict, decide_record, get_review_record,
    list_review_queue, resolve_conflict,
)


class ReviewWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine, expire_on_commit=False)
        self.nurse = Actor("nurse-a", "nurse", "tenant-a")
        self.reviewer = Actor("reviewer-a", "reviewer", "tenant-a")
        self.payload = {
            "resident_reference": "resident-14",
            "transcript": "Pain in right knee during transfer.",
            "category": "mobility",
            "locale": "en",
        }
        self.receipt = sync_draft(
            self.session, client_id="review-client-001", device_id="device-001",
            base_version=0, payload=self.payload, actor=self.nurse,
        )

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def _capture_conflict(self):
        changed = {**self.payload, "transcript": "Offline reassessment changed the observation."}
        with self.assertRaises(SyncConflict) as raised:
            sync_draft(
                self.session, client_id="review-client-001", device_id="device-002",
                base_version=0, payload=changed, actor=self.nurse,
            )
        return capture_sync_conflict(
            self.session, client_id="review-client-001", device_id="device-002",
            base_version=0, payload=changed, actor=self.nurse,
            current_version=raised.exception.current_version,
        )

    def _claim(self):
        return assign_record(
            self.session, record_id=self.receipt["record_id"], assignee_id="reviewer-a",
            priority="normal", due_at=None, expected_assignment_version=0,
            actor=self.reviewer,
        )

    def test_new_sync_enters_pending_review(self):
        row = self.session.get(OfflineDraftRecord, self.receipt["record_id"])
        self.assertEqual(row.status, "pending_review")
        queue = list_review_queue(self.session, self.reviewer)
        self.assertEqual(queue["counts"]["pending"], 1)
        self.assertEqual(queue["items"][0]["summary"]["resident_reference"], "resident-14")

    def test_conflict_candidate_is_encrypted_and_idempotent(self):
        first = self._capture_conflict()
        second = self._capture_conflict()
        self.assertEqual(first.id, second.id)
        self.assertNotIn("Offline reassessment", first.payload_ciphertext)
        self.assertEqual(
            len(self.session.execute(select(OfflineConflictRecord)).scalars().all()), 1,
        )
        self.assertEqual(list_review_queue(self.session, self.reviewer)["counts"]["conflicts"], 1)

    def test_accept_offline_resolution_advances_version(self):
        conflict = self._capture_conflict()
        self._claim()
        result = resolve_conflict(
            self.session, conflict_id=conflict.id, expected_server_version=1,
            resolution="accept_offline", note="Use the newer bedside observation.",
            actor=self.reviewer,
        )
        detail = get_review_record(self.session, "tenant-a", self.receipt["record_id"])
        self.assertEqual(result["version"], 2)
        self.assertEqual(detail["status"], "pending_review")
        self.assertIn("reassessment", detail["payload"]["transcript"])
        self.assertEqual(detail["conflicts"][0]["resolution"], "accept_offline")

    def test_reviewer_decision_is_encrypted_and_auditable(self):
        self._claim()
        result = decide_record(
            self.session, record_id=self.receipt["record_id"], expected_version=1,
            action="approve", note="Source checked against the bedside note.",
            actor=self.reviewer,
        )
        decision = self.session.get(ReviewDecision, result["decision_id"])
        self.assertNotIn("bedside note", decision.note_ciphertext)
        detail = get_review_record(self.session, "tenant-a", self.receipt["record_id"])
        self.assertEqual(detail["status"], "approved")
        self.assertEqual(detail["decisions"][0]["note"], "Source checked against the bedside note.")

    def test_stale_reviewer_decision_is_rejected(self):
        with self.assertRaises(ReviewVersionConflict) as raised:
            decide_record(
                self.session, record_id=self.receipt["record_id"], expected_version=2,
                action="reject", note="", actor=self.reviewer,
            )
        self.assertEqual(raised.exception.current_version, 1)

    def test_queue_is_tenant_isolated(self):
        other = list_review_queue(self.session, Actor("reviewer-b", "reviewer", "tenant-b"))
        self.assertEqual(other["items"], [])
        self.assertEqual(other["counts"]["pending"], 0)


if __name__ == "__main__":
    unittest.main()
