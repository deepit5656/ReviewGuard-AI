"""
Shared utility helpers used across the ReviewGuard-AI backend.
Kept small — only genuinely reusable, stateless functions live here.
"""
from __future__ import annotations

import re
import hashlib
from datetime import datetime, timezone
from typing import Any


def utcnow() -> datetime:
    """Return current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


def slugify(text: str) -> str:
    """Convert a string to a lowercase URL-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[\s_-]+", "-", text)


def truncate(text: str, max_len: int = 200) -> str:
    """Return text truncated to max_len characters with ellipsis."""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3].rstrip() + "..."


def sha256_hash(text: str) -> str:
    """Return a SHA-256 hex digest of the given text (for deduplication)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Divide without ZeroDivisionError."""
    return numerator / denominator if denominator else default


def clamp(value: float, min_val: float = 0.0, max_val: float = 100.0) -> float:
    """Clamp a value to [min_val, max_val]."""
    return max(min_val, min(max_val, value))


def flatten_dict(d: dict[str, Any], parent_key: str = "", sep: str = ".") -> dict[str, Any]:
    """Recursively flatten a nested dictionary."""
    items: list[tuple[str, Any]] = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)
