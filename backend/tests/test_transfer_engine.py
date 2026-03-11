"""Tests for the transfer engine core logic."""

from __future__ import annotations

import hashlib
import os
import tempfile

import pytest

from transfer.engine import TransferEngine
from transfer.models import TransferDirection, TransferInfo, TransferStatus


def _make_info(**kwargs) -> TransferInfo:
    defaults = {
        "transfer_id": "test-001",
        "file_name": "test.bin",
        "file_size": 1024,
        "direction": TransferDirection.SEND,
        "device_id": "dev-001",
        "device_name": "TestDevice",
    }
    defaults.update(kwargs)
    return TransferInfo(**defaults)


class TestTransferEngine:
    def test_progress_tracking(self):
        info = _make_info(file_size=1000)
        engine = TransferEngine(info)
        engine.update_progress(500)
        assert info.transferred_bytes == 500
        assert info.progress == 50.0

    def test_progress_100_percent(self):
        info = _make_info(file_size=1000)
        engine = TransferEngine(info)
        engine.update_progress(1000)
        assert info.progress == 100.0

    def test_hash_computation(self):
        info = _make_info()
        engine = TransferEngine(info)
        data = b"hello world"
        engine.update_hash(data)
        digest = engine.finalize_hash()
        assert digest == hashlib.sha256(data).hexdigest()

    def test_hash_incremental(self):
        info = _make_info()
        engine = TransferEngine(info)
        engine.update_hash(b"hello ")
        engine.update_hash(b"world")
        digest = engine.finalize_hash()
        assert digest == hashlib.sha256(b"hello world").hexdigest()

    def test_pause_resume(self):
        info = _make_info()
        engine = TransferEngine(info)
        assert info.status == TransferStatus.QUEUED

        engine.pause()
        assert info.status == TransferStatus.PAUSED

        engine.resume()
        assert info.status == TransferStatus.TRANSFERRING

    def test_cancel(self):
        info = _make_info()
        engine = TransferEngine(info)
        engine.cancel()
        assert info.status == TransferStatus.CANCELLED
        assert engine.is_cancelled

    def test_encryption_roundtrip(self):
        from security.encryption import ChunkEncryptor
        key = ChunkEncryptor.generate_key()

        info = _make_info()
        engine = TransferEngine(info)
        engine.set_encryption(key)
        assert info.encrypted

        plaintext = b"sensitive file data " * 100
        encrypted = engine.encrypt_chunk(plaintext)
        assert encrypted != plaintext

        # Create a new engine for decryption
        info2 = _make_info()
        engine2 = TransferEngine(info2)
        engine2.set_encryption(key)
        decrypted = engine2.decrypt_chunk(encrypted)
        assert decrypted == plaintext

    @pytest.mark.asyncio
    async def test_read_file_chunks(self):
        # Create a temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            data = os.urandom(4096)
            f.write(data)
            f.flush()
            path = f.name

        try:
            info = _make_info(file_size=4096)
            engine = TransferEngine(info)
            engine._chunk_size = 1024  # Small chunks for testing

            chunks = []
            async for chunk in engine.read_file_chunks(path):
                chunks.append(chunk)

            assert len(chunks) == 4
            reassembled = b"".join(chunks)
            assert reassembled == data
            assert info.status == TransferStatus.COMPLETED
            assert info.checksum == hashlib.sha256(data).hexdigest()
        finally:
            os.unlink(path)

    def test_write_chunk_sync(self):
        info = _make_info()
        engine = TransferEngine(info)

        with tempfile.NamedTemporaryFile(delete=False) as f:
            path = f.name

        try:
            engine._write_sync(path, b"hello", 0)
            engine._write_sync(path, b" world", 5)

            with open(path, "rb") as f:
                assert f.read() == b"hello world"
        finally:
            os.unlink(path)
