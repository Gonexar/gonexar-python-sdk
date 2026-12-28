HEADER_API_KEY = "X-API-KEY"


def auth_headers(api_key: str) -> dict[str, str]:
    """The headers that authenticate every request of the SDK."""
    return {HEADER_API_KEY: api_key}
