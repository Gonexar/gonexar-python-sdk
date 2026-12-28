from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from gonexar.error import InterpretationError

T = TypeVar("T")
T_co = TypeVar("T_co", covariant=True)


@dataclass(frozen=True)
class AnalysisResult:
    """The API's answer to one request."""

    request_id: str | None
    """The id the API gave this request (``X-Request-Id``). Quote it to support."""

    client_request_id: str | None
    """The id the client sent (``X-Client-Request-Id``), as echoed back."""

    results: Sequence[OperationResult]
    """One entry per operation, in the order they were sent."""

    def result_of(self, operation: str) -> OperationResult | None:
        """The first result of ``operation``, or None if the request had no such operation."""
        return next((result for result in self.results if result.operation == operation), None)


@dataclass(frozen=True)
class OperationResult:
    """One operation's answer, as the API sent it.

    ``value`` is kept raw so a field the API adds reaches the client without an SDK release;
    :meth:`interpret` turns it into typed results.
    """

    operation: str
    """The operation's name, such as ``CAR_REGULATORY_ASSESSMENT``."""

    value: Any
    """The operation's own answer, as decoded JSON."""

    enrichments: Mapping[str, Any]
    """Each requested enrichment by name, as decoded JSON."""

    def interpret(self, interpreter: Interpreter[T]) -> T:
        """Read this result with ``interpreter``.

        :raises InterpretationError: if the interpreter is for another operation or the value
            does not have the expected shape.
        """
        if interpreter.operation != self.operation:
            raise InterpretationError(
                f"Interpreter for {interpreter.operation} cannot read a {self.operation} result."
            )
        return interpreter.interpret(self)


class Interpreter(ABC, Generic[T_co]):
    """Reads an :class:`OperationResult` of one operation into a typed model.

    The SDK ships one per supported analysis in :class:`~gonexar.result.Interpreters`; a client
    can write its own for any operation.
    """

    operation: str
    """The operation this interpreter reads, such as ``CAR_REGULATORY_ASSESSMENT``."""

    @abstractmethod
    def interpret(self, result: OperationResult) -> T_co: ...
