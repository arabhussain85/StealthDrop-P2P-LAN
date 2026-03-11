"""Core transfer engine: chunk reading/writing, SHA-256 verification."""

from __future__ import annotations

import asyncio
import hashlib
import os
import time
from collections import deque
from pathlib import Path

import structlog

from config import settings
from security.encryption import ChunkEncryptor
from transfer.models import TransferDirection, TransferInfo, TransferStatus

logger = structlog.get_logger()

# Speed history window
SPEED_HISTORY_MAX = 30


class TransferEngine:
    """Handles the low-level chunk-based file transfer logic."""

    def __init__(self, transfer_info: TransferInfo) -> None:
        self.info = transfer_info
        self._paused = asyncio.Event()
        self._paused.set()  # Not paused initially
        self._cancelled = False
        self._hasher = hashlib.sha256()
        self._start_time: float = 0
        self._last_speed_time: float = 0
        self._last_speed_bytes: int = 0
        self._speed_samples: deque[float] = deque(maxlen=SPEED_HISTORY_MAX)
        self._encryptor: ChunkEncryptor | None = None
        self._chunk_size = settings.chunk_size

    def set_encryption(self, key: bytes) -> None:
        """Enable encryption with the given key."""
        self._encryptor = ChunkEncryptor(key)
        self.info.encrypted = True

    def pause(self) -> None:
        """Pause the transfer."""
        self._paused.clear()
        self.info.status = TransferStatus.PAUSED
        logger.info("transfer_paused", transfer_id=self.info.transfer_id)

    def resume(self) -> None:
        """Resume the transfer."""
        self._paused.set()
        self.info.status = TransferStatus.TRANSFERRING
        logger.info("transfer_resumed", transfer_id=self.info.transfer_id)

    def cancel(self) -> None:
        """Cancel the transfer."""
        self._cancelled = True
        self._paused.set()  # Unblock if paused
        self.info.status = TransferStatus.CANCELLED
        logger.info("transfer_cancelled", transfer_id=self.info.transfer_id)

    @property
    def is_cancelled(self) -> bool:
        return self._cancelled

    async def wait_if_paused(self) -> None:
        """Block until transfer is resumed or cancelled."""
        await self._paused.wait()

    def update_progress(self, bytes_transferred: int) -> None:
        """Update progress metrics after transferring bytes."""
        self.info.transferred_bytes += bytes_transferred
        now = time.time()

        if self._start_time == 0:
            self._start_time = now
            self._last_speed_time = now
            self._last_speed_bytes = 0

        # Calculate current speed (over last second)
        time_delta = now - self._last_speed_time
        if time_delta >= 0.5:
            bytes_delta = self.info.transferred_bytes - self._last_speed_bytes
            current_speed = bytes_delta / time_delta if time_delta > 0 else 0
            self.info.speed = current_speed
            self._speed_samples.append(current_speed)
            self.info.speed_history = list(self._speed_samples)
            self._last_speed_time = now
            self._last_speed_bytes = self.info.transferred_bytes

        # Average speed
        elapsed = now - self._start_time
        if elapsed > 0:
            self.info.average_speed = self.info.transferred_bytes / elapsed

        # Progress percentage
        if self.info.file_size > 0:
            self.info.progress = (
                self.info.transferred_bytes / self.info.file_size
            ) * 100.0

        # ETA
        if self.info.average_speed > 0 and self.info.file_size > 0:
            remaining = self.info.file_size - self.info.transferred_bytes
            self.info.eta_seconds = remaining / self.info.average_speed
        else:
            self.info.eta_seconds = 0

    def update_hash(self, data: bytes) -> None:
        """Update the running SHA-256 hash with new data."""
        self._hasher.update(data)

    def finalize_hash(self) -> str:
        """Get the final SHA-256 hex digest."""
        digest = self._hasher.hexdigest()
        self.info.checksum = digest
        return digest

    def encrypt_chunk(self, data: bytes) -> bytes:
        """Encrypt a chunk if encryption is enabled."""
        if self._encryptor:
            return self._encryptor.encrypt_chunk(data)
        return data

    def decrypt_chunk(self, data: bytes) -> bytes:
        """Decrypt a chunk if encryption is enabled."""
        if self._encryptor:
            return self._encryptor.decrypt_chunk(data)
        return data

    async def read_file_chunks(self, file_path: str):
        """Async generator yielding file chunks."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        self.info.file_size = path.stat().st_size
        self.info.status = TransferStatus.TRANSFERRING
        self._start_time = time.time()

        offset = self.info.transferred_bytes
        async with asyncio.Lock():
            with open(path, "rb") as f:
                if offset > 0:
                    f.seek(offset)

                while not self._cancelled:
                    await self.wait_if_paused()
                    if self._cancelled:
                        break

                    chunk = f.read(self._chunk_size)
                    if not chunk:
                        break

                    self.update_hash(chunk)
                    encrypted_chunk = self.encrypt_chunk(chunk)
                    self.update_progress(len(chunk))
                    yield encrypted_chunk

        if not self._cancelled:
            self.info.status = TransferStatus.COMPLETED
            self.finalize_hash()

    async def write_chunk(self, file_path: str, chunk: bytes, offset: int) -> int:
        """Write a received chunk to the output file."""
        decrypted = self.decrypt_chunk(chunk)
        self.update_hash(decrypted)

        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._write_sync, str(path), decrypted, offset)

        self.update_progress(len(decrypted))
        return len(decrypted)

    @staticmethod
    def _write_sync(path: str, data: bytes, offset: int) -> None:
        mode = "r+b" if os.path.exists(path) else "wb"
        with open(path, mode) as f:
            f.seek(offset)
            f.write(data)
