"""Transfer history API routes."""

from __future__ import annotations

import datetime

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

import structlog
from database.crud import (
    clear_transfer_history,
    export_history_csv,
    get_transfer_by_id,
    get_transfer_history,
)
from database.engine import get_session

logger = structlog.get_logger()

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
async def list_history(
    device_id: str | None = Query(None),
    status: str | None = Query(None),
    file_type: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
):
    """List transfer history with optional filters."""
    df = datetime.datetime.fromisoformat(date_from) if date_from else None
    dt = datetime.datetime.fromisoformat(date_to) if date_to else None

    records = await get_transfer_history(
        session,
        device_id=device_id,
        status=status,
        file_type=file_type,
        date_from=df,
        date_to=dt,
        limit=limit,
        offset=offset,
    )

    return {
        "history": [
            {
                "transfer_id": r.transfer_id,
                "file_name": r.file_name,
                "file_size": r.file_size,
                "file_type": r.file_type,
                "direction": r.direction,
                "device_id": r.device_id,
                "device_name": r.device_name,
                "status": r.status,
                "transferred_bytes": r.transferred_bytes,
                "average_speed": r.average_speed,
                "checksum": r.checksum,
                "encrypted": r.encrypted,
                "error_message": r.error_message,
                "file_path": r.file_path,
                "started_at": r.started_at.isoformat() if r.started_at else None,
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            }
            for r in records
        ],
        "limit": limit,
        "offset": offset,
    }


@router.get("/{transfer_id}")
async def get_history_item(
    transfer_id: str, session: AsyncSession = Depends(get_session)
):
    """Get a specific history record."""
    record = await get_transfer_by_id(session, transfer_id)
    if not record:
        return {"error": "Record not found"}
    return {
        "transfer_id": record.transfer_id,
        "file_name": record.file_name,
        "file_size": record.file_size,
        "file_type": record.file_type,
        "direction": record.direction,
        "device_id": record.device_id,
        "device_name": record.device_name,
        "status": record.status,
        "average_speed": record.average_speed,
        "file_path": record.file_path,
        "started_at": record.started_at.isoformat() if record.started_at else None,
        "completed_at": record.completed_at.isoformat() if record.completed_at else None,
    }


@router.get("/export/csv")
async def export_csv(session: AsyncSession = Depends(get_session)):
    """Export full transfer history as CSV."""
    csv_content = await export_history_csv(session)
    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=stealthdrop_history.csv"},
    )


@router.delete("")
async def clear_history(session: AsyncSession = Depends(get_session)):
    """Clear all transfer history."""
    count = await clear_transfer_history(session)
    logger.info("history_cleared", records_deleted=count)
    return {"success": True, "deleted": count}
