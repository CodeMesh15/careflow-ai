"""
CareFlow AI — Health Check Router
"""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

from config import settings
from persistence.database import engine

router = APIRouter()


def _schema_state() -> tuple[str | None, list[str]]:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        current = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    expected = list(ScriptDirectory.from_config(config).get_heads())
    return current, expected


@router.get("/health/live")
async def liveness(request: Request):
    return {"status": "alive", "service": "CareFlow AI Backend", "version": request.app.version}


@router.get("/health/ready")
async def readiness(request: Request, response: Response):
    checks = {"database": "failed", "schema": "unknown"}
    current = None
    expected: list[str] = []
    try:
        current, expected = _schema_state()
        checks["database"] = "ready"
        checks["schema"] = "ready" if current in expected else "outdated"
    except Exception:
        checks["database"] = "failed"
    ready = all(value == "ready" for value in checks.values())
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ready" if ready else "not_ready",
        "service": "CareFlow AI Backend",
        "version": request.app.version,
        "checks": checks,
        "schema": {"current": current, "expected": expected},
        "runtime": {
            "environment": settings.ENVIRONMENT,
            "auth_mode": settings.AUTH_MODE,
            "key_provider": settings.KEY_PROVIDER,
            "demo_mode": settings.DEMO_MODE,
        },
    }


@router.get("/health")
async def health_check(request: Request):
    return {
        "status": "healthy",
        "service": "CareFlow AI Backend",
        "version": request.app.version,
        "modules": {
            "voice_documentation": "active",
            "sis_care_planning": "active",
            "shift_scheduling": "active",
            "quality_assurance": "active",
            "clinical_evaluation": "active",
            "fhir_interoperability": "active",
            "safety_monitor": "active",
            "evaluation_registry": "active",
            "audit_chain": "active",
            "tenant_isolation": "active",
            "signed_access_tokens": "active",
            "schema_migrations": "active",
            "field_encryption": "active",
            "key_rotation": "active",
            "oidc_jwks": "active",
            "session_identity": "active",
            "integration_delivery_queue": "active",
            "connector_reconciliation": "active",
            "offline_encrypted_queue": "active",
            "conflict_safe_sync": "active",
            "reviewer_inbox": "active",
            "auditable_conflict_resolution": "active",
            "review_assignment": "active",
            "sla_escalation": "active",
            "review_notifications": "active",
        },
    }
