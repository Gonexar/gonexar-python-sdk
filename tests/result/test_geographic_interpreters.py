"""LOCATION_INTERSECTS, LOCATION_PROXIMITY and ROUTE_INTERSECTS results."""

from __future__ import annotations

from typing import Any

import pytest

from gonexar import (
    InterpretationError,
    Interpreter,
    Interpreters,
    Measurement,
    OperationResult,
    Resource,
)
from tests.geographic_fixtures import (
    AREA,
    AREA_ID,
    CONSERVATION_UNIT,
    EMBARGO,
    INDIGENOUS_LAND,
    POLYGON,
    PRISON,
    SIGEF,
    SIGEF_FIELDS,
    match,
    value,
)

INTERPRETERS: list[Interpreter[Any]] = [
    Interpreters.LOCATION_INTERSECTS,
    Interpreters.LOCATION_PROXIMITY,
    Interpreters.ROUTE_INTERSECTS,
]
VIEWS = {
    "AREA": "as_area",
    "PRISON": "as_prison",
    "CONSERVATION_UNITY_BR": "as_conservation_unit",
    "EMBARGOS_ICMBIO": "as_embargo",
    "INDIGENOUS_LANDS_BR": "as_indigenous_land",
    "SIGEF": "as_sigef_parcel",
}


def resource_of(entity: dict[str, Any], enrichments: dict[str, Any] | None = None) -> Resource:
    answer = value(match(entity, relation="INTERSECTING"))
    result = OperationResult("LOCATION_INTERSECTS", answer, enrichments or {})
    return result.interpret(Interpreters.LOCATION_INTERSECTS).matches[0].resource


def test_location_intersects() -> None:
    answer = value(match(AREA, relation="INTERSECTING"), match(PRISON, relation="WITHIN_RADIUS"))
    result = OperationResult("LOCATION_INTERSECTS", answer, {}).interpret(
        Interpreters.LOCATION_INTERSECTS
    )
    assert result.match_count == 2
    assert [m.relation for m in result.matches] == ["INTERSECTING", "WITHIN_RADIUS"]
    assert [m.is_inside for m in result.matches] == [True, False]


def test_location_proximity() -> None:
    # The API omits a side it cannot tell: the point is exactly on the record's center.
    answer = value(match(AREA, distanceMeters=0), match(PRISON, distanceMeters=376.6, side="SOUTH"))
    result = OperationResult("LOCATION_PROXIMITY", answer, {}).interpret(
        Interpreters.LOCATION_PROXIMITY
    )
    assert result.match_count == 2
    assert [(m.distance_meters, m.side) for m in result.matches] == [(0.0, None), (376.6, "SOUTH")]


def test_route_intersects() -> None:
    crossed = {
        "intersected": True,
        "distanceMeters": 0.0,
        "closestPointWkt": "POINT(-46.6405 -23.549)",
        "intersectionGeometryWkt": "LINESTRING(-46.6405 -23.549, -46.6375 -23.549)",
        "intersectionLengthMeters": 306.3,
        "routeLengthMeters": 612.6,
        "percentRouteInside": 50.0,
        "bearingAtClosestPoint": 90.0,
    }
    near = {"intersected": False, "distanceMeters": 387.6, "intersectionGeometryWkt": None}
    answer = value(match(AREA, **crossed, newField=1), match(PRISON, **near))
    result = OperationResult("ROUTE_INTERSECTS", answer, {}).interpret(
        Interpreters.ROUTE_INTERSECTS
    )
    assert result.match_count == 2
    first, second = result.matches
    fields = [item for name, item in vars(first).items() if name != "resource"]
    assert fields == list(crossed.values())
    assert second.intersected is False
    assert second.distance_meters == 387.6
    assert second.intersection_geometry_wkt is None
    assert second.percent_route_inside is None


@pytest.mark.parametrize(
    ("entity", "resource_type"),
    list(
        zip(
            [AREA, PRISON, CONSERVATION_UNIT, EMBARGO, INDIGENOUS_LAND, SIGEF],
            VIEWS,
            strict=True,
        )
    ),
)
def test_each_record_is_recognized_and_has_only_its_own_view(
    entity: dict[str, Any], resource_type: str
) -> None:
    resource = resource_of(entity)
    assert resource.type == resource_type
    assert resource.resource_id == entity["resourceId"]
    assert resource.title == entity["title"]
    assert resource.fields == entity
    available = {view for view in VIEWS.values() if getattr(resource, view)() is not None}
    assert available == {VIEWS[resource_type]}


def test_record_the_sdk_does_not_recognize_stays_readable() -> None:
    resource = resource_of({"resourceId": "id", "title": "GRU", "icao": "SBGR"})
    assert resource.type == "UNKNOWN"
    assert resource.title == "GRU"
    assert resource.fields["icao"] == "SBGR"
    assert all(getattr(resource, view)() is None for view in VIEWS.values())


def test_area_view() -> None:
    area = resource_of(AREA).as_area()
    assert area is not None
    assert (area.classification, area.ownership) == ("MILITARY", "FEDERAL_GOVERNMENT")
    assert (area.access_level, area.risk_level) == ("RESTRICTED", "HIGH")
    assert area.labels == {"pt": "Quartel Central"}
    assert area.polygon == POLYGON
    assert area.metadata is None


def test_prison_view() -> None:
    prison = resource_of(PRISON).as_prison()
    assert prison is not None
    assert prison.official_code == "SP-01"
    assert (prison.establishment_type, prison.target_sex) == ("CLOSED_REGIME", "MALE")
    assert prison.polygon is None


def test_sigef_view_carries_every_field() -> None:
    parcel = resource_of(SIGEF).as_sigef_parcel()
    assert parcel is not None
    assert list(vars(parcel).values()) == list(SIGEF_FIELDS.values())
    assert [n.replace("_", "") for n in vars(parcel)] == [key.lower() for key in SIGEF_FIELDS]


def test_enrichments_reach_the_record_they_measure() -> None:
    enrichments = {
        "AREA": {"unit": "SQUARE_METER", "values": {AREA_ID: 1250.5, "other": 1.0}},
        "PERIMETER": {"unit": "METER", "values": {"other": 2.0}},
        "FUTURE": "another shape",
    }
    assert resource_of(AREA, enrichments).measurements == {
        "AREA": Measurement(1250.5, "SQUARE_METER")
    }
    assert resource_of(AREA).measurements == {}


@pytest.mark.parametrize("interpreter", INTERPRETERS)
def test_nothing_found_is_an_empty_result(interpreter: Interpreter[Any]) -> None:
    assert OperationResult(interpreter.operation, value(), {}).interpret(interpreter).matches == ()


@pytest.mark.parametrize("interpreter", INTERPRETERS)
@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (None, "no matches list"),
        ({}, "no matches list"),
        (value("x"), "match 0 is not an object"),
        (value({"entity": AREA}), "no analysis"),
        (value(match(None)), "no entity with a resourceId"),
        (value(match({"title": "x"})), "no entity with a resourceId"),
    ],
)
def test_unexpected_shapes_are_refused(
    interpreter: Interpreter[Any], answer: Any, message: str
) -> None:
    with pytest.raises(InterpretationError, match=message):
        OperationResult(interpreter.operation, answer, {}).interpret(interpreter)


def test_location_intersects_needs_the_relation() -> None:
    result = OperationResult("LOCATION_INTERSECTS", value(match(AREA)), {})
    with pytest.raises(InterpretationError, match="no relation"):
        result.interpret(Interpreters.LOCATION_INTERSECTS)
