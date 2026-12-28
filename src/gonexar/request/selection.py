"""Which resource an operation analyzes and which of its records count.

Filter values are the API's own strings, so a value added to the catalog works without a new SDK
release. Values of one filter are alternatives; different filters add up.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Collection
from dataclasses import dataclass, fields
from typing import Any, ClassVar

from gonexar.request.names import ResourceTypes


class Selection(ABC):
    """Which resource an operation analyzes and which of its records count."""

    @abstractmethod
    def to_json(self) -> dict[str, Any]: ...


@dataclass(frozen=True)
class MultiResourceSelection(Selection):
    """The resources are chosen by the analysis itself, so there are no filters."""

    def to_json(self) -> dict[str, Any]:
        return {"resource": "MULTI_RESOURCE"}


@dataclass(frozen=True)
class _FilteredSelection(Selection):
    """A resource whose dataclass fields are its filters, named as the API's in snake_case."""

    _resource: ClassVar[str]
    _filter_required: ClassVar[bool] = False

    def __post_init__(self) -> None:
        for name, values in self._filters().items():
            # A lone string is a collection of characters, which the API would refuse.
            if isinstance(values, str):
                raise TypeError(f"{name} must be a collection of strings, was {values!r}.")
            object.__setattr__(self, name, tuple(dict.fromkeys(values)))
        if self._filter_required and not any(self._filters().values()):
            raise ValueError(
                f"{type(self).__name__} needs at least one filter: {', '.join(self._filters())}."
            )

    def to_json(self) -> dict[str, Any]:
        filters = {_camel_case(name): list(values) for name, values in self._filters().items()}
        return {"resource": self._resource, **{k: v for k, v in filters.items() if v}}

    def _filters(self) -> dict[str, Collection[str]]:
        return {field.name: getattr(self, field.name) for field in fields(self)}


def _camel_case(name: str) -> str:
    first, *others = name.split("_")
    return first + "".join(word.capitalize() for word in others)


@dataclass(frozen=True)
class AreaSelection(_FilteredSelection):
    """Classified areas. The API requires at least one filter.

    See :class:`~gonexar.request.AreaClassifications` and
    :class:`~gonexar.request.AreaOwnerships`.
    """

    _resource = ResourceTypes.AREA
    _filter_required = True

    classifications: Collection[str] = ()
    ownerships: Collection[str] = ()


@dataclass(frozen=True)
class PrisonSelection(_FilteredSelection):
    """Prisons, optionally filtered.

    See :class:`~gonexar.request.PrisonEstablishmentTypes` and
    :class:`~gonexar.request.PrisonTargetSexes`.
    """

    _resource = ResourceTypes.PRISON

    establishment_types: Collection[str] = ()
    target_sexes: Collection[str] = ()


@dataclass(frozen=True)
class ConservationUnitSelection(_FilteredSelection):
    """Conservation units, optionally filtered.

    Values are spelled as in the CNUC registry (``Proteção Integral``) and match the whole text
    of the field: a unit in more than one state only matches its complete ``uf``.
    """

    _resource = ResourceTypes.CONSERVATION_UNITY_BR

    ufs: Collection[str] = ()
    esferas: Collection[str] = ()
    grupos: Collection[str] = ()
    categorias: Collection[str] = ()


@dataclass(frozen=True)
class EmbargoSelection(_FilteredSelection):
    """ICMBio embargoes, optionally filtered.

    Values are spelled as ICMBio publishes them and match the whole text of the field. Years are
    text (``"2023"``).
    """

    _resource = ResourceTypes.EMBARGOS_ICMBIO

    ufs: Collection[str] = ()
    anos: Collection[str] = ()
    tipos_infracao: Collection[str] = ()
    origens: Collection[str] = ()


@dataclass(frozen=True)
class IndigenousLandSelection(_FilteredSelection):
    """Indigenous lands, optionally filtered.

    Values are spelled as FUNAI publishes them (``Regularizada``) and match the whole text of the
    field: a land in more than one state only matches its complete ``ufSigla``.
    """

    _resource = ResourceTypes.INDIGENOUS_LANDS_BR

    ufs: Collection[str] = ()
    etnias: Collection[str] = ()
    fases: Collection[str] = ()
    modalidades: Collection[str] = ()


@dataclass(frozen=True)
class SigefSelection(_FilteredSelection):
    """Parcels certified in INCRA's SIGEF. The API requires at least one filter.

    ``naturezas`` and ``situacoes`` take the public text (``PARTICULAR``, ``IMOVEL REGISTRADO``);
    ``statuses`` and ``tipos_envio`` are spelled as in the source.
    """

    _resource = ResourceTypes.SIGEF
    _filter_required = True

    naturezas: Collection[str] = ()
    situacoes: Collection[str] = ()
    statuses: Collection[str] = ()
    tipos_envio: Collection[str] = ()
