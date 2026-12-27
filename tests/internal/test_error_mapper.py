from __future__ import annotations

import json

import pytest

from gonexar import (
    GonexarError,
    InvalidApiKeyError,
    InvalidRequestError,
    PlanRestrictionError,
    RateLimitedError,
    ServerError,
)
from gonexar._internal.error_mapper import map_error


@pytest.mark.parametrize(
    ("status", "envelope", "expected", "code"),
    [
        (401, {"code": "KEY-004", "message": "m"}, InvalidApiKeyError, "KEY-004"),
        (403, {"code": "KEY-002", "message": "m"}, InvalidApiKeyError, "KEY-002"),
        (401, {}, InvalidApiKeyError, None),
        (403, {"code": "BUS-102", "message": "m"}, PlanRestrictionError, "BUS-102"),
        (403, {"error": "PLAN_NOT_ACTIVE"}, PlanRestrictionError, "PLAN_NOT_ACTIVE"),
        (429, {"error": "MONTHLY_LIMIT"}, PlanRestrictionError, "MONTHLY_LIMIT"),
        (429, {}, RateLimitedError, None),
        (400, {"error": "INVALID_GEOMETRY"}, InvalidRequestError, "INVALID_GEOMETRY"),
        (404, {}, InvalidRequestError, None),
        (500, {"error": "INTERNAL"}, ServerError, "INTERNAL"),
        (503, {}, ServerError, None),
    ],
)
def test_maps_both_envelopes(
    status: int, envelope: dict[str, str], expected: type[GonexarError], code: str | None
) -> None:
    error = map_error(status, json.dumps(envelope).encode())
    assert type(error) is expected
    assert error.error_code == code
    assert error.http_status == status


@pytest.mark.parametrize("body", [b"", b"<html>", b"[]", b"\xff\xfe"])
def test_unreadable_body_still_maps_by_status(body: bytes) -> None:
    error = map_error(502, body)
    assert type(error) is ServerError
    assert str(error) == "HTTP 502"


def test_invalid_request_lists_the_fields() -> None:
    body = {"error": "INVALID_INPUT", "message": "Bad input", "fields": ["geometry", 1]}
    error = map_error(400, json.dumps(body).encode())
    assert isinstance(error, InvalidRequestError)
    assert error.message == str(error) == "Bad input"
    assert error.fields == ("geometry",)


@pytest.mark.parametrize(
    ("header", "seconds"),
    [
        ("30", 30),
        (" 0 ", 0),
        (None, None),
        ("-1", None),
        ("1.5", None),
        ("²", None),
        ("Wed, 21 Oct 2026 07:28:00 GMT", None),
    ],
)
def test_retry_after_reads_only_whole_seconds(header: str | None, seconds: int | None) -> None:
    error = map_error(429, b"", header)
    assert isinstance(error, RateLimitedError)
    assert error.retry_after_seconds == seconds
