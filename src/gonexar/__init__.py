"""Gonexar SDK for Python.

Call :meth:`Gonexar.initialize` once, then :meth:`Gonexar.analyze` for each analysis.
"""

from gonexar._internal.version import __version__
from gonexar.config import GonexarConfig
from gonexar.error import (
    GonexarError,
    InterpretationError,
    InvalidApiKeyError,
    InvalidRequestError,
    NetworkError,
    PlanRestrictionError,
    RateLimitedError,
    ServerError,
)
from gonexar.http_log_level import HttpLogLevel
from gonexar.request import (
    AnalysisRequest,
    Enrichment,
    Geometry,
    MultiPolygon,
    MultiResourceSelection,
    Operation,
    OperationNames,
    Operations,
    Point,
    Polygon,
    ResourceTypes,
    ResultConfiguration,
    Selection,
)
from gonexar.result import (
    AnalysisResult,
    CarRegulatoryMatch,
    CarRegulatoryResult,
    ConservationUnit,
    Embargo,
    IndigenousLand,
    Interpreter,
    Interpreters,
    OperationResult,
    Resource,
)
from gonexar.sdk import Gonexar

__all__ = [
    "AnalysisRequest",
    "AnalysisResult",
    "CarRegulatoryMatch",
    "CarRegulatoryResult",
    "ConservationUnit",
    "Embargo",
    "Enrichment",
    "Geometry",
    "Gonexar",
    "GonexarConfig",
    "GonexarError",
    "HttpLogLevel",
    "IndigenousLand",
    "InterpretationError",
    "Interpreter",
    "Interpreters",
    "InvalidApiKeyError",
    "InvalidRequestError",
    "MultiPolygon",
    "MultiResourceSelection",
    "NetworkError",
    "Operation",
    "OperationNames",
    "OperationResult",
    "Operations",
    "PlanRestrictionError",
    "Point",
    "Polygon",
    "RateLimitedError",
    "Resource",
    "ResourceTypes",
    "ResultConfiguration",
    "Selection",
    "ServerError",
    "__version__",
]
