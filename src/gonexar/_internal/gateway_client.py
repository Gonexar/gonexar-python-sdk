from __future__ import annotations

import json

import httpx

from gonexar._internal.error_mapper import map_error
from gonexar._internal.response_parser import parse_response
from gonexar.error import NetworkError
from gonexar.request.analysis_request import AnalysisRequest
from gonexar.result.analysis_result import AnalysisResult

DEFAULT_BASE_URL = "https://api.gonexar.com/v1/"
HEADER_CLIENT_REQUEST_ID = "X-Client-Request-Id"
HEADER_REQUEST_ID = "X-Request-Id"
HEADER_RETRY_AFTER = "Retry-After"
_MAX_CLIENT_REQUEST_ID_LENGTH = 128


class GatewayClient:
    """The only HTTP call the SDK makes: ``POST {base_url}analysis`` on the Gonexar gateway.

    The client given here already carries the API key and the logging hooks.
    """

    def __init__(self, http_client: httpx.Client, base_url: str = DEFAULT_BASE_URL) -> None:
        self._http_client = http_client
        self._analysis_url = httpx.URL(base_url).join("analysis")

    def analyze(self, request: AnalysisRequest, client_request_id: str | None) -> AnalysisResult:
        headers = {"Content-Type": "application/json"}
        if client_request_id is not None:
            check_client_request_id(client_request_id)
            headers[HEADER_CLIENT_REQUEST_ID] = client_request_id
        content = json.dumps(request.to_json(), allow_nan=False).encode()

        try:
            response = self._http_client.post(self._analysis_url, content=content, headers=headers)
        except httpx.HTTPError as error:
            raise NetworkError(str(error) or type(error).__name__) from error

        if not response.is_success:
            raise map_error(
                response.status_code, response.content, response.headers.get(HEADER_RETRY_AFTER)
            )
        return parse_response(
            response.content,
            request_id=response.headers.get(HEADER_REQUEST_ID),
            client_request_id=response.headers.get(HEADER_CLIENT_REQUEST_ID, client_request_id),
        )

    def close(self) -> None:
        self._http_client.close()


def check_client_request_id(value: str) -> None:
    """The gateway accepts up to 128 printable ASCII characters; anything else is refused here."""
    if not 1 <= len(value) <= _MAX_CLIENT_REQUEST_ID_LENGTH:
        raise ValueError(
            f"{HEADER_CLIENT_REQUEST_ID} must have 1 to {_MAX_CLIENT_REQUEST_ID_LENGTH} characters."
        )
    if not all("!" <= char <= "~" for char in value):
        raise ValueError(
            f"{HEADER_CLIENT_REQUEST_ID} must contain printable ASCII characters only."
        )
