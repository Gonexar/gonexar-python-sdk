from __future__ import annotations

from dataclasses import dataclass
from threading import Lock

import httpx

from gonexar._internal.gateway_client import DEFAULT_BASE_URL, GatewayClient
from gonexar._internal.http_client_factory import create_http_client
from gonexar.config import GonexarConfig
from gonexar.request.analysis_request import AnalysisRequest
from gonexar.result.analysis_result import AnalysisResult


@dataclass(frozen=True)
class _State:
    config: GonexarConfig
    gateway: GatewayClient


class _Gonexar:
    """Entry point of the Gonexar SDK, used through the single :data:`Gonexar` object.

    Call :meth:`initialize` once, when the application starts, then use :meth:`analyze`. The
    SDK talks only to the Gonexar API and never decides what to ask: the client builds every
    :class:`~gonexar.request.AnalysisRequest`. All methods can be called from any thread.
    """

    def __init__(self) -> None:
        self._state: _State | None = None
        self._lock = Lock()

    @property
    def is_initialized(self) -> bool:
        """Whether :meth:`initialize` has been called."""
        return self._state is not None

    @property
    def config(self) -> GonexarConfig:
        """The configuration given to :meth:`initialize`."""
        return self._require_state().config

    def initialize(self, config: GonexarConfig) -> None:
        """Initialize the SDK.

        Nothing is sent to the API here: an invalid API key surfaces as
        :class:`~gonexar.error.InvalidApiKeyError` on the first request. Calling it again
        replaces the configuration for the calls made after it.
        """
        self._install(config)

    def analyze(
        self, request: AnalysisRequest, client_request_id: str | None = None
    ) -> AnalysisResult:
        """Run ``request`` once on the API and return its raw result.

        Read the result with :meth:`OperationResult.interpret
        <gonexar.result.OperationResult.interpret>`. The call blocks the current thread; in
        asyncio code, run it with ``asyncio.to_thread``.

        :param client_request_id: Sent as ``X-Client-Request-Id`` to correlate this call in the
            client's logs and usage reports: 1 to 128 printable ASCII characters, no spaces.
        :raises GonexarError: on any failure: rejected key, plan restriction, invalid request,
            rate limit, server or network failure, or an answer the SDK cannot read.
        :raises ValueError: if ``client_request_id`` is not accepted by the API.
        :raises RuntimeError: if :meth:`initialize` was not called.
        """
        return self._require_state().gateway.analyze(request, client_request_id)

    def _initialize_for_test(
        self,
        config: GonexarConfig,
        base_url: str = DEFAULT_BASE_URL,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Test hook: points the SDK at another server or a mock transport."""
        self._install(config, base_url, transport)

    def _reset(self) -> None:
        """Test hook: closes the connections and forgets the configuration."""
        with self._lock:
            state, self._state = self._state, None
        if state is not None:
            state.gateway.close()

    def _install(
        self,
        config: GonexarConfig,
        base_url: str = DEFAULT_BASE_URL,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        gateway = GatewayClient(create_http_client(config, transport), base_url)
        # The previous client is not closed: another thread may be in the middle of a call.
        with self._lock:
            self._state = _State(config, gateway)

    def _require_state(self) -> _State:
        state = self._state
        if state is None:
            raise RuntimeError("Gonexar not initialized. Call Gonexar.initialize() first.")
        return state


Gonexar = _Gonexar()
"""The SDK's single entry point."""
