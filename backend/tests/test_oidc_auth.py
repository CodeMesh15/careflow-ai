"""OIDC/JWKS authentication contract tests."""

import asyncio
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient

from config import settings
from main import app
from security import register_oidc_verifier, require_roles, validate_security_configuration
from services.oidc_auth import (
    OidcConfigurationError,
    OidcIdentity,
    OidcProviderError,
    OidcTokenError,
    OidcVerifier,
)


ISSUER = "https://identity.example.test"
AUDIENCE = "careflow-api"
ROLE_MAP = '{"facility-evaluator":"evaluator","facility-admin":"admin"}'


class StaticJwkClient:
    def __init__(self, key):
        self.key = key
        self.calls = 0

    def get_signing_key_from_jwt(self, _token):
        self.calls += 1
        return SimpleNamespace(key=self.key)


class FailingJwkClient:
    def get_signing_key_from_jwt(self, _token):
        raise jwt.PyJWKClientConnectionError("offline")


def make_token(private_key, **overrides):
    now = int(time.time())
    claims = {
        "sub": "user-42",
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + 300,
        "roles": ["facility-evaluator"],
        "tenant_id": "facility-passau",
    }
    claims.update(overrides)
    return jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": "key-1"})


def make_verifier(key, **overrides):
    configuration = {
        "issuer": ISSUER,
        "audience": AUDIENCE,
        "jwks_url": "https://identity.example.test/jwks",
        "role_map_json": ROLE_MAP,
        "jwk_client": StaticJwkClient(key),
    }
    configuration.update(overrides)
    return OidcVerifier(**configuration)


class OidcAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.public_key = cls.private_key.public_key()

    def tearDown(self):
        register_oidc_verifier(None)

    def test_valid_token_maps_subject_role_and_tenant(self):
        identity = make_verifier(self.public_key).verify(make_token(self.private_key))
        self.assertEqual(identity, OidcIdentity("user-42", "evaluator", "facility-passau"))

    def test_signature_issuer_audience_and_expiry_are_enforced(self):
        other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        verifier = make_verifier(self.public_key)
        invalid_tokens = [
            make_token(other_key),
            make_token(self.private_key, iss="https://wrong.example.test"),
            make_token(self.private_key, aud="wrong-api"),
            make_token(self.private_key, exp=int(time.time()) - 60),
        ]
        for token in invalid_tokens:
            with self.subTest(token=token[-12:]), self.assertRaises(OidcTokenError):
                verifier.verify(token)

    def test_symmetric_algorithm_is_rejected_before_key_lookup(self):
        client = StaticJwkClient(self.public_key)
        verifier = make_verifier(self.public_key, jwk_client=client)
        token = jwt.encode(
            {"sub": "user-42"},
            "not-used-but-long-enough-for-an-hmac-test",
            algorithm="HS256",
            headers={"kid": "key-1"},
        )
        with self.assertRaises(OidcTokenError):
            verifier.verify(token)
        self.assertEqual(client.calls, 0)

    def test_role_and_tenant_contract_rejects_ambiguous_or_missing_claims(self):
        verifier = make_verifier(self.public_key)
        with self.assertRaises(OidcTokenError):
            verifier.verify(make_token(self.private_key, roles=["facility-evaluator", "facility-admin"]))
        token_without_tenant = make_token(self.private_key)
        payload = jwt.decode(token_without_tenant, options={"verify_signature": False})
        payload.pop("tenant_id")
        token_without_tenant = jwt.encode(
            payload, self.private_key, algorithm="RS256", headers={"kid": "key-1"}
        )
        with self.assertRaises(OidcTokenError):
            verifier.verify(token_without_tenant)

    def test_discovery_rejects_an_issuer_mismatch(self):
        def fetch_json(_url, _timeout):
            return {"issuer": "https://attacker.example", "jwks_uri": "https://attacker.example/jwks"}

        with self.assertRaises(OidcConfigurationError):
            OidcVerifier(
                issuer=ISSUER,
                audience=AUDIENCE,
                role_map_json=ROLE_MAP,
                fetch_json=fetch_json,
                jwk_client=StaticJwkClient(self.public_key),
            )

    def test_configuration_rejects_insecure_urls_and_hmac(self):
        with self.assertRaises(OidcConfigurationError):
            make_verifier(self.public_key, issuer="http://identity.example.test")
        with self.assertRaises(OidcConfigurationError):
            make_verifier(self.public_key, algorithms="HS256")
        with self.assertRaises(OidcConfigurationError):
            make_verifier(self.public_key, role_map_json='{"owner":"superuser"}')

    def test_security_dependency_maps_oidc_failures_and_identity(self):
        original_mode = settings.AUTH_MODE
        try:
            settings.AUTH_MODE = "oidc"
            register_oidc_verifier(make_verifier(self.public_key))
            actor = asyncio.run(
                require_roles("evaluator")(None, None, None, f"Bearer {make_token(self.private_key)}")
            )
            self.assertEqual((actor.actor_id, actor.tenant_id), ("user-42", "facility-passau"))
            register_oidc_verifier(
                make_verifier(self.public_key, jwk_client=FailingJwkClient())
            )
            with self.assertRaises(HTTPException) as unavailable:
                asyncio.run(
                    require_roles("evaluator")(None, None, None, f"Bearer {make_token(self.private_key)}")
                )
            self.assertEqual(unavailable.exception.status_code, 503)
        finally:
            settings.AUTH_MODE = original_mode

    def test_oidc_configuration_validation_does_not_fetch_discovery(self):
        originals = {
            name: getattr(settings, name)
            for name in ("AUTH_MODE", "OIDC_ISSUER", "OIDC_AUDIENCE", "OIDC_JWKS_URL")
        }
        try:
            settings.AUTH_MODE = "oidc"
            settings.OIDC_ISSUER = ISSUER
            settings.OIDC_AUDIENCE = AUDIENCE
            settings.OIDC_JWKS_URL = ""
            validate_security_configuration()
        finally:
            for name, value in originals.items():
                setattr(settings, name, value)

    def test_session_and_clinical_workflow_routes_require_identity(self):
        original_mode = settings.AUTH_MODE
        try:
            settings.AUTH_MODE = "development"
            with TestClient(app) as client:
                self.assertEqual(client.get("/api/session").status_code, 401)
                self.assertEqual(client.get("/api/voice/capabilities").status_code, 401)
                headers = {
                    "X-Actor-Id": "local-admin",
                    "X-Actor-Role": "admin",
                    "X-Tenant-Id": "facility-passau",
                }
                session = client.get("/api/session", headers=headers)
                self.assertEqual(session.status_code, 200)
                self.assertEqual(session.json()["tenant_id"], "facility-passau")
                self.assertEqual(client.get("/api/voice/capabilities", headers=headers).status_code, 200)
        finally:
            settings.AUTH_MODE = original_mode

    def test_pyjwk_client_refreshes_when_a_rotated_kid_appears(self):
        first = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        second = rsa.generate_private_key(public_exponent=65537, key_size=2048)

        def public_jwk(key, kid):
            value = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
            value.update({"kid": kid, "use": "sig", "alg": "RS256"})
            return value

        class Handler(BaseHTTPRequestHandler):
            keys = [public_jwk(first, "key-1")]
            requests = 0

            def do_GET(self):
                type(self).requests += 1
                body = json.dumps({"keys": type(self).keys}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, _format, *_args):
                return

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            verifier = OidcVerifier(
                issuer="http://127.0.0.1",
                audience=AUDIENCE,
                jwks_url=f"http://127.0.0.1:{server.server_port}/jwks",
                role_map_json=ROLE_MAP,
                environment="development",
            )
            first_token = make_token(first, iss="http://127.0.0.1")
            self.assertEqual(verifier.verify(first_token).role, "evaluator")
            Handler.keys = [public_jwk(second, "key-2")]
            rotated_token = jwt.encode(
                {
                    **jwt.decode(
                        make_token(second, iss="http://127.0.0.1"),
                        options={"verify_signature": False},
                    )
                },
                second,
                algorithm="RS256",
                headers={"kid": "key-2"},
            )
            self.assertEqual(verifier.verify(rotated_token).tenant_id, "facility-passau")
            self.assertGreaterEqual(Handler.requests, 2)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
