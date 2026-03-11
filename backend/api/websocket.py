"""WebSocket endpoint for real-time updates."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import structlog

logger = structlog.get_logger()

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """Manages WebSocket connections and broadcasts events."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.append(websocket)
        logger.info("ws_client_connected", total=len(self._connections))

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            if websocket in self._connections:
                self._connections.remove(websocket)
        logger.info("ws_client_disconnected", total=len(self._connections))

    async def broadcast(self, event: dict[str, Any]) -> None:
        """Broadcast an event to all connected clients."""
        message = json.dumps(event, default=str)
        async with self._lock:
            stale = []
            for ws in self._connections:
                try:
                    await ws.send_text(message)
                except Exception:
                    stale.append(ws)
            for ws in stale:
                self._connections.remove(ws)

    async def send_to(self, websocket: WebSocket, event: dict[str, Any]) -> None:
        """Send an event to a specific client."""
        try:
            await websocket.send_text(json.dumps(event, default=str))
        except Exception as exc:
            logger.warning("ws_send_error", error=str(exc))

    @property
    def connection_count(self) -> int:
        return len(self._connections)


# Singleton
ws_manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time events."""
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                event_type = message.get("event")

                if event_type == "ping":
                    await ws_manager.send_to(
                        websocket, {"event": "pong", "timestamp": message.get("timestamp")}
                    )
                elif event_type == "accept_transfer":
                    from transfer.server import transfer_server
                    transfer_server.respond_to_transfer(
                        message["transfer_id"], True
                    )
                elif event_type == "reject_transfer":
                    from transfer.server import transfer_server
                    transfer_server.respond_to_transfer(
                        message["transfer_id"], False
                    )

            except json.JSONDecodeError:
                await ws_manager.send_to(
                    websocket, {"event": "error", "message": "Invalid JSON"}
                )

    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception as exc:
        logger.error("ws_error", error=str(exc))
        await ws_manager.disconnect(websocket)
