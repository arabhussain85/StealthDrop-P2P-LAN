"""Pydantic models for device discovery."""

from __future__ import annotations

import platform
from enum import Enum

from pydantic import BaseModel, Field


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class DeviceInfo(BaseModel):
    """Represents a discovered device on the LAN."""
    device_id: str
    device_name: str
    os_type: str = Field(default_factory=lambda: platform.system())
    ip_address: str
    port: int = 55100
    status: DeviceStatus = DeviceStatus.ONLINE
    is_trusted: bool = False
    is_blocked: bool = False
    nickname: str | None = None

    @property
    def display_name(self) -> str:
        return self.nickname or self.device_name


class DiscoveryMessage(BaseModel):
    """UDP broadcast payload."""
    action: str = "announce"
    device_id: str
    device_name: str
    os_type: str
    transfer_port: int
    version: str = "1.0.0"


class DeviceUpdate(BaseModel):
    """WebSocket event for device state changes."""
    event: str  # "device_online", "device_offline", "device_updated"
    device: DeviceInfo
