"""Utility to auto-zip folders before transfer."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import structlog

logger = structlog.get_logger()


def prepare_path_for_transfer(path: str) -> tuple[str, bool]:
    """
    Prepare a path for transfer.
    If it's a directory, zip it and return the zip path + True.
    If it's a file, return it as-is + False.
    Returns (file_path, was_zipped).
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Path not found: {path}")

    if p.is_dir():
        logger.info("zipping_folder", folder=path)
        tmp_dir = tempfile.mkdtemp()
        zip_base = os.path.join(tmp_dir, p.name)
        zip_path = shutil.make_archive(zip_base, "zip", str(p.parent), p.name)
        logger.info("folder_zipped", zip_path=zip_path, original=path)
        return zip_path, True

    return path, False


def cleanup_temp_zip(zip_path: str) -> None:
    """Remove temporary zip file after transfer."""
    try:
        if os.path.exists(zip_path):
            os.remove(zip_path)
            parent = os.path.dirname(zip_path)
            if os.path.isdir(parent) and not os.listdir(parent):
                os.rmdir(parent)
            logger.info("temp_zip_cleaned", path=zip_path)
    except OSError as exc:
        logger.warning("cleanup_temp_zip_error", error=str(exc))
