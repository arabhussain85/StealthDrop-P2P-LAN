"""PIN-based device authentication."""

from __future__ import annotations

import hashlib
import secrets
import string


def generate_pin(length: int = 6) -> str:
    """Generate a random numeric PIN."""
    return "".join(secrets.choice(string.digits) for _ in range(length))


def hash_pin(pin: str) -> str:
    """Hash a PIN with SHA-256 for storage."""
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


def verify_pin(pin: str, pin_hash: str) -> bool:
    """Verify a PIN against its stored hash."""
    return hashlib.sha256(pin.encode("utf-8")).hexdigest() == pin_hash
