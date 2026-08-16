"""Envelope-key provider boundary for local development and external KMS adapters."""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from typing import Protocol

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from config import settings


DEVELOPMENT_MASTER_KEY_B64 = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="


@dataclass(frozen=True)
class WrappedKey:
    key_id: str
    ciphertext: bytes
    nonce: bytes


class KeyProvider(Protocol):
    provider_name: str

    def generate_data_key(self, tenant_id: str, record_id: str) -> tuple[bytes, WrappedKey]: ...
    def wrap_data_key(self, data_key: bytes, tenant_id: str, record_id: str) -> WrappedKey: ...
    def unwrap_data_key(self, wrapped: WrappedKey, tenant_id: str, record_id: str) -> bytes: ...


class LocalAesKeyProvider:
    provider_name = "local-aesgcm"

    def __init__(self, master_key: bytes, key_id: str):
        if len(master_key) != 32:
            raise ValueError("The local master key must be exactly 32 bytes.")
        if not key_id:
            raise ValueError("A non-empty encryption key id is required.")
        self._master = AESGCM(master_key)
        self.key_id = key_id

    @classmethod
    def from_base64(cls, key_b64: str, key_id: str) -> "LocalAesKeyProvider":
        try:
            key = base64.b64decode(key_b64, validate=True)
        except (ValueError, TypeError) as exc:
            raise ValueError("ENCRYPTION_MASTER_KEY_B64 must be valid base64.") from exc
        return cls(key, key_id)

    @staticmethod
    def _aad(tenant_id: str, record_id: str) -> bytes:
        return f"careflow:key-wrap:v1:{tenant_id}:{record_id}".encode("utf-8")

    def generate_data_key(self, tenant_id: str, record_id: str) -> tuple[bytes, WrappedKey]:
        data_key = AESGCM.generate_key(bit_length=256)
        return data_key, self.wrap_data_key(data_key, tenant_id, record_id)

    def wrap_data_key(self, data_key: bytes, tenant_id: str, record_id: str) -> WrappedKey:
        nonce = os.urandom(12)
        ciphertext = self._master.encrypt(nonce, data_key, self._aad(tenant_id, record_id))
        return WrappedKey(self.key_id, ciphertext, nonce)

    def unwrap_data_key(self, wrapped: WrappedKey, tenant_id: str, record_id: str) -> bytes:
        if wrapped.key_id != self.key_id:
            raise ValueError(f"Key provider {self.key_id} cannot unwrap key {wrapped.key_id}.")
        return self._master.decrypt(wrapped.nonce, wrapped.ciphertext, self._aad(tenant_id, record_id))


_registered_provider: KeyProvider | None = None


def register_key_provider(provider: KeyProvider | None) -> None:
    """Register an external KMS/HSM adapter at process startup."""
    global _registered_provider
    _registered_provider = provider


def get_key_provider() -> KeyProvider:
    if _registered_provider is not None:
        return _registered_provider
    if settings.KEY_PROVIDER != "local":
        raise RuntimeError("An external key provider must be registered before startup.")
    return LocalAesKeyProvider.from_base64(
        settings.ENCRYPTION_MASTER_KEY_B64,
        settings.ENCRYPTION_KEY_ID,
    )


def validate_encryption_configuration() -> None:
    provider = get_key_provider()
    if (
        settings.ENVIRONMENT != "development"
        and settings.KEY_PROVIDER == "local"
        and settings.ENCRYPTION_MASTER_KEY_B64 == DEVELOPMENT_MASTER_KEY_B64
    ):
        raise RuntimeError("Non-development environments cannot use the default encryption master key.")
    if not provider.provider_name:
        raise RuntimeError("The encryption key provider must expose a provider name.")
