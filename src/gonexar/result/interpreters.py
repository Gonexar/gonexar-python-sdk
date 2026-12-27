from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Final

from gonexar._internal.json_read import opt_float, opt_str
from gonexar.error import InterpretationError
from gonexar.request.names import OperationNames
from gonexar.result.analysis_result import Interpreter, OperationResult
from gonexar.result.resource import Resource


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


class Interpreters:
    """The interpreters of the analyses the SDK supports.

    Fields the API adds later are ignored here and stay readable in
    :attr:`OperationResult.value <gonexar.result.OperationResult.value>` and
    :attr:`Resource.fields <gonexar.result.Resource.fields>`.
    """

    CAR_REGULATORY_ASSESSMENT: Final[Interpreter[CarRegulatoryResult]] = _CarRegulatoryInterpreter()
    """Reads CAR_REGULATORY_ASSESSMENT."""
