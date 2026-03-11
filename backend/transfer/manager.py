"""Transfer manager: orchestrates concurrent transfers, queue, retry."""

from __future__ import annotations

import asyncio
import datetime
from typing import Callable

import structlog

from config import settings
from transfer.client import transfer_client
from transfer.models import TransferInfo, TransferStatus

logger = structlog.get_logger()

MAX_RETRIES = 3
BASE_RETRY_DELAY = 2.0  # seconds


class TransferManager:
    """Orchestrates all active and queued transfers."""

    def __init__(self) -> None:
        self._queue: list[dict] = []  # queued send requests
        self._active: dict[str, TransferInfo] = {}  # transfer_id -> info
        self._tasks: dict[str, asyncio.Task] = {}
        self._semaphore: asyncio.Semaphore | None = None
        self._on_progress: Callable | None = None
        self._on_complete: Callable | None = None
        self._on_incoming: Callable | None = None

    def set_callbacks(
        self,
        on_progress: Callable | None = None,
        on_complete: Callable | None = None,
        on_incoming: Callable | None = None,
    ) -> None:
        self._on_progress = on_progress
        self._on_complete = on_complete
        self._on_incoming = on_incoming

    def initialize(self) -> None:
        self._semaphore = asyncio.Semaphore(settings.max_concurrent_transfers)

    async def enqueue_send(
        self,
        file_path: str,
        target_ip: str,
        target_port: int,
        device_id: str,
        device_name: str,
        encrypted: bool = False,
    ) -> str:
        """Add a file send to the queue and start processing."""
        request = {
            "file_path": file_path,
            "target_ip": target_ip,
            "target_port": target_port,
            "device_id": device_id,
            "device_name": device_name,
            "encrypted": encrypted,
            "retries": 0,
        }
        self._queue.append(request)

        task = asyncio.create_task(self._process_send(request))
        task_id = f"send_{id(request)}"
        self._tasks[task_id] = task

        return task_id

    async def _process_send(self, request: dict) -> None:
        """Process a send request with semaphore and retry logic."""
        if self._semaphore is None:
            self.initialize()

        async with self._semaphore:
            retries = 0
            while retries <= MAX_RETRIES:
                info = await transfer_client.send_file(
                    file_path=request["file_path"],
                    target_ip=request["target_ip"],
                    target_port=request["target_port"],
                    device_id=request["device_id"],
                    device_name=request["device_name"],
                    encrypted=request["encrypted"],
                    on_progress=self._handle_progress,
                    on_complete=self._handle_complete,
                )

                self._active[info.transfer_id] = info

                if info.status == TransferStatus.COMPLETED:
                    break
                elif info.status in (TransferStatus.CANCELLED,):
                    break
                elif info.status == TransferStatus.FAILED and retries < MAX_RETRIES:
                    retries += 1
                    delay = BASE_RETRY_DELAY * (2 ** (retries - 1))
                    logger.info(
                        "transfer_retry",
                        transfer_id=info.transfer_id,
                        retry=retries,
                        delay=delay,
                    )
                    await asyncio.sleep(delay)
                else:
                    break

            # Remove from queue
            if request in self._queue:
                self._queue.remove(request)

    async def _handle_progress(self, info: TransferInfo) -> None:
        self._active[info.transfer_id] = info
        if self._on_progress:
            try:
                result = self._on_progress(info)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as exc:
                logger.error("progress_callback_error", error=str(exc))

    async def _handle_complete(self, info: TransferInfo) -> None:
        self._active[info.transfer_id] = info
        if self._on_complete:
            try:
                result = self._on_complete(info)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as exc:
                logger.error("complete_callback_error", error=str(exc))

    def get_active_transfers(self) -> list[TransferInfo]:
        return list(self._active.values())

    def get_transfer(self, transfer_id: str) -> TransferInfo | None:
        return self._active.get(transfer_id)

    def pause_transfer(self, transfer_id: str) -> bool:
        engine = transfer_client.get_engine(transfer_id)
        if engine:
            engine.pause()
            return True

        from transfer.server import transfer_server
        engine = transfer_server.get_engine(transfer_id)
        if engine:
            engine.pause()
            return True
        return False

    def resume_transfer(self, transfer_id: str) -> bool:
        engine = transfer_client.get_engine(transfer_id)
        if engine:
            engine.resume()
            return True

        from transfer.server import transfer_server
        engine = transfer_server.get_engine(transfer_id)
        if engine:
            engine.resume()
            return True
        return False

    def cancel_transfer(self, transfer_id: str) -> bool:
        engine = transfer_client.get_engine(transfer_id)
        if engine:
            engine.cancel()
            return True

        from transfer.server import transfer_server
        engine = transfer_server.get_engine(transfer_id)
        if engine:
            engine.cancel()
            return True
        return False

    def reorder_queue(self, transfer_ids: list[str]) -> None:
        """Reorder the active transfers display order."""
        ordered = []
        for tid in transfer_ids:
            info = self._active.get(tid)
            if info:
                ordered.append(info)
        # Update queue positions
        for idx, info in enumerate(ordered):
            info.queue_position = idx

    def remove_completed(self, transfer_id: str) -> None:
        self._active.pop(transfer_id, None)

    def register_incoming(self, info: TransferInfo) -> None:
        """Register an incoming transfer from the server."""
        self._active[info.transfer_id] = info


# Singleton
transfer_manager = TransferManager()
