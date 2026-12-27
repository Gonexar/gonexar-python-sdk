from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass


class Geometry(ABC):
    """A geometry the SDK sends to the API as WKT. Coordinates are WGS 84 degrees."""

    @abstractmethod
    def to_wkt(self) -> str:
        """The geometry in WKT, longitude first, as the API reads it."""


@dataclass(frozen=True)
class Point(Geometry):
    """A single position. In WKT, ``POINT(longitude latitude)``."""

    latitude: float
    longitude: float

    def __post_init__(self) -> None:
        if not -90.0 <= self.latitude <= 90.0:
            raise ValueError(f"Latitude must be between -90 and 90, was {self.latitude}.")
        if not -180.0 <= self.longitude <= 180.0:
            raise ValueError(f"Longitude must be between -180 and 180, was {self.longitude}.")

    def to_wkt(self) -> str:
        return f"POINT({_coordinates(self)})"


@dataclass(frozen=True)
class Polygon(Geometry):
    """A polygon: an exterior ring and, optionally, the holes inside it.

    Each ring needs at least three different points. A ring whose last point is not the first
    one is closed automatically.
    """

    exterior: Sequence[Point]
    holes: Sequence[Sequence[Point]] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "exterior", _closed_ring(self.exterior))
        object.__setattr__(self, "holes", tuple(_closed_ring(hole) for hole in self.holes))

    def to_wkt(self) -> str:
        return f"POLYGON{self._rings()}"

    def _rings(self) -> str:
        rings = (self.exterior, *self.holes)
        return "(" + ", ".join(f"({', '.join(map(_coordinates, ring))})" for ring in rings) + ")"


@dataclass(frozen=True)
class MultiPolygon(Geometry):
    """One or more polygons analyzed as a single geometry, such as a property split in parts."""

    polygons: Sequence[Polygon]

    def __post_init__(self) -> None:
        object.__setattr__(self, "polygons", tuple(self.polygons))
        if not self.polygons:
            raise ValueError("A multipolygon needs at least one polygon.")

    def to_wkt(self) -> str:
        return f"MULTIPOLYGON({', '.join(polygon._rings() for polygon in self.polygons)})"


def _closed_ring(points: Sequence[Point]) -> tuple[Point, ...]:
    ring = tuple(points)
    # Compared as they are sent, so points that only differ past the 7th decimal count as one.
    if len({_coordinates(point) for point in ring}) < 3:
        raise ValueError("Every ring of a polygon needs at least three different points.")
    return ring if ring[0] == ring[-1] else (*ring, ring[0])


def _coordinates(point: Point) -> str:
    return f"{_format(point.longitude)} {_format(point.latitude)}"


def _format(value: float) -> str:
    """Plain decimal notation: ``str(float)`` switches to exponents for small values."""
    text = f"{value:.7f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text
