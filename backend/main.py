"""StealthDrop — FastAPI application entry point."""

from __future__ import annotations

import asyncio
import datetime
import platform
import socket
from contextlib import asynccontextmanager

import structlog
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from rate_limit import limiter

from api.devices import router as devices_router
from api.history import router as history_router
from api.settings import router as settings_router
from api.transfers import router as transfers_router
from api.websocket import router as ws_router, ws_manager
from config import settings
from database.engine import close_db, init_db, async_session
from database.crud import create_transfer_record, get_or_create_device
from discovery.broadcaster import discovery
from discovery.models import DeviceInfo
from logging_config import setup_logging
from transfer.manager import transfer_manager
from transfer.models import IncomingTransferPrompt, TransferInfo, TransferStatus
from transfer.server import transfer_server

setup_logging()
logger = structlog.get_logger()


def get_local_ip() -> str:
    """Get the local IP address of this machine."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


# ─── WebSocket event handlers ────────────────────────────────────────────────


async def on_device_change(event: str, device: DeviceInfo) -> None:
    """Broadcast device changes to all WebSocket clients."""
    async with async_session() as session:
        await get_or_create_device(
            session,
            device.device_id,
            device_name=device.device_name,
            os_type=device.os_type,
            last_seen_ip=device.ip_address,
        )

    await ws_manager.broadcast({
        "event": event,
        "device": device.model_dump(),
    })


async def on_transfer_progress(info: TransferInfo) -> None:
    """Broadcast transfer progress to all WebSocket clients."""
    transfer_manager.register_incoming(info)
    await ws_manager.broadcast({
        "event": "transfer_progress",
        "transfer": info.model_dump(),
    })


async def on_transfer_complete(info: TransferInfo) -> None:
    """Broadcast transfer completion and save to history."""
    await ws_manager.broadcast({
        "event": "transfer_complete",
        "transfer": info.model_dump(),
    })

    async with async_session() as session:
        await create_transfer_record(
            session,
            transfer_id=info.transfer_id,
            file_name=info.file_name,
            file_size=info.file_size,
            file_type=info.file_type,
            direction=info.direction.value if hasattr(info.direction, 'value') else info.direction,
            device_id=info.device_id,
            device_name=info.device_name,
            status=info.status.value if hasattr(info.status, 'value') else info.status,
            transferred_bytes=info.transferred_bytes,
            average_speed=info.average_speed,
            checksum=info.checksum,
            encrypted=info.encrypted,
            error_message=info.error_message,
            file_path=info.file_path,
            completed_at=datetime.datetime.now(),
        )


async def on_incoming_transfer(prompt: IncomingTransferPrompt) -> None:
    """Notify WebSocket clients about incoming transfer for accept/reject."""
    await ws_manager.broadcast({
        "event": "incoming_transfer",
        "prompt": prompt.model_dump(),
    })


# ─── Application lifespan ────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic."""
    logger.info(
        "stealthdrop_starting",
        device_name=settings.device_name,
        device_id=settings.device_id[:8] + "...",
        local_ip=get_local_ip(),
        os=platform.system(),
    )

    # Init database
    await init_db()
    logger.info("database_initialized")

    # Start discovery
    discovery.set_on_device_change(on_device_change)
    await discovery.start()

    # Start transfer server with port fallback
    port = settings.transfer_port
    for attempt in range(5):
        try:
            transfer_server.set_callbacks(
                on_incoming=on_incoming_transfer,
                on_progress=on_transfer_progress,
                on_complete=on_transfer_complete,
            )
            await transfer_server.start(port=port)
            if port != settings.transfer_port:
                logger.warning(
                    "transfer_port_fallback",
                    original=settings.transfer_port,
                    actual=port,
                )
                settings.transfer_port = port
            break
        except OSError:
            port += 1
            logger.warning("transfer_port_in_use", trying_port=port)
    else:
        logger.error("no_available_transfer_port")

    # Init transfer manager
    transfer_manager.set_callbacks(
        on_progress=on_transfer_progress,
        on_complete=on_transfer_complete,
        on_incoming=on_incoming_transfer,
    )
    transfer_manager.initialize()

    logger.info("stealthdrop_ready", api_port=settings.api_port)

    yield

    # Shutdown
    logger.info("stealthdrop_shutting_down")
    await discovery.stop()
    await transfer_server.stop()
    await close_db()
    logger.info("stealthdrop_stopped")


# ─── FastAPI app ──────────────────────────────────────────────────────────────


app = FastAPI(
    title="StealthDrop",
    description="Peer-to-Peer LAN File Transfer — Zero config, zero cloud, zero compromise.",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(devices_router)
app.include_router(transfers_router)
app.include_router(history_router)
app.include_router(settings_router)
app.include_router(ws_router)


@app.get("/api/health", tags=["health"])
async def health_check():
    """Health check and server info."""
    return {
        "app": "StealthDrop",
        "version": "1.0.0",
        "device_name": settings.device_name,
        "device_id": settings.device_id,
        "local_ip": get_local_ip(),
        "os": platform.system(),
        "discovery_port": settings.discovery_port,
        "transfer_port": settings.transfer_port,
        "active_connections": ws_manager.connection_count,
        "discovered_devices": len(discovery.get_devices()),
    }

# SPA Static Files Serving
import os
static_dir = os.path.join(os.path.dirname(__file__), "static")

@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    """Serve the React SPA and static assets."""
    if not os.path.exists(static_dir):
        return {"error": "Static UI not built. Run frontend build first."}
    
    # Check if the requested file exists in static dir
    file_path = os.path.join(static_dir, full_path)
    if full_path and os.path.isfile(file_path):
        return FileResponse(file_path)
    
    # Default to index.html for React Router
    return FileResponse(os.path.join(static_dir, "index.html"))


@app.get("/api/status", tags=["health"])
async def status():
    """Detailed status endpoint."""
    return {
        "online": True,
        "device_name": settings.device_name,
        "local_ip": get_local_ip(),
        "os": platform.system(),
        "discovered_devices": len(discovery.get_devices()),
        "active_transfers": len(transfer_manager.get_active_transfers()),
        "ws_connections": ws_manager.connection_count,
    }


# Find an available API port
def find_available_port(start_port: int, max_attempts: int = 10) -> int:
    port = start_port
    for _ in range(max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                port += 1
    return start_port

if __name__ == "__main__":
    api_port = find_available_port(settings.api_port)
    if api_port != settings.api_port:
        print(f"Port {settings.api_port} in use. Falling back to {api_port} for API.")
        settings.api_port = api_port

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.api_port,
        reload=False,
        log_level="info",
    )
