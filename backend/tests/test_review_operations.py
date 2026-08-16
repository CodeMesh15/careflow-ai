"""Assignment, SLA, workload, escalation, and notification tests."""

from datetime import datetime, timedelta, timezone
import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from persistence.models import Base, ReviewAssignment, ReviewNotification
from security import Actor
from services.offline_sync import sync_draft
from services.review_operations import (
    AssignmentForbidden, AssignmentVersionConflict, assign_record,
    list_notifications, list_sla_policy, mark_notification_read,
    scan_escalations, update_sla_policy, workload_summary,
)
from services.review_workflow import decide_record, list_review_queue


class ReviewOperationsTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine, expire_on_commit=False)
        self.nurse = Actor("nurse-a", "nurse", "tenant-a")
        self.reviewer = Actor("reviewer-a", "reviewer", "tenant-a")
        self.admin = Actor("admin-a", "admin", "tenant-a")
        self.payload = {
            "resident_reference": "resident-ops-1",
            "transcript": "Synthetic operational review record.",
            "category": "mobility", "locale": "en",
        }
        self.record_id = sync_draft(
            self.session, client_id="operations-client-001", device_id="device-ops-1",
            base_version=0, payload=self.payload, actor=self.nurse,
        )["record_id"]

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_default_sla_policy_is_tenant_scoped_and_versioned(self):
        policy = list_sla_policy(self.session, self.reviewer)
        self.assertEqual([row["target_minutes"] for row in policy["policies"]], [30, 120, 480, 1440])
        updated = update_sla_policy(
            self.session, priority="urgent", target_minutes=20,
            expected_version=1, actor=self.admin,
        )
        self.assertEqual(updated["version"], 2)
        with self.assertRaises(AssignmentVersionConflict):
            update_sla_policy(
                self.session, priority="urgent", target_minutes=25,
                expected_version=1, actor=self.admin,
            )

    def test_reviewer_can_claim_self_but_not_assign_another_reviewer(self):
        assignment = assign_record(
            self.session, record_id=self.record_id, assignee_id="reviewer-a",
            priority="high", due_at=None, expected_assignment_version=0,
            actor=self.reviewer,
        )
        self.assertEqual(assignment["assignee_id"], "reviewer-a")
        self.assertEqual(assignment["version"], 1)
        self.assertEqual(len(self.session.execute(select(ReviewNotification)).scalars().all()), 1)
        with self.assertRaises(AssignmentForbidden):
            assign_record(
                self.session, record_id=self.record_id, assignee_id="reviewer-b",
                priority="normal", due_at=None, expected_assignment_version=1,
                actor=self.reviewer,
            )

    def test_assignment_update_uses_optimistic_lock(self):
        assign_record(
            self.session, record_id=self.record_id, assignee_id="reviewer-a",
            priority="normal", due_at=None, expected_assignment_version=0,
            actor=self.reviewer,
        )
        with self.assertRaises(AssignmentVersionConflict) as raised:
            assign_record(
                self.session, record_id=self.record_id, assignee_id="reviewer-a",
                priority="urgent", due_at=None, expected_assignment_version=0,
                actor=self.reviewer,
            )
        self.assertEqual(raised.exception.current_version, 1)

    def test_overdue_scan_is_idempotent_and_notification_can_be_read(self):
        assignment = assign_record(
            self.session, record_id=self.record_id, assignee_id="reviewer-a",
            priority="urgent", due_at=datetime.now(timezone.utc) - timedelta(minutes=5),
            expected_assignment_version=0, actor=self.reviewer,
        )
        first = scan_escalations(self.session, self.reviewer)
        second = scan_escalations(self.session, self.reviewer)
        self.assertEqual(first["notifications_created"], 1)
        self.assertEqual(second["notifications_created"], 0)
        notifications = list_notifications(self.session, self.reviewer)
        self.assertEqual(notifications["unread_count"], 2)
        overdue = next(row for row in notifications["notifications"] if row["kind"] == "review_overdue")
        read = mark_notification_read(self.session, overdue["notification_id"], self.reviewer)
        self.assertEqual(read["status"], "read")
        self.assertTrue(assignment["overdue"])

    def test_workload_and_queue_report_mine_unassigned_and_overdue(self):
        assign_record(
            self.session, record_id=self.record_id, assignee_id="reviewer-a",
            priority="urgent", due_at=datetime.now(timezone.utc) - timedelta(minutes=1),
            expected_assignment_version=0, actor=self.reviewer,
        )
        workload = workload_summary(self.session, self.reviewer)
        queue = list_review_queue(self.session, self.reviewer)
        self.assertEqual(workload["total_assigned"], 1)
        self.assertEqual(workload["total_overdue"], 1)
        self.assertEqual(queue["counts"]["mine"], 1)
        self.assertEqual(queue["counts"]["overdue"], 1)
        self.assertEqual(queue["counts"]["unassigned"], 0)

    def test_review_decision_completes_active_assignment(self):
        assign_record(
            self.session, record_id=self.record_id, assignee_id="reviewer-a",
            priority="normal", due_at=None, expected_assignment_version=0,
            actor=self.reviewer,
        )
        decide_record(
            self.session, record_id=self.record_id, expected_version=1,
            action="approve", note="Operational review complete.", actor=self.reviewer,
        )
        assignment = self.session.execute(select(ReviewAssignment)).scalar_one()
        self.assertEqual(assignment.status, "completed")
        self.assertEqual(assignment.completed_by, "reviewer-a")

    def test_reviewer_cannot_decide_unassigned_work(self):
        with self.assertRaises(AssignmentForbidden):
            decide_record(
                self.session, record_id=self.record_id, expected_version=1,
                action="approve", note="", actor=self.reviewer,
            )

    def test_notifications_are_recipient_and_tenant_isolated(self):
        assign_record(
            self.session, record_id=self.record_id, assignee_id="reviewer-a",
            priority="normal", due_at=None, expected_assignment_version=0,
            actor=self.reviewer,
        )
        self.assertEqual(list_notifications(
            self.session, Actor("reviewer-b", "reviewer", "tenant-a")
        )["notifications"], [])
        self.assertEqual(list_notifications(
            self.session, Actor("reviewer-a", "reviewer", "tenant-b")
        )["notifications"], [])


if __name__ == "__main__":
    unittest.main()
