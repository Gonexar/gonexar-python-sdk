from enum import Enum


class HttpLogLevel(Enum):
    """How much of the SDK's HTTP traffic is written to the ``gonexar.http`` logger.

    The ``X-API-KEY`` header is always redacted, whatever the level. Use anything other than
    :attr:`NONE` only while debugging: :attr:`BODY` logs coordinates and responses.
    """

    NONE = "NONE"
    """No logging. Default."""

    BASIC = "BASIC"
    """Request and response lines only."""

    HEADERS = "HEADERS"
    """Request and response lines and headers."""

    BODY = "BODY"
    """Request and response lines, headers and bodies."""
