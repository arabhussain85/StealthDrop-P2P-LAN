"""Transfer management API routes."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import structlog
from config import settings
from discovery.broadcaster import discovery
from transfer.folder_utils import cleanup_temp_zip, prepare_path_for_transfer
from transfer.manager import transfer_manager
from transfer.models import TransferStatus

logger = structlog.get_logger()

router = APIRouter(prefix="/api/transfers", tags=["transfers"])


class SendRequest(BaseModel):
    file_path: str
    device_id: str
    encrypted: bool = False


class MultiSendRequest(BaseModel):
    file_paths: list[str]
    device_id: str
    encrypted: bool = False


class AcceptRejectRequest(BaseModel):
    transfer_id: str
    accepted: bool


class ReorderRequest(BaseModel):
    transfer_ids: list[str]


@router.post("/send")
async def send_file(body: SendRequest):
    """Initiate a file transfer to a device."""
    device = discovery.get_device(body.device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found on LAN")

    if device.is_blocked:
        raise HTTPException(status_code=403, detail="Device is blocked")

    # Handle folders by auto-zipping
    try:
        file_path, was_zipped = prepare_path_for_transfer(body.file_path)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File or folder not found")

    task_id = await transfer_manager.enqueue_send(
        file_path=file_path,
        target_ip=device.ip_address,
        target_port=device.port,
        device_id=device.device_id,
        device_name=device.display_name,
        encrypted=body.encrypted,
    )

    logger.info(
        "transfer_enqueued",
        file=file_path,
        device=device.display_name,
        zipped=was_zipped,
    )

    return {
        "success": True,
        "task_id": task_id,
        "message": f"Transfer to {device.display_name} queued",
    }


@router.post("/send-multiple")
async def send_multiple_files(body: MultiSendRequest):
    """Send multiple files to a device."""
    device = discovery.get_device(body.device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found on LAN")

    if device.is_blocked:
        raise HTTPException(status_code=403, detail="Device is blocked")

    results = []
    for fp in body.file_paths:
        try:
            file_path, was_zipped = prepare_path_for_transfer(fp)
            task_id = await transfer_manager.enqueue_send(
                file_path=file_path,
                target_ip=device.ip_address,
                target_port=device.port,
                device_id=device.device_id,
                device_name=device.display_name,
                encrypted=body.encrypted,
            )
            results.append({"file": fp, "task_id": task_id, "success": True})
        except Exception as exc:
            results.append({"file": fp, "success": False, "error": str(exc)})

    return {"results": results}


@router.get("/active")
async def list_active_transfers():
    """List all active and queued transfers."""
    transfers = transfer_manager.get_active_transfers()
    return {"transfers": [t.model_dump() for t in transfers]}


@router.post("/{transfer_id}/pause")
async def pause_transfer(transfer_id: str):
    """Pause an active transfer."""
    success = transfer_manager.pause_transfer(transfer_id)
    if not success:
        raise HTTPException(status_code=404, detail="Transfer not found or cannot be paused")
    logger.info("transfer_paused_api", transfer_id=transfer_id)
    return {"success": True}


@router.post("/{transfer_id}/resume")
async def resume_transfer(transfer_id: str):
    """Resume a paused transfer."""
    success = transfer_manager.resume_transfer(transfer_id)
    if not success:
        raise HTTPException(status_code=404, detail="Transfer not found or not paused")
    logger.info("transfer_resumed_api", transfer_id=transfer_id)
    return {"success": True}


@router.post("/{transfer_id}/cancel")
async def cancel_transfer(transfer_id: str):
    """Cancel an active or queued transfer."""
    success = transfer_manager.cancel_transfer(transfer_id)
    if not success:
        raise HTTPException(status_code=404, detail="Transfer not found")
    logger.info("transfer_cancelled_api", transfer_id=transfer_id)
    return {"success": True}


@router.post("/accept")
async def accept_reject_transfer(body: AcceptRejectRequest):
    """Accept or reject an incoming transfer."""
    from transfer.server import transfer_server

    transfer_server.respond_to_transfer(body.transfer_id, body.accepted)
    action = "accepted" if body.accepted else "rejected"
    logger.info(f"transfer_{action}", transfer_id=body.transfer_id)
    return {"success": True, "action": action}


@router.post("/reorder")
async def reorder_transfers(body: ReorderRequest):
    """Reorder the transfer queue."""
    transfer_manager.reorder_queue(body.transfer_ids)
    return {"success": True}


@router.delete("/{transfer_id}")
async def remove_transfer(transfer_id: str):
    """Remove a completed/failed transfer from the active list."""
    transfer_manager.remove_completed(transfer_id)
    return {"success": True}
