"""Role and tenant authentication for development, shared-token, and OIDC modes."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Annotated, Callable

from fastapi import Header, HTTPException

from config import settings
from services.oidc_auth import (
    OidcProviderError,
    OidcTokenError,
    OidcVerifier,
    validate_oidc_configuration,
)


ROLES = {"nurse", "reviewer", "evaluator", "admin"}
_oidc_verifier: OidcVerifier | None = None
_oidc_fingerprint: tuple | None = None


@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: str
    tenant_id: str = "demo-facility"


def validate_security_configuration() -> None:
    if settings.AUTH_MODE not in {"development", "token", "oidc"}:
        raise RuntimeError("AUTH_MODE must be development, token, or oidc.")
    if settings.AUTH_MODE == "token" and (
        len(settings.ACCESS_TOKEN_SECRET) < 32
        or settings.ACCESS_TOKEN_SECRET == "development-token-secret-change-me"
    ):
        raise RuntimeError("Token mode requires a non-default ACCESS_TOKEN_SECRET of at least 32 characters.")
    if settings.AUTH_MODE == "oidc":
        validate_oidc_configuration(**_oidc_configuration())
    if settings.ENVIRONMENT != "development" and settings.DEMO_MODE:
        raise RuntimeError("DEMO_MODE must be disabled outside development.")
    if settings.ENVIRONMENT != "development" and "*" in settings.CORS_ORIGINS:
        raise RuntimeError("Wildcard CORS origins are not allowed outside development.")


def _oidc_configuration() -> dict:
    return {
        "issuer": settings.OIDC_ISSUER,
        "audience": settings.OIDC_AUDIENCE,
        "jwks_url": settings.OIDC_JWKS_URL,
        "algorithms": settings.OIDC_ALGORITHMS,
        "role_map_json": settings.OIDC_ROLE_MAP_JSON,
        "cache_seconds": settings.OIDC_JWKS_CACHE_SECONDS,
        "timeout_seconds": settings.OIDC_HTTP_TIMEOUT_SECONDS,
        "clock_skew_seconds": settings.OIDC_CLOCK_SKEW_SECONDS,
        "environment": settings.ENVIRONMENT,
    }


def register_oidc_verifier(verifier: OidcVerifier | None) -> None:
    """Override or clear the cached verifier, primarily for isolated tests."""
    global _oidc_verifier, _oidc_fingerprint
    _oidc_verifier = verifier
    _oidc_fingerprint = ("override", id(verifier)) if verifier is not None else None


def _get_oidc_verifier() -> OidcVerifier:
    global _oidc_verifier, _oidc_fingerprint
    if _oidc_verifier is not None and _oidc_fingerprint and _oidc_fingerprint[0] == "override":
        return _oidc_verifier
    configuration = _oidc_configuration()
    fingerprint = tuple(configuration.items()) + (
        ("role_claim", settings.OIDC_ROLE_CLAIM),
        ("tenant_claim", settings.OIDC_TENANT_CLAIM),
    )
    if _oidc_verifier is None or (_oidc_fingerprint is not None and _oidc_fingerprint != fingerprint):
        _oidc_verifier = OidcVerifier(
            **configuration,
            role_claim=settings.OIDC_ROLE_CLAIM,
            tenant_claim=settings.OIDC_TENANT_CLAIM,
        )
        _oidc_fingerprint = fingerprint
    return _oidc_verifier


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def create_access_token(actor: Actor, expires_in: int = 3600, now: int | None = None) -> str:
    issued_at = int(now if now is not None else time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": actor.actor_id,
        "role": actor.role,
        "tenant_id": actor.tenant_id,
        "iss": settings.TOKEN_ISSUER,
        "aud": settings.TOKEN_AUDIENCE,
        "iat": issued_at,
        "exp": issued_at + expires_in,
    }
    encoded = f"{_b64encode(json.dumps(header, separators=(',', ':')).encode())}.{_b64encode(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = hmac.new(settings.ACCESS_TOKEN_SECRET.encode(), encoded.encode(), hashlib.sha256).digest()
    return f"{encoded}.{_b64encode(signature)}"


def actor_from_token(token: str, now: int | None = None) -> Actor:
    unauthorized = HTTPException(status_code=401, detail="Invalid or expired access token.")
    try:
        encoded_header, encoded_payload, encoded_signature = token.split(".")
        header = json.loads(_b64decode(encoded_header))
        payload = json.loads(_b64decode(encoded_payload))
        signed = f"{encoded_header}.{encoded_payload}"
        expected = hmac.new(settings.ACCESS_TOKEN_SECRET.encode(), signed.encode(), hashlib.sha256).digest()
        if header.get("alg") != "HS256" or not hmac.compare_digest(expected, _b64decode(encoded_signature)):
            raise unauthorized
        current = int(now if now is not None else time.time())
        if payload.get("exp", 0) <= current or payload.get("iss") != settings.TOKEN_ISSUER:
            raise unauthorized
        audience = payload.get("aud")
        if audience != settings.TOKEN_AUDIENCE:
            raise unauthorized
        actor = Actor(str(payload["sub"])[:120], str(payload["role"]), str(payload["tenant_id"])[:120])
        if actor.role not in ROLES or not actor.tenant_id:
            raise unauthorized
        return actor
    except HTTPException:
        raise
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise unauthorized from exc


def require_roles(*allowed_roles: str) -> Callable:
    allowed = set(allowed_roles)

    async def dependency(
        actor_id: Annotated[str | None, Header(alias="X-Actor-Id")] = None,
        actor_role: Annotated[str | None, Header(alias="X-Actor-Role")] = None,
        tenant_id: Annotated[str | None, Header(alias="X-Tenant-Id")] = None,
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    ) -> Actor:
        if settings.AUTH_MODE in {"token", "oidc"}:
            if not authorization or not authorization.startswith("Bearer "):
                raise HTTPException(status_code=401, detail="Bearer access token is required.")
            token = authorization.removeprefix("Bearer ").strip()
            if settings.AUTH_MODE == "token":
                actor = actor_from_token(token)
            else:
                try:
                    identity = _get_oidc_verifier().verify(token)
                    actor = Actor(identity.subject, identity.role, identity.tenant_id)
                except OidcTokenError as exc:
                    raise HTTPException(status_code=401, detail=str(exc)) from exc
                except OidcProviderError as exc:
                    raise HTTPException(status_code=503, detail=str(exc)) from exc
        else:
            if not actor_id or not actor_role:
                raise HTTPException(status_code=401, detail="Actor headers are required.")
            actor = Actor(actor_id[:120], actor_role, (tenant_id or settings.DEFAULT_TENANT_ID)[:120])
        if actor.role not in ROLES:
            raise HTTPException(status_code=403, detail="Unknown actor role.")
        if actor.role not in allowed:
            raise HTTPException(status_code=403, detail="This role cannot perform the requested operation.")
        return actor

    return dependency
