from __future__ import annotations

import pytest

from gonexar import MultiPolygon, Point, Polygon, Route
from tests.car_fixtures import PROPERTY, PROPERTY_RINGS


@pytest.mark.parametrize(
    ("latitude", "longitude"), [(90.1, 0), (-90.1, 0), (0, 180.1), (0, -180.1), (float("nan"), 0)]
)
def test_point_outside_the_globe_is_refused(latitude: float, longitude: float) -> None:
    with pytest.raises(ValueError, match="must be between"):
        Point(latitude=latitude, longitude=longitude)


def test_wkt_is_longitude_first_in_plain_decimals() -> None:
    assert Point(latitude=-23.5505, longitude=-46.6333).to_wkt() == "POINT(-46.6333 -23.5505)"
    assert Point(latitude=0.00001, longitude=-0.00000001).to_wkt() == "POINT(0 0.00001)"
    assert Point(latitude=10, longitude=100).to_wkt() == "POINT(100 10)"


def test_polygon_closes_an_open_ring_and_keeps_a_closed_one() -> None:
    assert PROPERTY.to_wkt() == f"POLYGON{PROPERTY_RINGS}"
    assert Polygon(PROPERTY.exterior) == PROPERTY


def test_polygon_with_a_hole() -> None:
    outer = [Point(0, 0), Point(0, 9), Point(9, 9)]
    hole = [Point(2, 3), Point(2, 4), Point(3, 4)]
    assert Polygon(outer, holes=[hole]).to_wkt() == (
        "POLYGON((0 0, 9 0, 9 9, 0 0), (3 2, 4 2, 4 3, 3 2))"
    )


@pytest.mark.parametrize(
    "ring",
    [
        [],
        [Point(0, 0), Point(0, 1)],
        [Point(0, 0), Point(0, 1), Point(0, 0)],
        [Point(0, 0), Point(0, 1), Point(0, 1.00000001)],
    ],
)
def test_ring_without_three_different_points_is_refused(ring: list[Point]) -> None:
    with pytest.raises(ValueError, match="three different points"):
        Polygon(ring)
    with pytest.raises(ValueError, match="three different points"):
        Polygon(PROPERTY.exterior, holes=[ring])


def test_multipolygon() -> None:
    assert MultiPolygon([PROPERTY]).to_wkt() == f"MULTIPOLYGON({PROPERTY_RINGS})"
    assert MultiPolygon([PROPERTY, PROPERTY]).to_wkt() == (
        f"MULTIPOLYGON({PROPERTY_RINGS}, {PROPERTY_RINGS})"
    )
    with pytest.raises(ValueError, match="at least one polygon"):
        MultiPolygon([])


def test_geometry_does_not_follow_changes_to_the_list_given() -> None:
    points = list(PROPERTY.exterior)
    polygon = Polygon(points)
    points.clear()
    assert polygon == PROPERTY


def test_route() -> None:
    line = [Point(0, 1), Point(2, 3)]
    assert Route.of(line).to_wkt() == "MULTILINESTRING((1 0, 3 2))"
    route = Route([line, [Point(4, 5), Point(6, 7)]])
    line.clear()
    assert route.to_wkt() == "MULTILINESTRING((1 0, 3 2), (5 4, 7 6))"


def test_route_without_a_real_line_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one line"):
        Route([])
    for points in ([], [Point(0, 0)], [Point(0, 0), Point(0, 0.00000001)]):
        with pytest.raises(ValueError, match="two different points"):
            Route.of(points)
