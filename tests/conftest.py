from collections.abc import Iterator

import pytest

from gonexar import Gonexar


@pytest.fixture(autouse=True)
def reset_sdk() -> Iterator[None]:
    yield
    Gonexar._reset()
