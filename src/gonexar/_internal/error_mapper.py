from __future__ import annotations

import json

from gonexar._internal.json_read import opt_str
from gonexar.error import (
    GonexarError,
    InvalidApiKeyError,
    InvalidRequestError,
    PlanRestrictionError,
    RateLimitedError,
    ServerError,
)


def map_error(http_status: int, body: bytes, retry_after: str | None = None) -> GonexarError:
    """Turn an error answer into a :class:`GonexarError`.

    The body may come in either envelope:

    - gateway: ``{code, message, timestamp}``, e.g. ``KEY-004``, ``BUS-102``;
    - API: ``{status, error, message, fields?}``, e.g. ``PLAN_NOT_ACTIVE``.

    An unreadable body still maps by status. ``retry_after`` is the answer's ``Retry-After``
    header, read only on a 429.
    """
    try:
        envelope = json.loads(body)
    except ValueError:
        envelope = None
    if not isinstance(envelope, dict):
        envelope = {}

    code = opt_str(envelope, "code") or opt_str(envelope, "error")
    message = opt_str(envelope, "message") or f"HTTP {http_status}"

    if code is not None and code.startswith("KEY-"):
        return InvalidApiKeyError(message, code, http_status)
    if code is not None and _is_plan_code(code):
        return PlanRestrictionError(message, code, http_status)
    if http_status == 401:
        return InvalidApiKeyError(message, code, http_status)
    if http_status == 429:
        return RateLimitedError(message, code, http_status, _retry_after_seconds(retry_after))
    if http_status >= 500:
        return ServerError(message, code, http_status)

    fields = envelope.get("fields")
    return InvalidRequestError(
        message,
        code,
        http_status,
        [field for field in fields if isinstance(field, str)] if isinstance(fields, list) else [],
    )


def _retry_after_seconds(header: str | None) -> int | None:
    """Only the delay-seconds form: an HTTP date would need the server's clock, so it is ignored."""
    value = (header or "").strip()
    return int(value) if value.isascii() and value.isdigit() and len(value) < 10 else None


def _is_plan_code(code: str) -> bool:
    return code.startswith("BUS-") or code == "PLAN_NOT_ACTIVE" or code.endswith("_LIMIT")
