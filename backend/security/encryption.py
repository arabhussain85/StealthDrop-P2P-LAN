"""AES-256-GCM encryption for file transfer chunks."""

from __future__ import annotations

import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class ChunkEncryptor:
    """Handles AES-256-GCM encryption/decryption for transfer chunks."""

    def __init__(self, key: bytes | None = None) -> None:
        if key is None:
            key = AESGCM.generate_key(bit_length=256)
        if len(key) != 32:
            raise ValueError("AES-256 key must be exactly 32 bytes")
        self._key = key
        self._aesgcm = AESGCM(key)

    @property
    def key(self) -> bytes:
        return self._key

    @staticmethod
    def generate_key() -> bytes:
        """Generate a new random AES-256 key."""
        return AESGCM.generate_key(bit_length=256)

    def encrypt_chunk(self, plaintext: bytes, associated_data: bytes | None = None) -> bytes:
        """Encrypt a chunk. Returns nonce (12 bytes) + ciphertext."""
        nonce = os.urandom(12)
        ciphertext = self._aesgcm.encrypt(nonce, plaintext, associated_data)
        return nonce + ciphertext

    def decrypt_chunk(self, data: bytes, associated_data: bytes | None = None) -> bytes:
        """Decrypt a chunk. Input is nonce (12 bytes) + ciphertext."""
        if len(data) < 12:
            raise ValueError("Encrypted data too short")
        nonce = data[:12]
        ciphertext = data[12:]
        return self._aesgcm.decrypt(nonce, ciphertext, associated_data)

    @classmethod
    def from_key_hex(cls, key_hex: str) -> "ChunkEncryptor":
        """Create encryptor from hex-encoded key."""
        return cls(bytes.fromhex(key_hex))

    def key_hex(self) -> str:
        """Return hex-encoded key for transmission."""
        return self._key.hex()
