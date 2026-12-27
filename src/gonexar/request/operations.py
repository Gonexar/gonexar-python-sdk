from __future__ import annotations

from gonexar.request.analysis_request import Operation
from gonexar.request.geometry import MultiPolygon, Polygon
from gonexar.request.names import OperationNames
from gonexar.request.selection import MultiResourceSelection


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
