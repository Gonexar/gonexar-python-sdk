from __future__ import annotations

from typing import Any

import pytest

from gonexar import (
    AnalysisRequest,
    Enrichment,
    MultiPolygon,
    Operation,
    Operations,
    Point,
    ResultConfiguration,
)
from tests.car_fixtures import PROPERTY, PROPERTY_RINGS


def test_car_regulatory_assessment_matches_the_catalog() -> None:
    assert Operations.car_regulatory_assessment(MultiPolygon([PROPERTY])).to_json() == {
        "name": "CAR_REGULATORY_ASSESSMENT",
        "input": {"geometry": f"MULTIPOLYGON({PROPERTY_RINGS})"},
        "selection": {"resource": "MULTI_RESOURCE"},
    }


@pytest.mark.parametrize("geometry", [Point(0, 0), "POLYGON((0 0, 0 1, 1 1, 0 0))", None])
def test_car_regulatory_assessment_accepts_only_polygons(geometry: Any) -> None:
    with pytest.raises(TypeError, match="Polygon or a MultiPolygon"):
        Operations.car_regulatory_assessment(geometry)


def test_request_needs_an_operation() -> None:
    with pytest.raises(ValueError, match="at least one operation"):
        AnalysisRequest()


def test_custom_operation_is_sent_as_given() -> None:
    operation = Operation(
        name="NEW_ANALYSIS",
        input={"geometry": "POINT(0 0)"},
        selection={"resource": "NEW"},
        configuration=ResultConfiguration(include_geometry=True),
        enrichments=[Enrichment("AREA", unit="SQUARE_METER"), Enrichment("PERIMETER")],
    )
    assert operation.to_json() == {
        "name": "NEW_ANALYSIS",
        "input": {"geometry": "POINT(0 0)"},
        "selection": {"resource": "NEW"},
        "configuration": {"includeGeometry": True, "includeMetadata": False},
        "enrichments": [
            {"name": "AREA", "parameters": {"unit": "SQUARE_METER"}},
            {"name": "PERIMETER"},
        ],
    }


def test_operation_does_not_follow_changes_to_the_input_given() -> None:
    nested = {"values": [1]}
    operation = Operation(name="X", input=nested)
    nested["values"].append(2)
    assert operation.input == {"values": [1]}


def test_changing_the_payload_does_not_change_the_operation() -> None:
    operation = Operation(name="X", input={"values": [1]}, selection={"filters": ["A"]})
    payload = operation.to_json()
    payload["input"]["values"].append(2)
    payload["selection"]["filters"].append("B")
    assert operation.to_json() == {
        "name": "X",
        "input": {"values": [1]},
        "selection": {"filters": ["A"]},
    }


def test_blank_names_are_refused() -> None:
    with pytest.raises(ValueError, match="Operation name"):
        Operation(name=" ", input={})
    with pytest.raises(ValueError, match="Enrichment name"):
        Enrichment(name="")
