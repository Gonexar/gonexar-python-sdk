"""The API's own names, as plain strings.

The public surface does not depend on a closed enum, so a value the catalog adds can be sent
before the SDK lists it here.
"""

from typing import Final


class OperationNames:
    """Operations the SDK has builders and interpreters for."""

    CAR_REGULATORY_ASSESSMENT: Final = "CAR_REGULATORY_ASSESSMENT"


class ResourceTypes:
    """Resources a match can come from (:attr:`gonexar.result.Resource.type`)."""

    CONSERVATION_UNITY_BR: Final = "CONSERVATION_UNITY_BR"
    EMBARGOS_ICMBIO: Final = "EMBARGOS_ICMBIO"
    INDIGENOUS_LANDS_BR: Final = "INDIGENOUS_LANDS_BR"
