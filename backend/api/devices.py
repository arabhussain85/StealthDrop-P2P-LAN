"""Device management API routes."""



from fastapi import APIRouter, Depends, HTTPException, Request
from rate_limit import limiter
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

import structlog
from database.crud import (
    get_all_devices,
    get_or_create_device,
    update_device_record,
)
from database.engine import get_session
from discovery.broadcaster import discovery

logger = structlog.get_logger()

router = APIRouter(prefix="/api/devices", tags=["devices"])


class NicknameUpdate(BaseModel):
    nickname: str


class DeviceBlockToggle(BaseModel):
    blocked: bool


class DeviceTrustToggle(BaseModel):
    trusted: bool


class PinUpdate(BaseModel):
    pin: str


@router.get("")
async def list_devices():
    """List all discovered devices on the LAN."""
    devices = discovery.get_devices()
    return {"devices": [d.model_dump() for d in devices]}


@router.get("/history")
async def list_known_devices(session: AsyncSession = Depends(get_session)):
    """List all previously seen devices from database."""
    devices = await get_all_devices(session)
    return {
        "devices": [
            {
                "device_id": d.device_id,
                "device_name": d.device_name,
                "nickname": d.nickname,
                "is_trusted": d.is_trusted,
                "is_blocked": d.is_blocked,
                "os_type": d.os_type,
                "last_seen_ip": d.last_seen_ip,
                "first_seen": d.first_seen.isoformat() if d.first_seen else None,
                "last_seen": d.last_seen.isoformat() if d.last_seen else None,
            }
            for d in devices
        ]
    }


@router.get("/{device_id}")
async def get_device(device_id: str):
    """Get a specific device by ID."""
    device = discovery.get_device(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device.model_dump()


@router.put("/{device_id}/nickname")
async def update_nickname(
    device_id: str,
    body: NicknameUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update a device's nickname."""
    device = discovery.update_device(device_id, nickname=body.nickname)
    if device:
        await get_or_create_device(
            session, device_id, device_name=device.device_name
        )
        await update_device_record(session, device_id, nickname=body.nickname)

    logger.info("device_nickname_updated", device_id=device_id, nickname=body.nickname)
    return {"success": True, "nickname": body.nickname}


@router.post("/{device_id}/block")
async def toggle_block(
    device_id: str,
    body: DeviceBlockToggle,
    session: AsyncSession = Depends(get_session),
):
    """Block or unblock a device."""
    discovery.update_device(device_id, is_blocked=body.blocked)
    await get_or_create_device(session, device_id, device_name=device_id)
    await update_device_record(session, device_id, is_blocked=body.blocked)
    logger.info("device_block_toggled", device_id=device_id, blocked=body.blocked)
    return {"success": True, "blocked": body.blocked}


@router.post("/{device_id}/trust")
async def toggle_trust(
    device_id: str,
    body: DeviceTrustToggle,
    session: AsyncSession = Depends(get_session),
):
    """Trust or untrust a device."""
    discovery.update_device(device_id, is_trusted=body.trusted)
    await get_or_create_device(session, device_id, device_name=device_id)
    await update_device_record(session, device_id, is_trusted=body.trusted)
    logger.info("device_trust_toggled", device_id=device_id, trusted=body.trusted)
    return {"success": True, "trusted": body.trusted}


from fastapi import Request

@router.post("/{device_id}/pin")
@limiter.limit("5/minute")
async def set_device_pin(
    request: Request,
    device_id: str,
    body: PinUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Set a PIN for device authentication."""
    from security.pin import hash_pin

    pin_hash = hash_pin(body.pin)
    await get_or_create_device(session, device_id, device_name=device_id)
    await update_device_record(session, device_id, pin_hash=pin_hash)
    logger.info("device_pin_set", device_id=device_id)
    return {"success": True}
