"""Pydantic models for transfer state and events."""

from __future__ import annotations

import datetime
from enum import Enum

from pydantic import BaseModel, Field


class TransferStatus(str, Enum):
    QUEUED = "queued"
    WAITING_ACCEPTANCE = "waiting_acceptance"
    CONNECTING = "connecting"
    TRANSFERRING = "transferring"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TransferDirection(str, Enum):
    SEND = "sent"
    RECEIVE = "received"


class TransferInfo(BaseModel):
    """Full state of a transfer."""
    transfer_id: str
    file_name: str
    file_size: int
    file_type: str = "unknown"
    file_path: str | None = None
    direction: TransferDirection
    device_id: str
    device_name: str
    status: TransferStatus = TransferStatus.QUEUED
    transferred_bytes: int = 0
    speed: float = 0.0  # bytes/sec current speed
    average_speed: float = 0.0  # bytes/sec average
    eta_seconds: float = 0.0
    progress: float = 0.0  # 0.0 - 100.0
    checksum: str | None = None
    encrypted: bool = False
    error_message: str | None = None
    queue_position: int = 0
    started_at: datetime.datetime | None = None
    speed_history: list[float] = Field(default_factory=list)  # last 30 data points


class TransferRequest(BaseModel):
    """Request to initiate a file transfer."""
    file_path: str
    device_id: str
    encrypted: bool = False


class TransferAcceptReject(BaseModel):
    """Accept or reject an incoming transfer."""
    transfer_id: str
    accepted: bool


class IncomingTransferPrompt(BaseModel):
    """Prompt to the receiver about an incoming transfer."""
    transfer_id: str
    file_name: str
    file_size: int
    file_type: str
    sender_device_id: str
    sender_device_name: str
    encrypted: bool


class TransferProgress(BaseModel):
    """WebSocket event for transfer progress updates."""
    event: str = "transfer_progress"
    transfer_id: str
    transferred_bytes: int
    speed: float
    average_speed: float
    eta_seconds: float
    progress: float
    status: TransferStatus
    speed_history: list[float] = Field(default_factory=list)


class TransferComplete(BaseModel):
    """WebSocket event for transfer completion."""
    event: str = "transfer_complete"
    transfer_id: str
    file_name: str
    file_size: int
    direction: str
    device_name: str
    checksum: str | None = None
    average_speed: float = 0.0
    status: TransferStatus


class TransferQueueUpdate(BaseModel):
    """WebSocket event for queue reorder."""
    event: str = "queue_update"
    transfers: list[TransferInfo]
