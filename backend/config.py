"""
CareFlow AI — Configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_TRANSCRIPTION_MODEL: str = os.getenv("OPENAI_TRANSCRIPTION_MODEL", "whisper-1")
    OPENAI_STRUCTURING_MODEL: str = os.getenv("OPENAI_STRUCTURING_MODEL", "gpt-4o-mini")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEMO_MODE: bool = os.getenv(
        "DEMO_MODE", "true" if ENVIRONMENT == "development" else "false"
    ).lower() in {"1", "true", "yes"}
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data/careflow.db")
    AUDIT_SIGNING_KEY: str = os.getenv("AUDIT_SIGNING_KEY", "development-only-change-me")
    AUTH_MODE: str = os.getenv("AUTH_MODE", "development")
    ACCESS_TOKEN_SECRET: str = os.getenv("ACCESS_TOKEN_SECRET", "development-token-secret-change-me")
    TOKEN_ISSUER: str = os.getenv("TOKEN_ISSUER", "careflow-local")
    TOKEN_AUDIENCE: str = os.getenv("TOKEN_AUDIENCE", "careflow-api")
    OIDC_ISSUER: str = os.getenv("OIDC_ISSUER", "")
    OIDC_AUDIENCE: str = os.getenv("OIDC_AUDIENCE", "")
    OIDC_JWKS_URL: str = os.getenv("OIDC_JWKS_URL", "")
    OIDC_ALGORITHMS: str = os.getenv("OIDC_ALGORITHMS", "RS256")
    OIDC_ROLE_CLAIM: str = os.getenv("OIDC_ROLE_CLAIM", "roles")
    OIDC_TENANT_CLAIM: str = os.getenv("OIDC_TENANT_CLAIM", "tenant_id")
    OIDC_ROLE_MAP_JSON: str = os.getenv(
        "OIDC_ROLE_MAP_JSON",
        '{"nurse":"nurse","reviewer":"reviewer","evaluator":"evaluator","admin":"admin"}',
    )
    OIDC_JWKS_CACHE_SECONDS: int = int(os.getenv("OIDC_JWKS_CACHE_SECONDS", "300"))
    OIDC_HTTP_TIMEOUT_SECONDS: int = int(os.getenv("OIDC_HTTP_TIMEOUT_SECONDS", "5"))
    OIDC_CLOCK_SKEW_SECONDS: int = int(os.getenv("OIDC_CLOCK_SKEW_SECONDS", "30"))
    DEFAULT_TENANT_ID: str = os.getenv("DEFAULT_TENANT_ID", "demo-facility")
    KEY_PROVIDER: str = os.getenv("KEY_PROVIDER", "local")
    ENCRYPTION_KEY_ID: str = os.getenv("ENCRYPTION_KEY_ID", "local-development-v1")
    ENCRYPTION_MASTER_KEY_B64: str = os.getenv(
        "ENCRYPTION_MASTER_KEY_B64",
        "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
    )
    MLFLOW_TRACKING_URI: str = os.getenv("MLFLOW_TRACKING_URI", "")
    MLFLOW_EXPERIMENT: str = os.getenv("MLFLOW_EXPERIMENT", "careflow-clinical-evaluation")
    FRONTEND_DIST_DIR: str = os.getenv("FRONTEND_DIST_DIR", "").strip()
    CORS_ORIGINS: list[str] = [origin.strip() for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",") if origin.strip()]


settings = Settings()
