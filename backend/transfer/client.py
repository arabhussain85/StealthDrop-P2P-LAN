"""TCP client for sending file transfers to peers."""

from __future__ import annotations

import asyncio
import json
import os
import struct
import uuid

import structlog

from config import settings
from security.encryption import ChunkEncryptor
from transfer.engine import TransferEngine
from transfer.models import TransferDirection, TransferInfo, TransferStatus

logger = structlog.get_logger()

METADATA_MARKER = b"META"
CHUNK_MARKER = b"DATA"
DONE_MARKER = b"DONE"
CANCEL_MARKER = b"CNCL"


class TransferClient:
    """Sends files to a peer via TCP."""

    def __init__(self) -> None:
        self._active_engines: dict[str, TransferEngine] = {}

    def get_engine(self, transfer_id: str) -> TransferEngine | None:
        return self._active_engines.get(transfer_id)

    async def send_file(
        self,
        file_path: str,
        target_ip: str,
        target_port: int,
        device_id: str,
        device_name: str,
        encrypted: bool = False,
        on_progress: callable = None,
        on_complete: callable = None,
    ) -> TransferInfo:
        """Send a file to a remote peer."""
        transfer_id = str(uuid.uuid4())
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        file_ext = os.path.splitext(file_name)[1].lstrip(".")

        info = TransferInfo(
            transfer_id=transfer_id,
            file_name=file_name,
            file_size=file_size,
            file_type=file_ext or "unknown",
            file_path=file_path,
            direction=TransferDirection.SEND,
            device_id=device_id,
            device_name=device_name,
            status=TransferStatus.CONNECTING,
            encrypted=encrypted,
        )

        engine = TransferEngine(info)
        encryption_key = None
        if encrypted:
            key = ChunkEncryptor.generate_key()
            engine.set_encryption(key)
            encryption_key = key.hex()

        self._active_engines[transfer_id] = engine

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(target_ip, target_port), timeout=10
            )

            # Send metadata
            metadata = {
                "transfer_id": transfer_id,
                "file_name": file_name,
                "file_size": file_size,
                "file_type": file_ext or "unknown",
                "sender_id": settings.device_id,
                "sender_name": settings.device_name,
                "encrypted": encrypted,
                "encryption_key": encryption_key,
            }
            metadata_bytes = json.dumps(metadata).encode("utf-8")
            writer.write(METADATA_MARKER)
            writer.write(struct.pack("!I", len(metadata_bytes)))
            writer.write(metadata_bytes)
            await writer.drain()

            # Wait for acceptance
            info.status = TransferStatus.WAITING_ACCEPTANCE
            response_length_data = await asyncio.wait_for(
                reader.readexactly(4), timeout=120
            )
            response_length = struct.unpack("!I", response_length_data)[0]
            response_data = await reader.readexactly(response_length)
            response = json.loads(response_data.decode("utf-8"))

            if not response.get("accepted", False):
                info.status = TransferStatus.CANCELLED
                info.error_message = "Transfer rejected by receiver"
                logger.info("transfer_rejected", transfer_id=transfer_id)
                if on_complete:
                    await self._notify(on_complete, info)
                writer.close()
                self._active_engines.pop(transfer_id, None)
                return info

            # Send file chunks
            async for chunk in engine.read_file_chunks(file_path):
                if engine.is_cancelled:
                    writer.write(CANCEL_MARKER)
                    await writer.drain()
                    break

                writer.write(CHUNK_MARKER)
                writer.write(struct.pack("!I", len(chunk)))
                writer.write(chunk)
                await writer.drain()

                if on_progress:
                    await self._notify(on_progress, engine.info)

            if not engine.is_cancelled:
                # Send done marker
                writer.write(DONE_MARKER)
                await writer.drain()

                # Send checksum
                checksum = engine.info.checksum or engine.finalize_hash()
                checksum_bytes = checksum.encode("utf-8")
                writer.write(struct.pack("!I", len(checksum_bytes)))
                writer.write(checksum_bytes)
                await writer.drain()

                info.status = TransferStatus.COMPLETED
                logger.info(
                    "transfer_sent",
                    transfer_id=transfer_id,
                    file=file_name,
                    checksum=checksum,
                )

            if on_complete:
                await self._notify(on_complete, info)

            writer.close()

        except asyncio.TimeoutError:
            info.status = TransferStatus.FAILED
            info.error_message = "Connection timed out"
            logger.error("transfer_timeout", transfer_id=transfer_id)
            if on_complete:
                await self._notify(on_complete, info)

        except ConnectionRefusedError:
            info.status = TransferStatus.FAILED
            info.error_message = "Connection refused by peer"
            logger.error("transfer_connection_refused", transfer_id=transfer_id)
            if on_complete:
                await self._notify(on_complete, info)

        except Exception as exc:
            info.status = TransferStatus.FAILED
            info.error_message = str(exc)
            logger.error("transfer_send_error", transfer_id=transfer_id, error=str(exc))
            if on_complete:
                await self._notify(on_complete, info)

        finally:
            self._active_engines.pop(transfer_id, None)

        return info

    async def _notify(self, callback, *args):
        try:
            result = callback(*args)
            if asyncio.iscoroutine(result):
                await result
        except Exception as exc:
            logger.error("callback_error", error=str(exc))


# Singleton
transfer_client = TransferClient()
