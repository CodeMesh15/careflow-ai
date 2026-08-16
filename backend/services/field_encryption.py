"""Tenant-bound JSON envelope encryption for persisted sensitive fields."""

from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from services.key_management import KeyProvider, WrappedKey, get_key_provider


@dataclass(frozen=True)
class EncryptedJson:
    ciphertext: str
    payload_nonce: str
    encrypted_data_key: str
    key_wrap_nonce: str
    key_id: str
    version: int = 1


def _encode(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _decode(value: str) -> bytes:
    return base64.b64decode(value, validate=True)


def _aad(tenant_id: str, purpose: str, record_id: str) -> bytes:
    return f"careflow:field:v1:{tenant_id}:{purpose}:{record_id}".encode("utf-8")


def encrypt_json(
    value: dict,
    *,
    tenant_id: str,
    purpose: str,
    record_id: str,
    provider: KeyProvider | None = None,
) -> EncryptedJson:
    provider = provider or get_key_provider()
    data_key, wrapped = provider.generate_data_key(tenant_id, record_id)
    nonce = os.urandom(12)
    plaintext = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ciphertext = AESGCM(data_key).encrypt(nonce, plaintext, _aad(tenant_id, purpose, record_id))
    return EncryptedJson(
        ciphertext=_encode(ciphertext),
        payload_nonce=_encode(nonce),
        encrypted_data_key=_encode(wrapped.ciphertext),
        key_wrap_nonce=_encode(wrapped.nonce),
        key_id=wrapped.key_id,
    )


def decrypt_json(
    envelope: EncryptedJson,
    *,
    tenant_id: str,
    purpose: str,
    record_id: str,
    provider: KeyProvider | None = None,
) -> dict:
    provider = provider or get_key_provider()
    wrapped = WrappedKey(
        envelope.key_id,
        _decode(envelope.encrypted_data_key),
        _decode(envelope.key_wrap_nonce),
    )
    data_key = provider.unwrap_data_key(wrapped, tenant_id, record_id)
    plaintext = AESGCM(data_key).decrypt(
        _decode(envelope.payload_nonce),
        _decode(envelope.ciphertext),
        _aad(tenant_id, purpose, record_id),
    )
    result = json.loads(plaintext)
    if not isinstance(result, dict):
        raise ValueError("Encrypted JSON payload must decode to an object.")
    return result
