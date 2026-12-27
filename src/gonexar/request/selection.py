from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class Selection(ABC):
    """Which resource an operation analyzes and which of its records count."""

    @abstractmethod
    def to_json(self) -> dict[str, Any]: ...


@dataclass(frozen=True)
class MultiResourceSelection(Selection):
    """The resources are chosen by the analysis itself, so there are no filters."""

    def to_json(self) -> dict[str, Any]:
        return {"resource": "MULTI_RESOURCE"}
