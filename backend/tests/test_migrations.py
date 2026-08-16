import tempfile
import unittest
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from persistence.database import normalize_database_url


class MigrationTests(unittest.TestCase):
    def test_render_postgres_url_uses_psycopg_driver(self):
        self.assertEqual(
            normalize_database_url("postgresql://careflow:secret@db.internal/careflow"),
            "postgresql+psycopg://careflow:secret@db.internal/careflow",
        )
        self.assertEqual(
            normalize_database_url("postgres://careflow:secret@db.internal/careflow"),
            "postgresql+psycopg://careflow:secret@db.internal/careflow",
        )

    def test_empty_database_bootstraps_to_head(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "empty.db"
            root = Path(__file__).resolve().parents[1]
            config = Config(str(root / "alembic.ini"))
            config.set_main_option("sqlalchemy.url", f"sqlite:///{database}")
            command.upgrade(config, "head")
            engine = create_engine(f"sqlite:///{database}")
            try:
                inspector = inspect(engine)
                self.assertIn("integration_connectors", inspector.get_table_names())
                with engine.connect() as connection:
                    self.assertEqual(
                        connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one(),
                        "20260816_0006",
                    )
            finally:
                engine.dispose()

    def test_existing_database_receives_tenant_security_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.db"
            engine = create_engine(f"sqlite:///{database}")
            with engine.begin() as connection:
                connection.execute(text("CREATE TABLE evaluation_runs (id VARCHAR(36) PRIMARY KEY)"))
                connection.execute(text("CREATE TABLE audit_events (sequence INTEGER PRIMARY KEY AUTOINCREMENT)"))
            engine.dispose()

            root = Path(__file__).resolve().parents[1]
            config = Config(str(root / "alembic.ini"))
            config.set_main_option("sqlalchemy.url", f"sqlite:///{database}")
            command.upgrade(config, "head")

            migrated = create_engine(f"sqlite:///{database}")
            try:
                inspector = inspect(migrated)
                evaluation_columns = {item["name"] for item in inspector.get_columns("evaluation_runs")}
                audit_columns = {item["name"] for item in inspector.get_columns("audit_events")}
                self.assertIn("tenant_id", evaluation_columns)
                self.assertIn("tenant_id", audit_columns)
                self.assertIn("signature_version", audit_columns)
                self.assertIn("encryption_version", audit_columns)
                self.assertIn("encrypted_data_key", audit_columns)
                self.assertIn("payload_nonce", audit_columns)
                self.assertIn("integration_connectors", inspector.get_table_names())
                self.assertIn("integration_deliveries", inspector.get_table_names())
                self.assertIn("integration_receipts", inspector.get_table_names())
                self.assertIn("offline_draft_records", inspector.get_table_names())
                self.assertIn("offline_sync_receipts", inspector.get_table_names())
                self.assertIn("offline_conflict_records", inspector.get_table_names())
                self.assertIn("review_decisions", inspector.get_table_names())
                self.assertIn("review_assignments", inspector.get_table_names())
                self.assertIn("review_sla_policies", inspector.get_table_names())
                self.assertIn("review_notifications", inspector.get_table_names())
                self.assertIn("alembic_version", inspector.get_table_names())
            finally:
                migrated.dispose()


if __name__ == "__main__":
    unittest.main()
