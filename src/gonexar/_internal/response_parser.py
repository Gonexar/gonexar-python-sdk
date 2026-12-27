from __future__ import annotations

import json
from typing import Any

from gonexar.error import InterpretationError
from gonexar.result.analysis_result import AnalysisResult, OperationResult


def parse_response(
    body: bytes, request_id: str | None, client_request_id: str | None
) -> AnalysisResult:
    """Read the envelope ``{results: [{operation, value, enrichments}]}`` and nothing deeper.

    ``value`` stays raw until an interpreter reads it.
    """
    try:
        root = json.loads(body)
    except ValueError as error:
        raise InterpretationError("The gateway answer is not JSON.") from error
    results = root.get("results") if isinstance(root, dict) else None
    if not isinstance(results, list):
        raise InterpretationError("The gateway answer has no results list.")

    return AnalysisResult(
        request_id=request_id,
        client_request_id=client_request_id,
        results=tuple(_operation_result(index, item) for index, item in enumerate(results)),
    )


def _operation_result(index: int, item: Any) -> OperationResult:
    if not isinstance(item, dict):
        raise InterpretationError(f"Result {index} is not an object.")
    operation = item.get("operation")
    if not isinstance(operation, str):
        raise InterpretationError(f"Result {index} has no operation name.")
    if "value" not in item:
        raise InterpretationError(f"Result {index} ({operation}) has no value.")
    enrichments = item.get("enrichments")
    if enrichments is not None and not isinstance(enrichments, dict):
        raise InterpretationError(f"Result {index} ({operation}) enrichments is not an object.")
    return OperationResult(
        operation=operation,
        value=item["value"],
        enrichments=enrichments or {},
    )
