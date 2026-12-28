from __future__ import annotations

from abc import abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, TypeVar

from gonexar._internal.json_read import opt_bool, opt_float, opt_object, opt_str
from gonexar.error import InterpretationError
from gonexar.request.names import OperationNames, ResourceTypes
from gonexar.result.analysis_result import Interpreter, OperationResult
from gonexar.result.resource import Measurement, Resource

R_co = TypeVar("R_co", covariant=True)


@dataclass(frozen=True)
class CarRegulatoryResult:
    """CAR_REGULATORY_ASSESSMENT: the records the property overlaps.

    In the order conservation units, ICMBio embargoes, indigenous lands; within each, the
    largest overlap first. With no record found, ``matches`` is empty.
    """

    matches: Sequence[CarRegulatoryMatch]

    @property
    def match_count(self) -> int:
        return len(self.matches)


@dataclass(frozen=True)
class CarRegulatoryMatch:
    """How the property relates to one record."""

    relation: str
    """Always ``INTERSECTING``: only the records the polygon touches enter the answer."""

    area_ha: float
    """Area of the intersection between the property and the record, in hectares."""

    percent: float
    """How much ``area_ha`` represents of the property's area, from 0 to 100."""

    resource: Resource


class _CarRegulatoryInterpreter(Interpreter[CarRegulatoryResult]):
    operation = OperationNames.CAR_REGULATORY_ASSESSMENT

    def interpret(self, result: OperationResult) -> CarRegulatoryResult:
        matches = result.value.get("matches") if isinstance(result.value, dict) else None
        if not isinstance(matches, list):
            raise InterpretationError(f"{self.operation} value has no matches list.")
        return CarRegulatoryResult(
            tuple(self._match(index, item) for index, item in enumerate(matches))
        )

    def _match(self, index: int, item: Any) -> CarRegulatoryMatch:
        """The record's fields come on the match itself, next to ``resource`` and ``analysis``."""
        if not isinstance(item, dict):
            raise InterpretationError(f"{self.operation} match {index} is not an object.")
        resource_type = opt_str(item, "resource")
        if resource_type is None:
            raise InterpretationError(f"{self.operation} match {index} has no resource.")
        analysis = item.get("analysis")
        if not isinstance(analysis, dict):
            raise InterpretationError(f"{self.operation} match {index} has no analysis.")
        relation = opt_str(analysis, "relation")
        area_ha = opt_float(analysis, "areaHa")
        percent = opt_float(analysis, "percent")
        if relation is None or area_ha is None or percent is None:
            raise InterpretationError(
                f"{self.operation} match {index} needs relation, areaHa and percent."
            )
        fields = {key: value for key, value in item.items() if key not in ("resource", "analysis")}
        return CarRegulatoryMatch(relation, area_ha, percent, Resource(resource_type, fields))


@dataclass(frozen=True)
class LocationIntersectsResult:
    """LOCATION_INTERSECTS: the records the point is inside of or near."""

    matches: Sequence[LocationIntersectsMatch]

    @property
    def match_count(self) -> int:
        return len(self.matches)


@dataclass(frozen=True)
class LocationIntersectsMatch:
    """How the point relates to one record."""

    relation: str
    """``INTERSECTING`` when the point is inside the record, ``WITHIN_RADIUS`` when only near."""

    resource: Resource

    @property
    def is_inside(self) -> bool:
        return self.relation == "INTERSECTING"


@dataclass(frozen=True)
class LocationProximityResult:
    """LOCATION_PROXIMITY: the records within the threshold, not sorted by distance."""

    matches: Sequence[LocationProximityMatch]

    @property
    def match_count(self) -> int:
        return len(self.matches)


@dataclass(frozen=True)
class LocationProximityMatch:
    """How far the point is from one record, and on which side."""

    distance_meters: float | None
    """Minimum distance from the point to the record; zero when the point is inside it."""

    side: str | None
    """Where the point is, seen from the center of the record: ``NORTH``, ``NORTHEAST``...

    None when the point is exactly on the center.
    """

    resource: Resource


@dataclass(frozen=True)
class RouteIntersectsResult:
    """ROUTE_INTERSECTS: the records the route crosses or passes near."""

    matches: Sequence[RouteIntersectsMatch]

    @property
    def match_count(self) -> int:
        return len(self.matches)


@dataclass(frozen=True)
class RouteIntersectsMatch:
    """How the route relates to one record. Geometries are WKT; lengths are in meters."""

    intersected: bool | None
    """True when the route crosses the record, False when it only passes near."""

    distance_meters: float | None
    """Minimum distance between the route and the record; zero when the route crosses it."""

    closest_point_wkt: str | None
    """The point of the route closest to the record."""

    intersection_geometry_wkt: str | None
    """The part of the route inside the record; None or empty when it does not cross."""

    intersection_length_meters: float | None
    route_length_meters: float | None

    percent_route_inside: float | None
    """How much of the route is inside the record, from 0 to 100."""

    bearing_at_closest_point: float | None
    """Direction of the route at the closest point, in degrees clockwise from north."""

    resource: Resource


class _GeographicInterpreter(Interpreter[R_co]):
    """Shared reading of ``{matches: [{analysis, entity}]}`` and of the enrichments."""

    def interpret(self, result: OperationResult) -> R_co:
        matches = result.value.get("matches") if isinstance(result.value, dict) else None
        if not isinstance(matches, list):
            raise InterpretationError(f"{self.operation} value has no matches list.")
        read = []
        for index, item in enumerate(matches):
            if not isinstance(item, dict):
                raise InterpretationError(f"{self.operation} match {index} is not an object.")
            analysis, entity = opt_object(item, "analysis"), opt_object(item, "entity")
            if analysis is None:
                raise InterpretationError(f"{self.operation} match {index} has no analysis.")
            resource_id = opt_str(entity, "resourceId") if entity is not None else None
            if entity is None or resource_id is None:
                raise InterpretationError(
                    f"{self.operation} match {index} has no entity with a resourceId."
                )
            measurements = _measurements(result.enrichments, resource_id)
            resource = Resource(_resource_type(entity), entity, resource_id, measurements)
            read.append((analysis, resource))
        return self._result(read)

    @abstractmethod
    def _result(self, matches: Sequence[tuple[Mapping[str, Any], Resource]]) -> R_co: ...


# A field every record of the resource has and that tells it from the ones after it: embargoes
# also have nomeUc, so they come before conservation units.
_IDENTIFYING_FIELDS: Final = (
    ("classification", ResourceTypes.AREA),
    ("establishmentType", ResourceTypes.PRISON),
    ("numeroEmb", ResourceTypes.EMBARGOS_ICMBIO),
    ("nomeUc", ResourceTypes.CONSERVATION_UNITY_BR),
    ("terraiNom", ResourceTypes.INDIGENOUS_LANDS_BR),
    ("nomeArea", ResourceTypes.SIGEF),
)


def _resource_type(entity: Mapping[str, Any]) -> str:
    return next(
        (resource for name, resource in _IDENTIFYING_FIELDS if name in entity),
        ResourceTypes.UNKNOWN,
    )


def _measurements(enrichments: Mapping[str, Any], resource_id: str) -> dict[str, Measurement]:
    """Each enrichment is ``{unit, values: {resourceId: number}}``."""
    measurements = {}
    for name, enrichment in enrichments.items():
        if not isinstance(enrichment, dict):
            continue
        value = opt_float(opt_object(enrichment, "values") or {}, resource_id)
        if value is not None:
            measurements[name] = Measurement(value, opt_str(enrichment, "unit"))
    return measurements


class _LocationIntersectsInterpreter(_GeographicInterpreter[LocationIntersectsResult]):
    operation = OperationNames.LOCATION_INTERSECTS

    def _result(
        self, matches: Sequence[tuple[Mapping[str, Any], Resource]]
    ) -> LocationIntersectsResult:
        read = []
        for index, (analysis, resource) in enumerate(matches):
            relation = opt_str(analysis, "relation")
            if relation is None:
                raise InterpretationError(f"{self.operation} match {index} has no relation.")
            read.append(LocationIntersectsMatch(relation, resource))
        return LocationIntersectsResult(tuple(read))


class _LocationProximityInterpreter(_GeographicInterpreter[LocationProximityResult]):
    operation = OperationNames.LOCATION_PROXIMITY

    def _result(
        self, matches: Sequence[tuple[Mapping[str, Any], Resource]]
    ) -> LocationProximityResult:
        return LocationProximityResult(
            tuple(
                LocationProximityMatch(
                    distance_meters=opt_float(analysis, "distanceMeters"),
                    side=opt_str(analysis, "side"),
                    resource=resource,
                )
                for analysis, resource in matches
            )
        )


class _RouteIntersectsInterpreter(_GeographicInterpreter[RouteIntersectsResult]):
    operation = OperationNames.ROUTE_INTERSECTS

    def _result(
        self, matches: Sequence[tuple[Mapping[str, Any], Resource]]
    ) -> RouteIntersectsResult:
        return RouteIntersectsResult(
            tuple(
                RouteIntersectsMatch(
                    intersected=opt_bool(analysis, "intersected"),
                    distance_meters=opt_float(analysis, "distanceMeters"),
                    closest_point_wkt=opt_str(analysis, "closestPointWkt"),
                    intersection_geometry_wkt=opt_str(analysis, "intersectionGeometryWkt"),
                    intersection_length_meters=opt_float(analysis, "intersectionLengthMeters"),
                    route_length_meters=opt_float(analysis, "routeLengthMeters"),
                    percent_route_inside=opt_float(analysis, "percentRouteInside"),
                    bearing_at_closest_point=opt_float(analysis, "bearingAtClosestPoint"),
                    resource=resource,
                )
                for analysis, resource in matches
            )
        )


class Interpreters:
    """The interpreters of the analyses the SDK supports.

    Fields the API adds later are ignored here and stay readable in
    :attr:`OperationResult.value <gonexar.result.OperationResult.value>` and
    :attr:`Resource.fields <gonexar.result.Resource.fields>`.
    """

    CAR_REGULATORY_ASSESSMENT: Final[Interpreter[CarRegulatoryResult]] = _CarRegulatoryInterpreter()
    """Reads CAR_REGULATORY_ASSESSMENT."""

    LOCATION_INTERSECTS: Final[Interpreter[LocationIntersectsResult]] = (
        _LocationIntersectsInterpreter()
    )
    """Reads LOCATION_INTERSECTS."""

    LOCATION_PROXIMITY: Final[Interpreter[LocationProximityResult]] = (
        _LocationProximityInterpreter()
    )
    """Reads LOCATION_PROXIMITY."""

    ROUTE_INTERSECTS: Final[Interpreter[RouteIntersectsResult]] = _RouteIntersectsInterpreter()
    """Reads ROUTE_INTERSECTS."""
