from __future__ import annotations

from collections.abc import Iterable


class GonexarError(Exception):
    """Every failure the SDK reports.

    ``error_code`` is the API's own code when the failure came from it (``KEY-004``,
    ``BUS-102``, ``PLAN_NOT_ACTIVE``, ``INVALID_OPERATION_INPUT``...); ``http_status`` is the
    HTTP status of that answer.
    """

    def __init__(
        self, message: str, error_code: str | None = None, http_status: int | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.http_status = http_status


class InvalidApiKeyError(GonexarError):
    """The API rejected the API key (``KEY-*``, HTTP 401, or 403 on a revoked key)."""


class PlanRestrictionError(GonexarError):
    """The plan does not allow the request (``BUS-*``, ``PLAN_NOT_ACTIVE``, ``*_LIMIT``)."""


class InvalidRequestError(GonexarError):
    """The request was refused as malformed or invalid (other 4xx answers).

    ``fields`` lists the fields the API pointed out, when it did.
    """

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        http_status: int | None = None,
        fields: Iterable[str] = (),
    ) -> None:
        super().__init__(message, error_code, http_status)
        self.fields = tuple(fields)


class RateLimitedError(GonexarError):
    """The API's rate limit was hit (HTTP 429). Retrying later can succeed.

    ``retry_after_seconds`` is the wait the answer asked for in its ``Retry-After`` header,
    when it sent one in seconds.
    """

    def __init__(
        self,
        message: str,
        error_code: str | None = None,
        http_status: int | None = None,
        retry_after_seconds: int | None = None,
    ) -> None:
        super().__init__(message, error_code, http_status)
        self.retry_after_seconds = retry_after_seconds


class ServerError(GonexarError):
    """The API failed (HTTP 5xx)."""


class NetworkError(GonexarError):
    """No answer arrived: no connection, timeout, TLS failure."""


class InterpretationError(GonexarError):
    """An answer arrived but did not have the shape the SDK or an interpreter expected."""
