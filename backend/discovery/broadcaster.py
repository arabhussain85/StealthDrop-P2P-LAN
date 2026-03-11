"""UDP broadcast discovery engine for zero-config LAN device detection."""

from __future__ import annotations

import asyncio
import json
import platform
import socket
import time
from typing import Callable

import structlog

from config import settings
from discovery.models import DeviceInfo, DeviceStatus, DiscoveryMessage

logger = structlog.get_logger()

BROADCAST_INTERVAL = 2.0  # seconds
DEVICE_TIMEOUT = 6.0  # seconds (3 missed heartbeats)


class DiscoveryProtocol(asyncio.DatagramProtocol):
    """Async UDP protocol for sending/receiving discovery broadcasts."""

    def __init__(self, broadcaster: "DiscoveryBroadcaster") -> None:
        self.broadcaster = broadcaster
        self.transport: asyncio.DatagramTransport | None = None

    def connection_made(self, transport: asyncio.DatagramTransport) -> None:
        self.transport = transport

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        try:
            payload = json.loads(data.decode("utf-8"))
            message = DiscoveryMessage(**payload)

            # Ignore our own broadcasts
            if message.device_id == settings.device_id:
                return

            self.broadcaster.handle_discovery(message, addr[0])
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("invalid_discovery_packet", addr=addr, error=str(exc))

    def error_received(self, exc: Exception) -> None:
        logger.error("discovery_protocol_error", error=str(exc))


class DiscoveryBroadcaster:
    """Manages UDP broadcast-based device discovery on the LAN."""

    def __init__(self) -> None:
        self.devices: dict[str, DeviceInfo] = {}
        self._last_seen: dict[str, float] = {}
        self._transport: asyncio.DatagramTransport | None = None
        self._protocol: DiscoveryProtocol | None = None
        self._broadcast_task: asyncio.Task | None = None
        self._cleanup_task: asyncio.Task | None = None
        self._on_device_change: Callable | None = None
        self._running = False

    def set_on_device_change(self, callback: Callable) -> None:
        """Set callback for device state changes: callback(event_type, device)."""
        self._on_device_change = callback

    async def start(self) -> None:
        """Start the discovery broadcaster and listener."""
        if self._running:
            return

        self._running = True
        loop = asyncio.get_event_loop()

        # Create UDP socket with broadcast enabled
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            sock.bind(("", settings.discovery_port))
        except OSError:
            logger.warning("discovery_port_in_use", port=settings.discovery_port)
            sock.bind(("", 0))

        sock.setblocking(False)

        self._transport, self._protocol = await loop.create_datagram_endpoint(
            lambda: DiscoveryProtocol(self),
            sock=sock,
        )

        self._broadcast_task = asyncio.create_task(self._broadcast_loop())
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

        logger.info("discovery_started", port=settings.discovery_port)

    async def stop(self) -> None:
        """Stop the discovery broadcaster."""
        self._running = False

        if self._broadcast_task:
            self._broadcast_task.cancel()
            try:
                await self._broadcast_task
            except asyncio.CancelledError:
                pass

        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

        if self._transport:
            self._transport.close()

        logger.info("discovery_stopped")

    async def _broadcast_loop(self) -> None:
        """Broadcast our presence every BROADCAST_INTERVAL seconds."""
        message = DiscoveryMessage(
            device_id=settings.device_id,
            device_name=settings.device_name,
            os_type=platform.system(),
            transfer_port=settings.transfer_port,
        )
        payload = json.dumps(message.model_dump()).encode("utf-8")

        while self._running:
            try:
                if self._transport:
                    self._transport.sendto(
                        payload, ("255.255.255.255", settings.discovery_port)
                    )
            except OSError as exc:
                logger.warning("broadcast_send_error", error=str(exc))

            await asyncio.sleep(BROADCAST_INTERVAL)

    async def _cleanup_loop(self) -> None:
        """Remove devices that haven't been seen in DEVICE_TIMEOUT seconds."""
        while self._running:
            await asyncio.sleep(1.0)
            now = time.time()
            stale_ids = [
                device_id
                for device_id, last_seen in self._last_seen.items()
                if now - last_seen > DEVICE_TIMEOUT
            ]
            for device_id in stale_ids:
                if device_id in self.devices:
                    device = self.devices[device_id]
                    device.status = DeviceStatus.OFFLINE
                    logger.info("device_offline", device_name=device.device_name)
                    if self._on_device_change:
                        await self._notify_change("device_offline", device)
                    del self.devices[device_id]
                    del self._last_seen[device_id]

    def handle_discovery(self, message: DiscoveryMessage, ip: str) -> None:
        """Handle a received discovery message."""
        device_id = message.device_id
        self._last_seen[device_id] = time.time()

        is_new = device_id not in self.devices
        existing = self.devices.get(device_id)

        device = DeviceInfo(
            device_id=device_id,
            device_name=message.device_name,
            os_type=message.os_type,
            ip_address=ip,
            port=message.transfer_port,
            status=DeviceStatus.ONLINE,
            is_trusted=existing.is_trusted if existing else False,
            is_blocked=existing.is_blocked if existing else False,
            nickname=existing.nickname if existing else None,
        )

        self.devices[device_id] = device

        if is_new:
            logger.info("device_discovered", device_name=device.device_name, ip=ip)
            if self._on_device_change:
                asyncio.ensure_future(self._notify_change("device_online", device))

    async def _notify_change(self, event: str, device: DeviceInfo) -> None:
        """Notify the callback about device changes."""
        if self._on_device_change:
            try:
                result = self._on_device_change(event, device)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as exc:
                logger.error("device_change_callback_error", error=str(exc))

    def get_devices(self) -> list[DeviceInfo]:
        """Get list of all discovered devices."""
        return list(self.devices.values())

    def get_device(self, device_id: str) -> DeviceInfo | None:
        """Get a specific device by ID."""
        return self.devices.get(device_id)

    def update_device(self, device_id: str, **kwargs) -> DeviceInfo | None:
        """Update device properties (nickname, trusted, blocked)."""
        device = self.devices.get(device_id)
        if device:
            for key, value in kwargs.items():
                if hasattr(device, key):
                    setattr(device, key, value)
            if self._on_device_change:
                asyncio.ensure_future(self._notify_change("device_updated", device))
        return device


# Singleton instance
discovery = DiscoveryBroadcaster()
