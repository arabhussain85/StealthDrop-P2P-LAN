"""Tests for AES-256-GCM encryption."""

from __future__ import annotations

import pytest

from security.encryption import ChunkEncryptor
from security.pin import generate_pin, hash_pin, verify_pin


class TestChunkEncryptor:
    def test_encrypt_decrypt_roundtrip(self):
        encryptor = ChunkEncryptor()
        plaintext = b"The quick brown fox jumps over the lazy dog"
        ciphertext = encryptor.encrypt_chunk(plaintext)
        assert ciphertext != plaintext
        decrypted = encryptor.decrypt_chunk(ciphertext)
        assert decrypted == plaintext

    def test_different_nonces(self):
        encryptor = ChunkEncryptor()
        plaintext = b"same data"
        ct1 = encryptor.encrypt_chunk(plaintext)
        ct2 = encryptor.encrypt_chunk(plaintext)
        # Different nonces should produce different ciphertexts
        assert ct1 != ct2

    def test_key_hex_roundtrip(self):
        enc1 = ChunkEncryptor()
        key_hex = enc1.key_hex()
        enc2 = ChunkEncryptor.from_key_hex(key_hex)
        plaintext = b"test data"
        ciphertext = enc1.encrypt_chunk(plaintext)
        decrypted = enc2.decrypt_chunk(ciphertext)
        assert decrypted == plaintext

    def test_wrong_key_fails(self):
        enc1 = ChunkEncryptor()
        enc2 = ChunkEncryptor()  # Different key
        plaintext = b"secret"
        ciphertext = enc1.encrypt_chunk(plaintext)
        with pytest.raises(Exception):
            enc2.decrypt_chunk(ciphertext)

    def test_large_chunk(self):
        encryptor = ChunkEncryptor()
        plaintext = b"\x00" * (1024 * 1024)  # 1 MB
        ciphertext = encryptor.encrypt_chunk(plaintext)
        decrypted = encryptor.decrypt_chunk(ciphertext)
        assert decrypted == plaintext

    def test_invalid_key_length(self):
        with pytest.raises(ValueError):
            ChunkEncryptor(b"short_key")

    def test_associated_data(self):
        encryptor = ChunkEncryptor()
        plaintext = b"data"
        aad = b"chunk_001"
        ciphertext = encryptor.encrypt_chunk(plaintext, associated_data=aad)
        decrypted = encryptor.decrypt_chunk(ciphertext, associated_data=aad)
        assert decrypted == plaintext

    def test_wrong_associated_data_fails(self):
        encryptor = ChunkEncryptor()
        plaintext = b"data"
        ciphertext = encryptor.encrypt_chunk(plaintext, associated_data=b"correct")
        with pytest.raises(Exception):
            encryptor.decrypt_chunk(ciphertext, associated_data=b"wrong")


class TestPin:
    def test_generate_pin_length(self):
        pin = generate_pin(6)
        assert len(pin) == 6
        assert pin.isdigit()

    def test_generate_pin_default(self):
        pin = generate_pin()
        assert len(pin) == 6

    def test_hash_and_verify(self):
        pin = "123456"
        h = hash_pin(pin)
        assert verify_pin("123456", h) is True
        assert verify_pin("654321", h) is False

    def test_hash_is_deterministic(self):
        assert hash_pin("0000") == hash_pin("0000")
