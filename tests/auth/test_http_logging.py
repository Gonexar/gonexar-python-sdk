from __future__ import annotations

import httpx
import pytest

from gonexar import AnalysisRequest, Gonexar, GonexarConfig, HttpLogLevel, Operations
from tests.car_fixtures import PROPERTY, car_response


def logged(caplog: pytest.LogCaptureFixture, level: HttpLogLevel) -> str:
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=car_response()))
    config = GonexarConfig(api_key="secret-key", http_log_level=level)
    Gonexar._initialize_for_test(config, transport=transport)
    with caplog.at_level("DEBUG"):
        Gonexar.analyze(AnalysisRequest(Operations.car_regulatory_assessment(PROPERTY)))
    assert "secret-key" not in caplog.text
    return "\n".join(r.getMessage() for r in caplog.records if r.name == "gonexar.http")


def test_none_logs_nothing(caplog: pytest.LogCaptureFixture) -> None:
    assert logged(caplog, HttpLogLevel.NONE) == ""


def test_basic_logs_only_the_lines(caplog: pytest.LogCaptureFixture) -> None:
    assert logged(caplog, HttpLogLevel.BASIC).splitlines() == [
        "--> POST https://api.gonexar.com/v1/analysis",
        "<-- 200 https://api.gonexar.com/v1/analysis",
    ]


def test_headers_redacts_the_key_and_leaves_bodies_out(caplog: pytest.LogCaptureFixture) -> None:
    text = logged(caplog, HttpLogLevel.HEADERS)
    assert "x-api-key: ██" in text
    assert "POLYGON" not in text


def test_body_logs_both_bodies(caplog: pytest.LogCaptureFixture) -> None:
    text = logged(caplog, HttpLogLevel.BODY)
    assert "x-api-key: ██" in text
    assert "POLYGON" in text
    assert '"matches"' in text
