"""Synthetic pilot reset and isolation tests."""

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from persistence.models import Base
from config import settings
from security import Actor, validate_security_configuration
from services.demo_scenario import reset_scenario, scenario_status
from services.offline_sync import sync_draft


class DemoScenarioTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine, expire_on_commit=False)
        self.actor = Actor("local-admin", "admin", "demo-facility")

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_reset_builds_complete_synthetic_pilot(self):
        result = reset_scenario(self.session, self.actor)
        counts = result["counts"]
        self.assertTrue(result["synthetic_data"])
        self.assertEqual(counts["records"], 4)
        self.assertEqual(counts["pending_review"], 3)
        self.assertEqual(counts["open_conflicts"], 1)
        self.assertEqual(counts["active_assignments"], 2)
        self.assertEqual(counts["overdue_assignments"], 1)
        self.assertEqual(counts["evaluation_runs"], 1)
        self.assertEqual(counts["deliveries"], 1)
        self.assertEqual(counts["delivered"], 1)
        self.assertGreater(counts["audit_events"], 10)
        self.assertEqual(set(result["records"]), {"urgent", "unassigned", "conflict", "approved"})

    def test_reset_is_deterministic_and_does_not_accumulate_rows(self):
        first = reset_scenario(self.session, self.actor)
        second = reset_scenario(self.session, self.actor)
        self.assertEqual(first["counts"], second["counts"])
        self.assertNotEqual(first["records"]["urgent"], second["records"]["urgent"])
        self.assertEqual(scenario_status(self.session, self.actor)["counts"], second["counts"])

    def test_reset_preserves_other_tenants(self):
        other = Actor("other-admin", "admin", "other-facility")
        sync_draft(
            self.session,
            client_id="other-client-001",
            device_id="other-device-001",
            base_version=0,
            payload={"resident_reference": "OTHER", "transcript": "Synthetic other tenant."},
            actor=other,
        )
        reset_scenario(self.session, self.actor)
        self.assertEqual(scenario_status(self.session, other)["counts"]["records"], 1)
        self.assertEqual(scenario_status(self.session, self.actor)["counts"]["records"], 4)

    def test_production_rejects_demo_mode_and_wildcard_cors(self):
        original_environment = settings.ENVIRONMENT
        original_demo_mode = settings.DEMO_MODE
        original_origins = settings.CORS_ORIGINS
        try:
            settings.ENVIRONMENT = "production"
            settings.DEMO_MODE = True
            with self.assertRaisesRegex(RuntimeError, "DEMO_MODE"):
                validate_security_configuration()
            settings.DEMO_MODE = False
            settings.CORS_ORIGINS = ["*"]
            with self.assertRaisesRegex(RuntimeError, "CORS"):
                validate_security_configuration()
        finally:
            settings.ENVIRONMENT = original_environment
            settings.DEMO_MODE = original_demo_mode
            settings.CORS_ORIGINS = original_origins


if __name__ == "__main__":
    unittest.main()
