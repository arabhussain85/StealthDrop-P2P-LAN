"""StealthDrop configuration via Pydantic Settings."""

from __future__ import annotations

import os
import platform
import uuid
from pathlib import Path

from pydantic_settings import BaseSettings


def _default_download_dir() -> str:
    return str(Path.home() / "Downloads" / "StealthDrop")


def _default_device_name() -> str:
    return f"{platform.node()}"


class Settings(BaseSettings):
    # Identity
    device_id: str = str(uuid.uuid4())
    device_name: str = _default_device_name()

    # Paths
    download_dir: str = _default_download_dir()
    database_url: str = "sqlite+aiosqlite:///./stealthdrop.db"

    # Network
    discovery_port: int = 55000
    transfer_port: int = 55100
    api_port: int = 8000

    # Transfer
    max_concurrent_transfers: int = 5
    chunk_size: int = 1_048_576  # 1 MB
    encryption_enabled: bool = False

    # UI
    theme: str = "dark"
    auto_accept_trusted: bool = False
    notifications_enabled: bool = True
    sound_enabled: bool = True

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# Ensure download directory exists
os.makedirs(settings.download_dir, exist_ok=True)
