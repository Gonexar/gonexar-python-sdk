from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from typing import Any


class AnalysisRequest:
    """What the client asks the API to analyze in one call.

    The API runs every operation or none: a failing operation fails the whole request.
    """

    def __init__(self, *operations: Operation) -> None:
        if not operations:
            raise ValueError("An analysis request needs at least one operation.")
        self.operations = operations

    def to_json(self) -> dict[str, Any]:
        return {"operations": [operation.to_json() for operation in self.operations]}

    def __repr__(self) -> str:
        return f"AnalysisRequest(operations={self.operations!r})"


@dataclass(frozen=True)
class Operation:
    """One operation of a request, in the API's own terms.

    ``name`` is the operation as the catalog names it (see
    :class:`~gonexar.request.OperationNames`); ``input`` and ``selection`` are sent as given, so
    an operation the SDK has no builder for can still be sent. The builders in
    :class:`~gonexar.request.Operations` fill these fields for the analyses the SDK supports.
    """

    name: str
    input: Mapping[str, Any]
    selection: Mapping[str, Any] | None = None
    configuration: ResultConfiguration | None = None
    enrichments: Sequence[Enrichment] = ()

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Operation name must not be blank.")
        # Copies: changing the caller's objects afterwards does not change this operation.
        object.__setattr__(self, "input", deepcopy(dict(self.input)))
        if self.selection is not None:
            object.__setattr__(self, "selection", deepcopy(dict(self.selection)))
        object.__setattr__(self, "enrichments", tuple(self.enrichments))

    def to_json(self) -> dict[str, Any]:
        body: dict[str, Any] = {"name": self.name, "input": deepcopy(self.input)}
        if self.selection is not None:
            body["selection"] = deepcopy(self.selection)
        if self.configuration is not None:
            body["configuration"] = self.configuration.to_json()
        if self.enrichments:
            body["enrichments"] = [enrichment.to_json() for enrichment in self.enrichments]
        return body


@dataclass(frozen=True)
class ResultConfiguration:
    """What each match carries besides its identity, in the operations that support it.

    CAR_REGULATORY_ASSESSMENT accepts it but never returns geometry or metadata.
    """

    include_geometry: bool = False
    include_metadata: bool = False

    def to_json(self) -> dict[str, Any]:
        return {
            "includeGeometry": self.include_geometry,
            "includeMetadata": self.include_metadata,
        }


@dataclass(frozen=True)
class Enrichment:
    """A measurement the API adds to each match, in the operations that support it.

    ``name`` is one of :class:`~gonexar.request.EnrichmentNames` and ``unit`` one of
    :class:`~gonexar.request.MeasurementUnits`. A ``unit`` of None uses the
    API's default. CAR_REGULATORY_ASSESSMENT supports no enrichment.
    """

    name: str
    unit: str | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Enrichment name must not be blank.")

    def to_json(self) -> dict[str, Any]:
        body: dict[str, Any] = {"name": self.name}
        if self.unit is not None:
            body["parameters"] = {"unit": self.unit}
        return body
