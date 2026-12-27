import pytest

from gonexar import GonexarConfig, HttpLogLevel


def test_defaults() -> None:
    config = GonexarConfig(api_key="key")
    assert config.timeout_seconds == 15.0
    assert config.http_log_level is HttpLogLevel.NONE


@pytest.mark.parametrize("api_key", ["", "   ", "\n"])
def test_blank_key_is_refused(api_key: str) -> None:
    with pytest.raises(ValueError, match="must not be blank"):
        GonexarConfig(api_key=api_key)


@pytest.mark.parametrize("api_key", ["secret\n", "sec ret", "sécret"])
def test_key_that_is_not_a_valid_header_is_refused_without_showing_it(api_key: str) -> None:
    with pytest.raises(ValueError, match="printable ASCII") as raised:
        GonexarConfig(api_key=api_key)
    assert api_key.strip() not in str(raised.value)


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf")])
def test_invalid_timeout_is_refused(timeout: float) -> None:
    with pytest.raises(ValueError, match="timeout_seconds"):
        GonexarConfig(api_key="key", timeout_seconds=timeout)


def test_repr_never_shows_the_key() -> None:
    config = GonexarConfig(api_key="secret-key")
    assert "secret-key" not in repr(config)
    assert "secret-key" not in str(config)
