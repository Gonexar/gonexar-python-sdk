from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final, TypeVar

from gonexar.request.analysis_request import Enrichment, Operation, ResultConfiguration
from gonexar.request.geometry import Geometry, MultiPolygon, Point, Polygon, Route
from gonexar.request.names import OperationNames
from gonexar.request.selection import MultiResourceSelection, Selection

DETECTION_DISTANCES_METERS: Final = tuple(range(50, 501, 50))
"""Distances the API accepts for ``radius_detection`` and ``threshold``."""

G = TypeVar("G", bound=Geometry)


class Operations:
    """Builders for the analyses the SDK supports.

    Each one fills an :class:`~gonexar.request.Operation` with the input the API expects and
    checks locally what the catalog fixes, so a wrong value fails here instead of costing a
    request.
    """

    @staticmethod
    def car_regulatory_assessment(geometry: Polygon | MultiPolygon) -> Operation:
        """Which conservation units, ICMBio embargoes and indigenous lands a property overlaps.

        Every match brings the record, the overlapping area in hectares and how much of the
        property it represents. The intersection is exact, with no approximation band. The
        analysis chooses the resources it queries, so there is no selection to give.

        :param geometry: The property's polygon, sent as the operation ``geometry``.
        """
        if not isinstance(geometry, Polygon | MultiPolygon):
            raise TypeError(
                f"geometry must be a Polygon or a MultiPolygon, was {type(geometry).__name__}."
            )
        return Operation(
            name=OperationNames.CAR_REGULATORY_ASSESSMENT,
            input={"geometry": geometry.to_wkt()},
            selection=MultiResourceSelection().to_json(),
        )

    @staticmethod
    def location_intersects(
        location: Point,
        radius_detection: int,
        selection: Selection,
        configuration: ResultConfiguration | None = None,
        enrichments: Sequence[Enrichment] = (),
    ) -> Operation:
        """Which records contain a point or lie within a detection radius of it.

        Every match says whether the point is inside the record (``INTERSECTING``) or only near it
        (``WITHIN_RADIUS``).

        :param location: Point analyzed, sent as the operation ``geometry``.
        :param radius_detection: Detection radius in meters: 50 to 500, in steps of 50
            (:data:`DETECTION_DISTANCES_METERS`).
        :param selection: Records included in the analysis.
        :param configuration: What each match brings besides the record; None keeps the API's
            defaults, without geometry or metadata.
        :param enrichments: Measurements computed for each record found.
        """
        return _geographic_operation(
            OperationNames.LOCATION_INTERSECTS,
            _checked("location", location, Point),
            {"radiusDetection": _checked_distance("radius_detection", radius_detection)},
            selection,
            configuration,
            enrichments,
        )

    @staticmethod
    def location_proximity(
        location: Point,
        threshold: int,
        selection: Selection,
        configuration: ResultConfiguration | None = None,
        enrichments: Sequence[Enrichment] = (),
    ) -> Operation:
        """Which records lie within a distance of a point, how far each one is and on which side.

        :param location: Point analyzed, sent as the operation ``geometry``.
        :param threshold: Maximum distance in meters: 50 to 500, in steps of 50
            (:data:`DETECTION_DISTANCES_METERS`).
        :param selection: Records included in the analysis.
        :param configuration: What each match brings besides the record; None keeps the API's
            defaults, without geometry or metadata.
        :param enrichments: Measurements computed for each record found.
        """
        return _geographic_operation(
            OperationNames.LOCATION_PROXIMITY,
            _checked("location", location, Point),
            {"threshold": _checked_distance("threshold", threshold)},
            selection,
            configuration,
            enrichments,
        )

    @staticmethod
    def route_intersects(
        route: Route,
        radius_detection: int,
        selection: Selection,
        configuration: ResultConfiguration | None = None,
        enrichments: Sequence[Enrichment] = (),
    ) -> Operation:
        """Which records a route crosses or passes within a detection radius of.

        Every match brings the distance to the record and how much of the route is inside it.

        :param route: Route analyzed, sent as the operation ``geometry``.
        :param radius_detection: Detection radius in meters: 50 to 500, in steps of 50
            (:data:`DETECTION_DISTANCES_METERS`).
        :param selection: Records included in the analysis.
        :param configuration: What each match brings besides the record; None keeps the API's
            defaults, without geometry or metadata.
        :param enrichments: Measurements computed for each record found.
        """
        return _geographic_operation(
            OperationNames.ROUTE_INTERSECTS,
            _checked("route", route, Route),
            {"radiusDetection": _checked_distance("radius_detection", radius_detection)},
            selection,
            configuration,
            enrichments,
        )


def _geographic_operation(
    name: str,
    geometry: Geometry,
    distance: Mapping[str, Any],
    selection: Selection,
    configuration: ResultConfiguration | None,
    enrichments: Sequence[Enrichment],
) -> Operation:
    """An operation that looks for the records of one resource around a geometry."""
    if not isinstance(selection, Selection) or isinstance(selection, MultiResourceSelection):
        raise TypeError(
            "selection must name one resource, such as AreaSelection or PrisonSelection, "
            f"was {type(selection).__name__}."
        )
    return Operation(
        name=name,
        input={"geometry": geometry.to_wkt(), **distance},
        selection=selection.to_json(),
        configuration=configuration,
        enrichments=enrichments,
    )


def _checked(field: str, geometry: G, expected: type[G]) -> G:
    if not isinstance(geometry, expected):
        raise TypeError(f"{field} must be a {expected.__name__}, was {type(geometry).__name__}.")
    return geometry


def _checked_distance(field: str, meters: int) -> int:
    if meters not in DETECTION_DISTANCES_METERS:
        raise ValueError(f"{field} must be 50 to 500 meters, in steps of 50, was {meters!r}.")
    return meters
