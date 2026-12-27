"""The SDK from the entry point down to a real HTTP server on localhost."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Iterator
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx
import pytest

from gonexar import (
    AnalysisRequest,
    Gonexar,
    GonexarConfig,
    InterpretationError,
    Interpreters,
    InvalidApiKeyError,
    NetworkError,
    OperationNames,
    Operations,
    RateLimitedError,
    __version__,
)
from tests.car_fixtures import CONSERVATION_UNIT, PROPERTY, PROPERTY_RINGS, car_response

REQUEST = AnalysisRequest(Operations.car_regulatory_assessment(PROPERTY))


class Server(ThreadingHTTPServer):
    """Answers every request with ``status``/``headers``/``body`` and records what arrived."""

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.status = 200
        self.headers: dict[str, str] = {}
        self.body: bytes = json.dumps(car_response(CONSERVATION_UNIT)).encode()
        self.delay = 0.0
        self.received: list[tuple[str, dict[str, str], Any]] = []

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}/v1/"


class _Handler(BaseHTTPRequestHandler):
    server: Server

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        headers = {name.lower(): value for name, value in self.headers.items()}
        self.server.received.append((self.path, headers, body))
        time.sleep(self.server.delay)
        with suppress(ConnectionError):  # the timeout test hangs up first
            self.send_response(self.server.status)
            for name, value in self.server.headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(self.server.body)))
            self.end_headers()
            self.wfile.write(self.server.body)

    def log_message(self, format: str, *args: Any) -> None:
        pass


@pytest.fixture
def server() -> Iterator[Server]:
    with Server() as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.01,))
        thread.start()
        yield server
        server.shutdown()
        thread.join()


def initialize(server: Server, api_key: str = "test-key", timeout: float = 5.0) -> None:
    config = GonexarConfig(api_key=api_key, timeout_seconds=timeout)
    Gonexar._initialize_for_test(config, server.base_url)


def test_using_the_sdk_before_initialize_fails() -> None:
    assert not Gonexar.is_initialized
    with pytest.raises(RuntimeError, match="not initialized"):
        Gonexar.analyze(REQUEST)
    with pytest.raises(RuntimeError, match="not initialized"):
        _ = Gonexar.config


def test_initialize_keeps_the_configuration_and_can_be_repeated() -> None:
    first, second = GonexarConfig(api_key="first"), GonexarConfig(api_key="second")
    Gonexar.initialize(first)
    assert Gonexar.is_initialized
    assert Gonexar.config is first
    Gonexar.initialize(second)
    assert Gonexar.config is second


def test_analyze_sends_the_documented_request(server: Server) -> None:
    initialize(server)
    Gonexar.analyze(REQUEST, client_request_id="car-42")

    [(path, headers, body)] = server.received
    assert path == "/v1/analysis"
    assert headers["x-api-key"] == "test-key"
    assert headers["x-client-request-id"] == "car-42"
    assert headers["content-type"] == "application/json"
    assert headers["user-agent"] == f"gonexar-python-sdk/{__version__}"
    assert body == {
        "operations": [
            {
                "name": "CAR_REGULATORY_ASSESSMENT",
                "input": {"geometry": f"POLYGON{PROPERTY_RINGS}"},
                "selection": {"resource": "MULTI_RESOURCE"},
            }
        ]
    }


def test_analyze_returns_a_result_the_interpreter_reads(server: Server) -> None:
    server.headers = {"X-Request-Id": "req-1", "X-Client-Request-Id": "car-42"}
    initialize(server)
    result = Gonexar.analyze(REQUEST, client_request_id="car-42")

    assert result.request_id == "req-1"
    assert result.client_request_id == "car-42"
    operation = result.result_of(OperationNames.CAR_REGULATORY_ASSESSMENT)
    assert operation is not None
    [match] = operation.interpret(Interpreters.CAR_REGULATORY_ASSESSMENT).matches
    unit = match.resource.as_conservation_unit()
    assert unit is not None
    assert unit.nome_uc == "APA DA ORLA MARÍTIMA"
    assert result.result_of("OTHER") is None


def test_client_request_id_is_kept_when_the_api_does_not_echo_it(server: Server) -> None:
    initialize(server)
    assert Gonexar.analyze(REQUEST, client_request_id="car-42").client_request_id == "car-42"
    assert Gonexar.analyze(REQUEST).client_request_id is None
    assert "x-client-request-id" not in server.received[1][1]


@pytest.mark.parametrize("client_request_id", ["", "a" * 129, "with space", "ação", "a\r\nb"])
def test_invalid_client_request_id_is_refused_before_any_request(
    server: Server, client_request_id: str
) -> None:
    initialize(server)
    with pytest.raises(ValueError, match="X-Client-Request-Id"):
        Gonexar.analyze(REQUEST, client_request_id=client_request_id)
    assert server.received == []


def test_rejected_key_surfaces_on_the_first_request(server: Server) -> None:
    server.status = 401
    server.body = b'{"code": "KEY-004", "message": "Invalid key"}'
    initialize(server)
    with pytest.raises(InvalidApiKeyError) as raised:
        Gonexar.analyze(REQUEST)
    assert raised.value.error_code == "KEY-004"


def test_retry_after_header_reaches_the_error(server: Server) -> None:
    server.status = 429
    server.headers = {"Retry-After": "7"}
    initialize(server)
    with pytest.raises(RateLimitedError) as raised:
        Gonexar.analyze(REQUEST)
    assert raised.value.retry_after_seconds == 7


def test_answer_that_is_not_json_is_an_interpretation_error(server: Server) -> None:
    server.body = b"<html>"
    initialize(server)
    with pytest.raises(InterpretationError):
        Gonexar.analyze(REQUEST)


def test_timeout_is_a_network_error(server: Server) -> None:
    server.delay = 0.5
    initialize(server, timeout=0.05)
    with pytest.raises(NetworkError) as raised:
        Gonexar.analyze(REQUEST)
    assert isinstance(raised.value.__cause__, httpx.TimeoutException)


def test_refused_connection_is_a_network_error() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    Gonexar._initialize_for_test(
        GonexarConfig(api_key="key"), transport=httpx.MockTransport(refuse)
    )
    with pytest.raises(NetworkError, match="refused"):
        Gonexar.analyze(REQUEST)


def test_default_address_is_the_gonexar_api() -> None:
    urls: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        urls.append(str(request.url))
        return httpx.Response(200, json=car_response())

    Gonexar._initialize_for_test(
        GonexarConfig(api_key="key"), transport=httpx.MockTransport(answer)
    )
    Gonexar.analyze(REQUEST)
    assert urls == ["https://api.gonexar.com/v1/analysis"]


def test_redirects_are_not_followed() -> None:
    hosts: list[str] = []

    def redirect(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(307, headers={"Location": "https://example.com/"})

    Gonexar._initialize_for_test(
        GonexarConfig(api_key="key"), transport=httpx.MockTransport(redirect)
    )
    with pytest.raises(Exception, match="HTTP 307"):
        Gonexar.analyze(REQUEST)
    assert hosts == ["api.gonexar.com"]
