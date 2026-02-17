"""ARBR — Agent-Readable Business Reports.

Public API surface:

    from arbr import ARBRWriter, ARBRReader, ARBRValidator
    from arbr import Insight, Recommendation, Metric, DataSource, TrustSignal
"""

from arbr.models import (
    ARBRManifest,
    DataSource,
    GapDirection,
    Insight,
    InsightContext,
    Metric,
    MoneyAmount,
    Priority,
    ProductContext,
    Recommendation,
    RecommendationConstraints,
    Severity,
    TrustSignal,
)
from arbr.reader import ARBRReader, ARBRReadError
from arbr.validator import ARBRValidator, ValidationResult
from arbr.writer import ARBRWriter

__all__ = [
    # Core classes
    "ARBRWriter",
    "ARBRReader",
    "ARBRValidator",
    # Models
    "Insight",
    "Recommendation",
    "Metric",
    "DataSource",
    "TrustSignal",
    "ARBRManifest",
    "MoneyAmount",
    "ProductContext",
    "InsightContext",
    "RecommendationConstraints",
    "ValidationResult",
    "ARBRReadError",
    # Enums
    "Severity",
    "Priority",
    "GapDirection",
]

__version__ = "0.1.0"
