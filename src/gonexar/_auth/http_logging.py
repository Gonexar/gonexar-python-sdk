"""Logs the SDK's HTTP traffic. The ``X-API-KEY`` header is always redacted."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import httpx

from gonexar._auth.api_key import HEADER_API_KEY
from gonexar.http_log_level import HttpLogLevel

logger = logging.getLogger("gonexar.http")


def event_hooks(level: HttpLogLevel) -> dict[str, list[Callable[..., Any]]]:
    if level is HttpLogLevel.NONE:
        return {}
    with_headers = level in (HttpLogLevel.HEADERS, HttpLogLevel.BODY)
    with_body = level is HttpLogLevel.BODY

    def on_request(request: httpx.Request) -> None:
        logger.info("--> %s %s", request.method, request.url)
        if with_headers:
            _log_headers(request.headers)
        if with_body:
            logger.info("%s", request.content.decode("utf-8", "replace"))

    def on_response(response: httpx.Response) -> None:
        logger.info("<-- %s %s", response.status_code, response.request.url)
        if with_headers:
            _log_headers(response.headers)
        if with_body:
            response.read()
            logger.info("%s", response.text)

    return {"request": [on_request], "response": [on_response]}


def _log_headers(headers: httpx.Headers) -> None:
    for name, value in headers.items():
        shown = "██" if name.lower() == HEADER_API_KEY.lower() else value
        logger.info("%s: %s", name, shown)
