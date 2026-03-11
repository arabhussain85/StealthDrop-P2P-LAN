"""TCP server for receiving incoming file transfers."""

from __future__ import annotations

import asyncio
import json
import struct
import uuid
from pathlib import Path
from typing import Callable

import structlog

from config import settings
from transfer.engine import TransferEngine
from transfer.models import (
    IncomingTransferPrompt,
    TransferDirection,
    TransferInfo,
    TransferStatus,
)

logger = structlog.get_logger()

# Protocol: 4 bytes length prefix + JSON/binary data
HEADER_SIZE = 4
METADATA_MARKER = b"META"
CHUNK_MARKER = b"DATA"
DONE_MARKER = b"DONE"
CANCEL_MARKER = b"CNCL"


class TransferServer:
    """TCP server for receiving file transfers from peers."""

    def __init__(self) -> None:
        self._server: asyncio.Server | None = None
        self._on_incoming: Callable | None = None
        self._on_progress: Callable | None = None
        self._on_complete: Callable | None = None
        self._pending_transfers: dict[str, asyncio.Future] = {}
        self._active_engines: dict[str, TransferEngine] = {}

    def set_callbacks(
        self,
        on_incoming: Callable | None = None,
        on_progress: Callable | None = None,
        on_complete: Callable | None = None,
    ) -> None:
        self._on_incoming = on_incoming
        self._on_progress = on_progress
        self._on_complete = on_complete

    async def start(self, port: int | None = None) -> None:
        port = port or settings.transfer_port
        self._server = await asyncio.start_server(
            self._handle_connection, "0.0.0.0", port
        )
        logger.info("transfer_server_started", port=port)

    async def stop(self) -> None:
        if self._server:
            self._server.close()
            await self._server.wait_closed()
        for engine in self._active_engines.values():
            engine.cancel()
        logger.info("transfer_server_stopped")

    def respond_to_transfer(self, transfer_id: str, accepted: bool) -> None:
        """Accept or reject a pending incoming transfer."""
        future = self._pending_transfers.get(transfer_id)
        if future and not future.done():
            future.set_result(accepted)

    def get_engine(self, transfer_id: str) -> TransferEngine | None:
        return self._active_engines.get(transfer_id)

    async def _handle_connection(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        addr = writer.get_extra_info("peername")
        logger.info("incoming_connection", addr=addr)

        try:
            # Read metadata header
            marker = await reader.readexactly(4)
            if marker != METADATA_MARKER:
                logger.warning("invalid_transfer_header", addr=addr)
                writer.close()
                return

            length_data = await reader.readexactly(4)
            length = struct.unpack("!I", length_data)[0]
            metadata_raw = await reader.readexactly(length)
            metadata = json.loads(metadata_raw.decode("utf-8"))

            transfer_id = metadata.get("transfer_id", str(uuid.uuid4()))
            file_name = metadata["file_name"]
            file_size = metadata["file_size"]
            file_type = metadata.get("file_type", "unknown")
            sender_id = metadata["sender_id"]
            sender_name = metadata["sender_name"]
            encrypted = metadata.get("encrypted", False)
            encryption_key = metadata.get("encryption_key")

            # Create transfer info
            info = TransferInfo(
                transfer_id=transfer_id,
                file_name=file_name,
                file_size=file_size,
                file_type=file_type,
                direction=TransferDirection.RECEIVE,
                device_id=sender_id,
                device_name=sender_name,
                status=TransferStatus.WAITING_ACCEPTANCE,
                encrypted=encrypted,
            )

            engine = TransferEngine(info)
            if encrypted and encryption_key:
                engine.set_encryption(bytes.fromhex(encryption_key))

            self._active_engines[transfer_id] = engine

            # Notify about incoming transfer
            accepted = True
            if self._on_incoming:
                prompt = IncomingTransferPrompt(
                    transfer_id=transfer_id,
                    file_name=file_name,
                    file_size=file_size,
                    file_type=file_type,
                    sender_device_id=sender_id,
                    sender_device_name=sender_name,
                    encrypted=encrypted,
                )
                future = asyncio.get_event_loop().create_future()
                self._pending_transfers[transfer_id] = future

                result = self._on_incoming(prompt)
                if asyncio.iscoroutine(result):
                    await result

                try:
                    accepted = await asyncio.wait_for(future, timeout=120)
                except asyncio.TimeoutError:
                    accepted = False
                finally:
                    self._pending_transfers.pop(transfer_id, None)

            # Send acceptance response
            response = json.dumps({"accepted": accepted}).encode("utf-8")
            writer.write(struct.pack("!I", len(response)))
            writer.write(response)
            await writer.drain()

            if not accepted:
                info.status = TransferStatus.CANCELLED
                if self._on_complete:
                    await self._notify_callback(self._on_complete, info)
                self._active_engines.pop(transfer_id, None)
                writer.close()
                return

            # Receive chunks
            output_path = str(
                Path(settings.download_dir) / file_name
            )
            # Handle duplicate file names
            base_path = Path(settings.download_dir)
            stem = Path(file_name).stem
            suffix = Path(file_name).suffix
            counter = 1
            while Path(output_path).exists():
                output_path = str(base_path / f"{stem} ({counter}){suffix}")
                counter += 1

            info.file_path = output_path
            info.status = TransferStatus.TRANSFERRING

            offset = 0
            while True:
                await engine.wait_if_paused()
                if engine.is_cancelled:
                    break

                try:
                    marker = await reader.readexactly(4)
                except asyncio.IncompleteReadError:
                    break

                if marker == DONE_MARKER:
                    break
                elif marker == CANCEL_MARKER:
                    engine.cancel()
                    break
                elif marker != CHUNK_MARKER:
                    logger.warning("unexpected_marker", marker=marker)
                    break

                length_data = await reader.readexactly(4)
                chunk_length = struct.unpack("!I", length_data)[0]
                chunk = await reader.readexactly(chunk_length)

                written = await engine.write_chunk(output_path, chunk, offset)
                offset += written

                if self._on_progress:
                    await self._notify_callback(self._on_progress, engine.info)

            # Finalize
            if not engine.is_cancelled:
                received_checksum = engine.finalize_hash()

                # Read sender's checksum
                try:
                    cs_length_data = await reader.readexactly(4)
                    cs_length = struct.unpack("!I", cs_length_data)[0]
                    sender_checksum = (await reader.readexactly(cs_length)).decode("utf-8")

                    if sender_checksum == received_checksum:
                        info.status = TransferStatus.COMPLETED
                        logger.info("transfer_checksum_verified", transfer_id=transfer_id)
                    else:
                        info.status = TransferStatus.FAILED
                        info.error_message = "Checksum mismatch"
                        logger.error(
                            "checksum_mismatch",
                            transfer_id=transfer_id,
                            expected=sender_checksum,
                            received=received_checksum,
                        )
                except asyncio.IncompleteReadError:
                    info.status = TransferStatus.COMPLETED
                    logger.warning("no_checksum_received", transfer_id=transfer_id)

            if self._on_complete:
                await self._notify_callback(self._on_complete, info)

            self._active_engines.pop(transfer_id, None)

        except Exception as exc:
            logger.error("transfer_receive_error", error=str(exc), addr=addr)
        finally:
            writer.close()

    async def _notify_callback(self, callback, *args):
        try:
            result = callback(*args)
            if asyncio.iscoroutine(result):
                await result
        except Exception as exc:
            logger.error("callback_error", error=str(exc))


# Singleton
transfer_server = TransferServer()
