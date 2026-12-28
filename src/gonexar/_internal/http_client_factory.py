from __future__ import annotations

import httpx

from gonexar._auth.api_key import auth_headers
from gonexar._auth.http_logging import event_hooks
from gonexar._internal.version import __version__
from gonexar.config import GonexarConfig


def create_http_client(
    config: GonexarConfig, transport: httpx.BaseTransport | None = None
) -> httpx.Client:
    # Redirects stay off (the httpx default), so the API key never follows one to another host.
    return httpx.Client(
        headers={"User-Agent": f"gonexar-python-sdk/{__version__}", **auth_headers(config.api_key)},
        timeout=config.timeout_seconds,
        event_hooks=event_hooks(config.http_log_level),
        transport=transport,
    )
