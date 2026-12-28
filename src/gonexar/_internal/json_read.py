"""Lenient readers: a missing or mistyped optional field reads as None, never as an exception."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any


def opt_str(source: Mapping[str, Any], key: str) -> str | None:
    value = source.get(key)
    return value if isinstance(value, str) else None


def opt_int(source: Mapping[str, Any], key: str) -> int | None:
    value = source.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def opt_float(source: Mapping[str, Any], key: str) -> float | None:
    value = source.get(key)
    if not isinstance(value, int | float) or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except OverflowError:  # JSON integers have no size limit
        return None
    return number if math.isfinite(number) else None


def opt_bool(source: Mapping[str, Any], key: str) -> bool | None:
    value = source.get(key)
    return value if isinstance(value, bool) else None


def opt_object(source: Mapping[str, Any], key: str) -> Mapping[str, Any] | None:
    value = source.get(key)
    return value if isinstance(value, dict) else None


def str_map(source: Mapping[str, Any], key: str) -> dict[str, str]:
    values = opt_object(source, key) or {}
    return {name: value for name, value in values.items() if isinstance(value, str)}
