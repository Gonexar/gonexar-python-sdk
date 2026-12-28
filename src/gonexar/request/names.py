"""The API's own names, as plain strings.

The public surface does not depend on a closed enum, so a value the catalog adds can be sent
before the SDK lists it here.
"""

from typing import Final


class OperationNames:
    """Operations the SDK has builders and interpreters for."""

    CAR_REGULATORY_ASSESSMENT: Final = "CAR_REGULATORY_ASSESSMENT"
    LOCATION_INTERSECTS: Final = "LOCATION_INTERSECTS"
    LOCATION_PROXIMITY: Final = "LOCATION_PROXIMITY"
    ROUTE_INTERSECTS: Final = "ROUTE_INTERSECTS"


class ResourceTypes:
    """Resources a match can come from (:attr:`gonexar.result.Resource.type`)."""

    AREA: Final = "AREA"
    CONSERVATION_UNITY_BR: Final = "CONSERVATION_UNITY_BR"
    EMBARGOS_ICMBIO: Final = "EMBARGOS_ICMBIO"
    INDIGENOUS_LANDS_BR: Final = "INDIGENOUS_LANDS_BR"
    PRISON: Final = "PRISON"
    SIGEF: Final = "SIGEF"

    UNKNOWN: Final = "UNKNOWN"
    """Not an API name: a record of a resource this version of the SDK does not recognize."""


class EnrichmentNames:
    """Enrichments of the location and route analyses (:attr:`Enrichment.name`)."""

    AREA: Final = "AREA"
    PERIMETER: Final = "PERIMETER"


class MeasurementUnits:
    """Units of an enrichment: AREA takes the square ones, PERIMETER the linear ones."""

    METER: Final = "METER"
    KILOMETER: Final = "KILOMETER"
    SQUARE_METER: Final = "SQUARE_METER"
    SQUARE_KILOMETER: Final = "SQUARE_KILOMETER"


class AreaClassifications:
    """Values of ``AreaSelection.classifications``."""

    MILITARY: Final = "MILITARY"
    LAW_ENFORCEMENT: Final = "LAW_ENFORCEMENT"
    CORRECTIONAL_FACILITY: Final = "CORRECTIONAL_FACILITY"
    CRITICAL_INFRASTRUCTURE: Final = "CRITICAL_INFRASTRUCTURE"
    SECURITY_FACILITY: Final = "SECURITY_FACILITY"
    ENVIRONMENTAL_PROTECTION: Final = "ENVIRONMENTAL_PROTECTION"
    CONSERVATION: Final = "CONSERVATION"
    FOREST: Final = "FOREST"
    WATER_PROTECTION: Final = "WATER_PROTECTION"
    TRANSPORT_INFRASTRUCTURE: Final = "TRANSPORT_INFRASTRUCTURE"
    ENERGY_INFRASTRUCTURE: Final = "ENERGY_INFRASTRUCTURE"
    TELECOMMUNICATION_INFRASTRUCTURE: Final = "TELECOMMUNICATION_INFRASTRUCTURE"
    WATER_INFRASTRUCTURE: Final = "WATER_INFRASTRUCTURE"
    RESIDENTIAL: Final = "RESIDENTIAL"
    COMMERCIAL: Final = "COMMERCIAL"
    INDUSTRIAL: Final = "INDUSTRIAL"
    INSTITUTIONAL: Final = "INSTITUTIONAL"
    RURAL: Final = "RURAL"
    HEALTHCARE: Final = "HEALTHCARE"
    EDUCATIONAL: Final = "EDUCATIONAL"
    CULTURAL: Final = "CULTURAL"
    RECREATIONAL: Final = "RECREATIONAL"
    DISASTER_AFFECTED: Final = "DISASTER_AFFECTED"
    HAZARDOUS_MATERIAL: Final = "HAZARDOUS_MATERIAL"
    CONSTRUCTION: Final = "CONSTRUCTION"
    GENERAL: Final = "GENERAL"
    UNCLASSIFIED: Final = "UNCLASSIFIED"


class AreaOwnerships:
    """Values of ``AreaSelection.ownerships``."""

    FEDERAL_GOVERNMENT: Final = "FEDERAL_GOVERNMENT"
    STATE_GOVERNMENT: Final = "STATE_GOVERNMENT"
    MUNICIPAL_GOVERNMENT: Final = "MUNICIPAL_GOVERNMENT"
    OTHER_PUBLIC_ENTITY: Final = "OTHER_PUBLIC_ENTITY"
    PRIVATE: Final = "PRIVATE"
    COMMUNITY: Final = "COMMUNITY"
    PUBLIC_PRIVATE: Final = "PUBLIC_PRIVATE"
    NON_GOVERNMENTAL_ORGANIZATION: Final = "NON_GOVERNMENTAL_ORGANIZATION"
    INTERNATIONAL_ORGANIZATION: Final = "INTERNATIONAL_ORGANIZATION"
    SHARED: Final = "SHARED"
    UNCLASSIFIED: Final = "UNCLASSIFIED"
    UNKNOWN: Final = "UNKNOWN"


class PrisonEstablishmentTypes:
    """Values of ``PrisonSelection.establishment_types``."""

    PROVISIONAL_DETENTION: Final = "PROVISIONAL_DETENTION"
    CLOSED_REGIME: Final = "CLOSED_REGIME"
    SEMI_OPEN_REGIME: Final = "SEMI_OPEN_REGIME"
    OPEN_REGIME: Final = "OPEN_REGIME"
    SECURITY_MEASURE: Final = "SECURITY_MEASURE"
    MULTIPLE_REGIMES: Final = "MULTIPLE_REGIMES"
    CRIMINOLOGICAL_EXAMINATION: Final = "CRIMINOLOGICAL_EXAMINATION"
    PATRONAGE: Final = "PATRONAGE"
    OTHER: Final = "OTHER"


class PrisonTargetSexes:
    """Values of ``PrisonSelection.target_sexes``."""

    MALE: Final = "MALE"
    FEMALE: Final = "FEMALE"
    MIXED: Final = "MIXED"
