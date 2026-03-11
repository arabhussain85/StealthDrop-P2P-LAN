"""Settings API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

import structlog
from config import settings
from database.crud import get_all_settings, set_setting
from database.engine import get_session

logger = structlog.get_logger()

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsUpdate(BaseModel):
    device_name: str | None = None
    download_dir: str | None = None
    auto_accept_trusted: bool | None = None
    encryption_enabled: bool | None = None
    max_concurrent_transfers: int | None = None
    chunk_size: int | None = None
    theme: str | None = None
    notifications_enabled: bool | None = None
    sound_enabled: bool | None = None


@router.get("")
async def get_settings(session: AsyncSession = Depends(get_session)):
    """Get all application settings."""
    db_settings = await get_all_settings(session)

    return {
        "device_id": settings.device_id,
        "device_name": db_settings.get("device_name", settings.device_name),
        "download_dir": db_settings.get("download_dir", settings.download_dir),
        "auto_accept_trusted": db_settings.get(
            "auto_accept_trusted", str(settings.auto_accept_trusted)
        ) == "True",
        "encryption_enabled": db_settings.get(
            "encryption_enabled", str(settings.encryption_enabled)
        ) == "True",
        "max_concurrent_transfers": int(
            db_settings.get(
                "max_concurrent_transfers", str(settings.max_concurrent_transfers)
            )
        ),
        "chunk_size": int(
            db_settings.get("chunk_size", str(settings.chunk_size))
        ),
        "theme": db_settings.get("theme", settings.theme),
        "notifications_enabled": db_settings.get(
            "notifications_enabled", str(settings.notifications_enabled)
        ) == "True",
        "sound_enabled": db_settings.get(
            "sound_enabled", str(settings.sound_enabled)
        ) == "True",
        "discovery_port": settings.discovery_port,
        "transfer_port": settings.transfer_port,
        "api_port": settings.api_port,
    }


@router.put("")
async def update_settings(
    body: SettingsUpdate, session: AsyncSession = Depends(get_session)
):
    """Update application settings."""
    updates = body.model_dump(exclude_none=True)
    for key, value in updates.items():
        await set_setting(session, key, str(value))
        # Also update in-memory settings
        if hasattr(settings, key):
            setattr(settings, key, value)

    logger.info("settings_updated", updates=list(updates.keys()))
    return {"success": True, "updated": list(updates.keys())}
