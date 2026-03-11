"""CRUD operations for StealthDrop database."""

from __future__ import annotations

import csv
import datetime
import io
from typing import Sequence

from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import AppSettings, DeviceRecord, TransferRecord


# ─── Transfer History ────────────────────────────────────────────────────────


async def create_transfer_record(
    session: AsyncSession, **kwargs
) -> TransferRecord:
    record = TransferRecord(**kwargs)
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return record


async def update_transfer_record(
    session: AsyncSession, transfer_id: str, **kwargs
) -> TransferRecord | None:
    stmt = select(TransferRecord).where(TransferRecord.transfer_id == transfer_id)
    result = await session.execute(stmt)
    record = result.scalar_one_or_none()
    if record:
        for key, value in kwargs.items():
            setattr(record, key, value)
        await session.commit()
        await session.refresh(record)
    return record


async def get_transfer_history(
    session: AsyncSession,
    device_id: str | None = None,
    status: str | None = None,
    file_type: str | None = None,
    date_from: datetime.datetime | None = None,
    date_to: datetime.datetime | None = None,
    limit: int = 100,
    offset: int = 0,
) -> Sequence[TransferRecord]:
    stmt = select(TransferRecord).order_by(desc(TransferRecord.started_at))

    if device_id:
        stmt = stmt.where(TransferRecord.device_id == device_id)
    if status:
        stmt = stmt.where(TransferRecord.status == status)
    if file_type:
        stmt = stmt.where(TransferRecord.file_type == file_type)
    if date_from:
        stmt = stmt.where(TransferRecord.started_at >= date_from)
    if date_to:
        stmt = stmt.where(TransferRecord.started_at <= date_to)

    stmt = stmt.limit(limit).offset(offset)
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_transfer_by_id(
    session: AsyncSession, transfer_id: str
) -> TransferRecord | None:
    stmt = select(TransferRecord).where(TransferRecord.transfer_id == transfer_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def clear_transfer_history(session: AsyncSession) -> int:
    stmt = delete(TransferRecord)
    result = await session.execute(stmt)
    await session.commit()
    return result.rowcount


async def export_history_csv(session: AsyncSession) -> str:
    records = await get_transfer_history(session, limit=10000)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Transfer ID", "File Name", "File Size", "File Type", "Direction",
        "Device Name", "Status", "Speed (MB/s)", "Encrypted", "Started At",
        "Completed At", "Error",
    ])
    for r in records:
        writer.writerow([
            r.transfer_id, r.file_name, r.file_size, r.file_type, r.direction,
            r.device_name, r.status, round(r.average_speed / 1_048_576, 2),
            r.encrypted, r.started_at.isoformat() if r.started_at else "",
            r.completed_at.isoformat() if r.completed_at else "", r.error_message or "",
        ])
    return output.getvalue()


# ─── Device Records ──────────────────────────────────────────────────────────


async def get_or_create_device(
    session: AsyncSession, device_id: str, **kwargs
) -> DeviceRecord:
    stmt = select(DeviceRecord).where(DeviceRecord.device_id == device_id)
    result = await session.execute(stmt)
    device = result.scalar_one_or_none()
    if not device:
        device = DeviceRecord(device_id=device_id, **kwargs)
        session.add(device)
        await session.commit()
        await session.refresh(device)
    return device


async def update_device_record(
    session: AsyncSession, device_id: str, **kwargs
) -> DeviceRecord | None:
    stmt = select(DeviceRecord).where(DeviceRecord.device_id == device_id)
    result = await session.execute(stmt)
    device = result.scalar_one_or_none()
    if device:
        for key, value in kwargs.items():
            setattr(device, key, value)
        await session.commit()
        await session.refresh(device)
    return device


async def get_all_devices(session: AsyncSession) -> Sequence[DeviceRecord]:
    stmt = select(DeviceRecord).order_by(DeviceRecord.last_seen.desc())
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_blocked_device_ids(session: AsyncSession) -> set[str]:
    stmt = select(DeviceRecord.device_id).where(DeviceRecord.is_blocked == True)
    result = await session.execute(stmt)
    return set(result.scalars().all())


async def get_trusted_device_ids(session: AsyncSession) -> set[str]:
    stmt = select(DeviceRecord.device_id).where(DeviceRecord.is_trusted == True)
    result = await session.execute(stmt)
    return set(result.scalars().all())


# ─── App Settings ────────────────────────────────────────────────────────────


async def get_setting(session: AsyncSession, key: str) -> str | None:
    stmt = select(AppSettings).where(AppSettings.key == key)
    result = await session.execute(stmt)
    s = result.scalar_one_or_none()
    return s.value if s else None


async def set_setting(session: AsyncSession, key: str, value: str) -> None:
    stmt = select(AppSettings).where(AppSettings.key == key)
    result = await session.execute(stmt)
    s = result.scalar_one_or_none()
    if s:
        s.value = value
    else:
        session.add(AppSettings(key=key, value=value))
    await session.commit()


async def get_all_settings(session: AsyncSession) -> dict[str, str]:
    stmt = select(AppSettings)
    result = await session.execute(stmt)
    return {s.key: s.value for s in result.scalars().all()}
