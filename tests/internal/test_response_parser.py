from __future__ import annotations

import json
from typing import Any

import pytest

from gonexar import InterpretationError
from gonexar._internal.response_parser import parse_response


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ([], "no results list"),
        ({"results": {}}, "no results list"),
        ({"results": ["x"]}, "Result 0 is not an object"),
        ({"results": [{"value": {}}]}, "no operation name"),
        ({"results": [{"operation": "X"}]}, r"\(X\) has no value"),
        ({"results": [{"operation": "X", "value": {}, "enrichments": ["a"]}]}, "enrichments"),
    ],
)
def test_unexpected_envelopes_are_refused(body: Any, message: str) -> None:
    with pytest.raises(InterpretationError, match=message):
        parse_response(json.dumps(body).encode(), None, None)


def test_value_and_enrichments_stay_raw_and_in_order() -> None:
    body = {
        "results": [
            {"operation": "A", "value": {"new": 1}, "enrichments": {"AREA": {"unit": "M"}}},
            {"operation": "B", "value": None, "enrichments": None},
        ]
    }
    first, second = parse_response(json.dumps(body).encode(), None, None).results
    assert (first.operation, first.value) == ("A", {"new": 1})
    assert first.enrichments == {"AREA": {"unit": "M"}}
    assert (second.operation, second.value, second.enrichments) == ("B", None, {})
