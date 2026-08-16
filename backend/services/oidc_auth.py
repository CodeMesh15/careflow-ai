"""Strict OIDC access-token verification backed by a provider JWKS."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import urlparse
from urllib.request import urlopen

import jwt


SUPPORTED_ALGORITHMS = {"RS256", "PS256", "ES256"}
CARE_FLOW_ROLES = {"nurse", "reviewer", "evaluator", "admin"}


class OidcConfigurationError(RuntimeError):
    """Raised when the configured identity-provider contract is unsafe or incomplete."""


class OidcTokenError(ValueError):
    """Raised when a token fails signature or claims validation."""


class OidcProviderError(RuntimeError):
    """Raised when discovery or JWKS retrieval is unavailable."""


@dataclass(frozen=True)
class OidcIdentity:
    subject: str
    role: str
    tenant_id: str


def _require_secure_url(value: str, name: str, environment: str) -> None:
    parsed = urlparse(value)
    if not parsed.scheme or not parsed.netloc:
        raise OidcConfigurationError(f"{name} must be an absolute URL.")
    is_local_development = environment == "development" and parsed.hostname in {"localhost", "127.0.0.1"}
    if parsed.scheme != "https" and not is_local_development:
        raise OidcConfigurationError(f"{name} must use HTTPS outside local development.")


def _default_fetch_json(url: str, timeout: int) -> dict[str, Any]:
    try:
        with urlopen(url, timeout=timeout) as response:  # noqa: S310 - URL is operator configured.
            return json.load(response)
    except Exception as exc:
        raise OidcProviderError("The identity provider is unavailable.") from exc


def validate_oidc_configuration(
    *,
    issuer: str,
    audience: str,
    jwks_url: str,
    algorithms: str,
    role_map_json: str,
    cache_seconds: int,
    timeout_seconds: int,
    clock_skew_seconds: int,
    environment: str,
) -> dict[str, str]:
    normalized_issuer = issuer.rstrip("/")
    if not normalized_issuer or not audience:
        raise OidcConfigurationError("OIDC_ISSUER and OIDC_AUDIENCE are required in OIDC mode.")
    _require_secure_url(normalized_issuer, "OIDC_ISSUER", environment)
    configured_algorithms = {item.strip() for item in algorithms.split(",") if item.strip()}
    if not configured_algorithms or not configured_algorithms.issubset(SUPPORTED_ALGORITHMS):
        raise OidcConfigurationError("OIDC_ALGORITHMS may only contain RS256, PS256, or ES256.")
    if cache_seconds < 1 or timeout_seconds < 1 or clock_skew_seconds < 0:
        raise OidcConfigurationError("OIDC cache, timeout, and clock-skew values are invalid.")
    if jwks_url:
        _require_secure_url(jwks_url, "OIDC_JWKS_URL", environment)
    try:
        role_map = json.loads(role_map_json)
    except json.JSONDecodeError as exc:
        raise OidcConfigurationError("OIDC_ROLE_MAP_JSON must be valid JSON.") from exc
    if not isinstance(role_map, dict) or not role_map:
        raise OidcConfigurationError("OIDC_ROLE_MAP_JSON must be a non-empty object.")
    normalized_role_map = {str(source): str(target) for source, target in role_map.items()}
    if not set(normalized_role_map.values()).issubset(CARE_FLOW_ROLES):
        raise OidcConfigurationError("OIDC role mappings must target a recognized CareFlow role.")
    return normalized_role_map


class OidcVerifier:
    def __init__(
        self,
        *,
        issuer: str,
        audience: str,
        jwks_url: str = "",
        algorithms: str = "RS256",
        role_claim: str = "roles",
        tenant_claim: str = "tenant_id",
        role_map_json: str,
        cache_seconds: int = 300,
        timeout_seconds: int = 5,
        clock_skew_seconds: int = 30,
        environment: str = "production",
        fetch_json: Callable[[str, int], dict[str, Any]] = _default_fetch_json,
        jwk_client: Any | None = None,
    ) -> None:
        self.issuer = issuer.rstrip("/")
        self.audience = audience
        self.algorithms = tuple(item.strip() for item in algorithms.split(",") if item.strip())
        self.role_claim = role_claim
        self.tenant_claim = tenant_claim
        self.clock_skew_seconds = clock_skew_seconds

        self.role_map = validate_oidc_configuration(
            issuer=issuer,
            audience=audience,
            jwks_url=jwks_url,
            algorithms=algorithms,
            role_map_json=role_map_json,
            cache_seconds=cache_seconds,
            timeout_seconds=timeout_seconds,
            clock_skew_seconds=clock_skew_seconds,
            environment=environment,
        )

        resolved_jwks_url = jwks_url
        if not resolved_jwks_url:
            discovery_url = f"{self.issuer}/.well-known/openid-configuration"
            document = fetch_json(discovery_url, timeout_seconds)
            if document.get("issuer", "").rstrip("/") != self.issuer:
                raise OidcConfigurationError("OIDC discovery issuer does not match OIDC_ISSUER.")
            resolved_jwks_url = str(document.get("jwks_uri", ""))
        _require_secure_url(resolved_jwks_url, "OIDC_JWKS_URL", environment)
        self.jwks_url = resolved_jwks_url
        self.jwk_client = jwk_client or jwt.PyJWKClient(
            self.jwks_url,
            cache_jwk_set=True,
            lifespan=cache_seconds,
            timeout=timeout_seconds,
        )

    @staticmethod
    def _claim(payload: dict[str, Any], path: str) -> Any:
        value: Any = payload
        for segment in path.split("."):
            if not isinstance(value, dict) or segment not in value:
                raise OidcTokenError(f"Required OIDC claim '{path}' is missing.")
            value = value[segment]
        return value

    def verify(self, token: str) -> OidcIdentity:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise OidcTokenError("Invalid or expired access token.") from exc
        if header.get("alg") not in self.algorithms or not header.get("kid"):
            raise OidcTokenError("The access token uses an unsupported signing key or algorithm.")
        try:
            signing_key = self.jwk_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=list(self.algorithms),
                audience=self.audience,
                issuer=self.issuer,
                leeway=self.clock_skew_seconds,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.PyJWKClientConnectionError as exc:
            raise OidcProviderError("The identity provider signing keys are unavailable.") from exc
        except jwt.PyJWKClientError as exc:
            raise OidcTokenError("The access token references an unknown signing key.") from exc
        except jwt.PyJWTError as exc:
            raise OidcTokenError("Invalid or expired access token.") from exc

        subject = payload.get("sub")
        tenant_id = self._claim(payload, self.tenant_claim)
        role_value = self._claim(payload, self.role_claim)
        external_roles = [role_value] if isinstance(role_value, str) else role_value
        if not isinstance(external_roles, list) or not all(isinstance(role, str) for role in external_roles):
            raise OidcTokenError("The configured OIDC role claim must be a string or string array.")
        mapped_roles = {self.role_map[role] for role in external_roles if role in self.role_map}
        if len(mapped_roles) != 1:
            raise OidcTokenError("The access token must map to exactly one CareFlow role.")
        if not isinstance(subject, str) or not subject or not isinstance(tenant_id, str) or not tenant_id:
            raise OidcTokenError("OIDC subject and tenant claims must be non-empty strings.")
        return OidcIdentity(subject=subject[:120], role=mapped_roles.pop(), tenant_id=tenant_id[:120])
