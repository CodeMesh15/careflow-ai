import asyncio
import base64
import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from persistence.models import AuditEvent, Base, EvaluationRun
from config import settings
from routers.audit import ALLOWED_ACTIONS
from security import Actor, actor_from_token, create_access_token, require_roles, validate_security_configuration
from services.audit_log import append_audit_event, read_audit_metadata, verify_audit_chain
from services.dataset_registry import list_datasets, load_dataset
from services.evaluation_runs import execute_evaluation_run, get_evaluation_run, list_evaluation_runs
from services.key_management import LocalAesKeyProvider, validate_encryption_configuration
from services.key_rotation import rewrap_audit_keys


class EvaluationPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine, expire_on_commit=False)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_versioned_dataset_contains_200_stable_cases(self):
        datasets = list_datasets()
        cases, metadata = load_dataset("clinical-risk-v1.0.0")
        self.assertEqual(len(datasets), 2)
        self.assertEqual(len(cases), 200)
        self.assertEqual(metadata["case_count"], 200)
        self.assertEqual(len(metadata["dataset_hash"]), 64)

    def test_challenge_dataset_reports_known_language_limitations(self):
        cases, metadata = load_dataset("clinical-challenge-v1.0.0")
        from services.clinical_evaluation import run_benchmark

        metrics = run_benchmark(cases)
        self.assertEqual(metadata["purpose"], "limitation_probe")
        self.assertEqual(metrics["case_count"], 24)
        self.assertLess(metrics["risk_f1"], 0.8)
        self.assertEqual(metrics["slices"]["control"]["cases_with_error"], 0)
        self.assertGreater(metrics["slices"]["negation"]["cases_with_error"], 0)
        self.assertGreater(metrics["slices"]["spelling"]["false_negative_flags"], 0)

    def test_challenge_run_is_observational_not_a_failed_regression(self):
        result = execute_evaluation_run(
            self.session, "clinical-challenge-v1.0.0",
            Actor("test-evaluator", "evaluator", "tenant-a"),
        )
        self.assertEqual(result["status"], "observed")
        self.assertFalse(result["regression"]["applicable"])
        self.assertIsNone(result["regression"]["passed"])

    def test_evaluation_run_and_audit_event_persist_together(self):
        result = execute_evaluation_run(
            self.session, "clinical-risk-v1.0.0", Actor("test-evaluator", "evaluator", "tenant-a")
        )
        self.session.commit()
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["case_count"], 200)
        self.assertEqual(len(list_evaluation_runs(self.session, "tenant-a")), 1)
        self.assertIsNotNone(self.session.get(EvaluationRun, result["id"]))
        self.assertEqual(len(self.session.execute(select(AuditEvent)).scalars().all()), 1)
        self.assertTrue(verify_audit_chain(self.session, "tenant-a")["valid"])

    def test_audit_chain_detects_tampering(self):
        append_audit_event(
            self.session, aggregate_type="test", aggregate_id="one", action="created",
            actor_id="reviewer", actor_role="reviewer", metadata={"score": 100}, signing_key="test-key",
        )
        append_audit_event(
            self.session, aggregate_type="test", aggregate_id="two", action="approved",
            actor_id="reviewer", actor_role="reviewer", metadata={"approved": True}, signing_key="test-key",
        )
        self.session.commit()
        self.assertTrue(verify_audit_chain(self.session, signing_key="test-key")["valid"])
        first = self.session.execute(select(AuditEvent).order_by(AuditEvent.sequence)).scalars().first()
        first.metadata_json = '{"score":0}'
        self.session.commit()
        result = verify_audit_chain(self.session, signing_key="test-key")
        self.assertFalse(result["valid"])
        self.assertIn("payload_hash_mismatch", result["failures"][0]["reasons"])

    def test_audit_metadata_is_encrypted_at_rest(self):
        event = append_audit_event(
            self.session,
            aggregate_type="documentation",
            aggregate_id="doc-1",
            action="documentation.approved",
            actor_id="reviewer",
            actor_role="reviewer",
            tenant_id="tenant-a",
            metadata={"score": 98, "note": "sensitive-review-detail"},
        )
        self.session.commit()
        self.assertEqual(event.encryption_version, 1)
        self.assertEqual(event.signature_version, 3)
        self.assertNotIn("sensitive-review-detail", event.metadata_json)
        self.assertEqual(read_audit_metadata(event)["score"], 98)
        with self.assertRaises(Exception):
            read_audit_metadata(type("OtherTenantEvent", (), {**event.__dict__, "tenant_id": "tenant-b"})())

    def test_key_rotation_rewraps_without_rewriting_audit_history(self):
        old = LocalAesKeyProvider(b"a" * 32, "old-key")
        new = LocalAesKeyProvider(b"b" * 32, "new-key")
        event = append_audit_event(
            self.session,
            aggregate_type="documentation",
            aggregate_id="doc-rotate",
            action="documentation.approved",
            actor_id="reviewer",
            actor_role="reviewer",
            tenant_id="tenant-rotate",
            metadata={"approved": True},
            signing_key="test-signing-key",
            key_provider=old,
        )
        self.session.commit()
        original_hash = event.event_hash
        original_ciphertext = event.metadata_json
        original_wrapped_key = event.encrypted_data_key

        result = rewrap_audit_keys(
            self.session,
            tenant_id="tenant-rotate",
            old_provider=old,
            new_provider=new,
        )
        self.session.commit()
        self.assertEqual(result["rotated_events"], 1)
        self.assertEqual(event.event_hash, original_hash)
        self.assertEqual(event.metadata_json, original_ciphertext)
        self.assertNotEqual(event.encrypted_data_key, original_wrapped_key)
        self.assertEqual(event.encryption_key_id, "new-key")
        self.assertEqual(read_audit_metadata(event, new), {"approved": True})
        self.assertTrue(verify_audit_chain(
            self.session,
            "tenant-rotate",
            signing_key="test-signing-key",
            key_provider=new,
        )["valid"])

        wrapped_length = len(base64.b64decode(event.encrypted_data_key))
        event.encrypted_data_key = base64.b64encode(b"\x00" * wrapped_length).decode("ascii")
        self.session.commit()
        failure = verify_audit_chain(
            self.session,
            "tenant-rotate",
            signing_key="test-signing-key",
            key_provider=new,
        )
        self.assertFalse(failure["valid"])
        self.assertIn("decryption_failed", failure["failures"][0]["reasons"])

    def test_role_dependency_rejects_missing_and_wrong_roles(self):
        dependency = require_roles("evaluator", "admin")
        with self.assertRaises(HTTPException) as missing:
            asyncio.run(dependency(None, None, None, None))
        self.assertEqual(missing.exception.status_code, 401)
        with self.assertRaises(HTTPException) as forbidden:
            asyncio.run(dependency("nurse-1", "nurse", "tenant-a", None))
        self.assertEqual(forbidden.exception.status_code, 403)
        actor = asyncio.run(dependency("eval-1", "evaluator", "tenant-a", None))
        self.assertEqual(actor.role, "evaluator")
        self.assertEqual(actor.tenant_id, "tenant-a")

    def test_signed_token_rejects_expiry_and_tampering(self):
        actor = Actor("eval-1", "evaluator", "tenant-a")
        token = create_access_token(actor, expires_in=60, now=1_000)
        self.assertEqual(actor_from_token(token, now=1_030), actor)
        with self.assertRaises(HTTPException):
            actor_from_token(token, now=1_061)
        head, payload, signature = token.split(".")
        with self.assertRaises(HTTPException):
            actor_from_token(f"{head}.{payload}.{signature[:-1]}x", now=1_030)

    def test_token_mode_requires_strong_secret_and_uses_claimed_tenant(self):
        original_mode = settings.AUTH_MODE
        original_secret = settings.ACCESS_TOKEN_SECRET
        try:
            settings.AUTH_MODE = "token"
            settings.ACCESS_TOKEN_SECRET = "development-token-secret-change-me"
            with self.assertRaises(RuntimeError):
                validate_security_configuration()
            settings.ACCESS_TOKEN_SECRET = "s" * 32
            validate_security_configuration()
            token = create_access_token(Actor("admin-1", "admin", "tenant-secure"))
            actor = asyncio.run(require_roles("admin")(None, None, None, f"Bearer {token}"))
            self.assertEqual(actor.tenant_id, "tenant-secure")
        finally:
            settings.AUTH_MODE = original_mode
            settings.ACCESS_TOKEN_SECRET = original_secret

    def test_production_rejects_default_encryption_key(self):
        original_environment = settings.ENVIRONMENT
        original_key = settings.ENCRYPTION_MASTER_KEY_B64
        try:
            settings.ENVIRONMENT = "production"
            settings.ENCRYPTION_MASTER_KEY_B64 = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="
            with self.assertRaises(RuntimeError):
                validate_encryption_configuration()
            settings.ENCRYPTION_MASTER_KEY_B64 = base64.b64encode(b"x" * 32).decode("ascii")
            validate_encryption_configuration()
        finally:
            settings.ENVIRONMENT = original_environment
            settings.ENCRYPTION_MASTER_KEY_B64 = original_key

    def test_evaluation_history_is_tenant_isolated(self):
        first = execute_evaluation_run(
            self.session, "clinical-risk-v1.0.0", Actor("eval-a", "evaluator", "tenant-a")
        )
        execute_evaluation_run(
            self.session, "clinical-risk-v1.0.0", Actor("eval-b", "evaluator", "tenant-b")
        )
        self.session.commit()
        self.assertEqual(len(list_evaluation_runs(self.session, "tenant-a")), 1)
        self.assertEqual(len(list_evaluation_runs(self.session, "tenant-b")), 1)
        self.assertEqual(get_evaluation_run(self.session, first["id"], "tenant-a")["tenant_id"], "tenant-a")
        self.assertIsNone(get_evaluation_run(self.session, first["id"], "tenant-b"))
        self.assertEqual(verify_audit_chain(self.session, "tenant-a")["event_count"], 1)
        self.assertEqual(verify_audit_chain(self.session, "tenant-b")["event_count"], 1)

    def test_clinical_audit_action_allowlist_is_narrow(self):
        self.assertIn("documentation.approved", ALLOWED_ACTIONS)
        self.assertIn("fhir.exported", ALLOWED_ACTIONS)
        self.assertNotIn("evaluation.completed", ALLOWED_ACTIONS)
        self.assertNotIn("arbitrary.event", ALLOWED_ACTIONS)


if __name__ == "__main__":
    unittest.main()
