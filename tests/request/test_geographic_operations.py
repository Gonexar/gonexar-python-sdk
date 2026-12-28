"""LOCATION_INTERSECTS, LOCATION_PROXIMITY and ROUTE_INTERSECTS requests."""

from __future__ import annotations

from typing import Any

import pytest

from gonexar import (
    DETECTION_DISTANCES_METERS,
    AreaClassifications,
    AreaSelection,
    ConservationUnitSelection,
    EmbargoSelection,
    Enrichment,
    EnrichmentNames,
    IndigenousLandSelection,
    MeasurementUnits,
    MultiResourceSelection,
    Operations,
    Point,
    PrisonSelection,
    ResultConfiguration,
    Route,
    Selection,
    SigefSelection,
)

POINT = Point(latitude=-23.5489, longitude=-46.6388)
ROUTE = Route.of([Point(-23.549, -46.642), Point(-23.549, -46.636)])


def test_location_intersects_with_every_option() -> None:
    operation = Operations.location_intersects(
        POINT,
        radius_detection=200,
        selection=AreaSelection(classifications=[AreaClassifications.MILITARY]),
        configuration=ResultConfiguration(include_geometry=True),
        enrichments=[Enrichment(EnrichmentNames.AREA, MeasurementUnits.SQUARE_METER)],
    )
    assert operation.to_json() == {
        "name": "LOCATION_INTERSECTS",
        "input": {"geometry": "POINT(-46.6388 -23.5489)", "radiusDetection": 200},
        "selection": {"resource": "AREA", "classifications": ["MILITARY"]},
        "configuration": {"includeGeometry": True, "includeMetadata": False},
        "enrichments": [{"name": "AREA", "parameters": {"unit": "SQUARE_METER"}}],
    }


def test_location_proximity() -> None:
    operation = Operations.location_proximity(POINT, threshold=500, selection=PrisonSelection())
    assert operation.to_json() == {
        "name": "LOCATION_PROXIMITY",
        "input": {"geometry": "POINT(-46.6388 -23.5489)", "threshold": 500},
        "selection": {"resource": "PRISON"},
    }


def test_route_intersects() -> None:
    operation = Operations.route_intersects(ROUTE, 50, ConservationUnitSelection())
    assert operation.to_json() == {
        "name": "ROUTE_INTERSECTS",
        "input": {
            "geometry": "MULTILINESTRING((-46.642 -23.549, -46.636 -23.549))",
            "radiusDetection": 50,
        },
        "selection": {"resource": "CONSERVATION_UNITY_BR"},
    }


@pytest.mark.parametrize("meters", [0, 49, 75, 501, 1000, -50, "100", None])
def test_only_the_distances_of_the_catalog_are_accepted(meters: Any) -> None:
    assert list(DETECTION_DISTANCES_METERS) == [50, 100, 150, 200, 250, 300, 350, 400, 450, 500]
    with pytest.raises(ValueError, match="radius_detection must be 50 to 500"):
        Operations.location_intersects(POINT, meters, PrisonSelection())
    with pytest.raises(ValueError, match="threshold must be 50 to 500"):
        Operations.location_proximity(POINT, meters, PrisonSelection())
    with pytest.raises(ValueError, match="radius_detection must be 50 to 500"):
        Operations.route_intersects(ROUTE, meters, PrisonSelection())


def test_wrong_geometry_is_refused() -> None:
    route: Any = ROUTE
    point: Any = POINT
    with pytest.raises(TypeError, match="location must be a Point, was Route"):
        Operations.location_intersects(route, 50, PrisonSelection())
    with pytest.raises(TypeError, match="location must be a Point, was Route"):
        Operations.location_proximity(route, 50, PrisonSelection())
    with pytest.raises(TypeError, match="route must be a Route, was Point"):
        Operations.route_intersects(point, 50, PrisonSelection())


@pytest.mark.parametrize("selection", [MultiResourceSelection(), {"resource": "PRISON"}, None])
def test_selection_must_name_one_resource(selection: Any) -> None:
    with pytest.raises(TypeError, match="selection must name one resource"):
        Operations.location_intersects(POINT, 50, selection)


@pytest.mark.parametrize(
    ("selection", "expected"),
    [
        (
            AreaSelection(["MILITARY"], ["PRIVATE"]),
            {"resource": "AREA", "classifications": ["MILITARY"], "ownerships": ["PRIVATE"]},
        ),
        (
            PrisonSelection(["CLOSED_REGIME"], ["MALE"]),
            {
                "resource": "PRISON",
                "establishmentTypes": ["CLOSED_REGIME"],
                "targetSexes": ["MALE"],
            },
        ),
        (
            ConservationUnitSelection(["MG"], ["Federal"], ["Uso Sustentável"], ["Floresta"]),
            {
                "resource": "CONSERVATION_UNITY_BR",
                "ufs": ["MG"],
                "esferas": ["Federal"],
                "grupos": ["Uso Sustentável"],
                "categorias": ["Floresta"],
            },
        ),
        (
            EmbargoSelection(["PA"], ["2023"], ["Flora"], ["Papel"]),
            {
                "resource": "EMBARGOS_ICMBIO",
                "ufs": ["PA"],
                "anos": ["2023"],
                "tiposInfracao": ["Flora"],
                "origens": ["Papel"],
            },
        ),
        (
            IndigenousLandSelection(["MT"], ["Kokama"], ["Regularizada"], ["Reserva"]),
            {
                "resource": "INDIGENOUS_LANDS_BR",
                "ufs": ["MT"],
                "etnias": ["Kokama"],
                "fases": ["Regularizada"],
                "modalidades": ["Reserva"],
            },
        ),
        (
            SigefSelection(["PARTICULAR"], ["IMOVEL REGISTRADO"], ["CERTIFICADA"], ["WEB"]),
            {
                "resource": "SIGEF",
                "naturezas": ["PARTICULAR"],
                "situacoes": ["IMOVEL REGISTRADO"],
                "statuses": ["CERTIFICADA"],
                "tiposEnvio": ["WEB"],
            },
        ),
    ],
)
def test_selections_use_the_names_of_the_catalog(
    selection: Selection, expected: dict[str, Any]
) -> None:
    assert selection.to_json() == expected


@pytest.mark.parametrize("selection", [AreaSelection, SigefSelection])
def test_filter_the_catalog_requires(selection: type[AreaSelection] | type[SigefSelection]) -> None:
    with pytest.raises(ValueError, match="needs at least one filter"):
        selection()


def test_a_lone_string_is_not_a_filter() -> None:
    with pytest.raises(TypeError, match="classifications must be a collection"):
        AreaSelection(classifications="MILITARY")


def test_selection_keeps_its_own_values_without_repetition() -> None:
    values = ["MILITARY", "FOREST", "MILITARY"]
    selection = AreaSelection(classifications=values)
    values.clear()
    assert selection.to_json()["classifications"] == ["MILITARY", "FOREST"]
