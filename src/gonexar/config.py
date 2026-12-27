import math
from dataclasses import dataclass

from gonexar.http_log_level import HttpLogLevel


@dataclass(frozen=True)
class GonexarConfig:
    """Everything the client chooses when it initializes the SDK.

    The API address is fixed inside the SDK (``https://api.gonexar.com/v1/``) and is not part of
    this configuration: the SDK only talks to the Gonexar API.
    """

    api_key: str
    """The client's API key, sent as ``X-API-KEY``. Must not be blank."""

    timeout_seconds: float = 15.0
    """Longest wait for each network step of a call: connecting, sending, and receiving data."""

    http_log_level: HttpLogLevel = HttpLogLevel.NONE
    """How much HTTP traffic is logged. The API key is always redacted."""

    def __post_init__(self) -> None:
        if not self.api_key.strip():
            raise ValueError("Gonexar API key must not be blank.")
        # A stray newline (a key read from a file) would only fail inside the HTTP client, with
        # the key in the error message.
        if not all("!" <= char <= "~" for char in self.api_key):
            raise ValueError(
                "Gonexar API key must contain printable ASCII characters only, without spaces "
                "or line breaks."
            )
        if not (self.timeout_seconds > 0 and math.isfinite(self.timeout_seconds)):
            raise ValueError(f"timeout_seconds must be positive, was {self.timeout_seconds}.")

    def __repr__(self) -> str:
        return (
            f"GonexarConfig(api_key=██, timeout_seconds={self.timeout_seconds}, "
            f"http_log_level={self.http_log_level})"
        )
