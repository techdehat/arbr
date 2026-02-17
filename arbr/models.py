"""Pydantic data models for the ARBR file format.

All structured data within an .arbr file is represented by these models,
enabling rich validation, serialization, and type safety.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------- #
# Enums
# --------------------------------------------------------------------------- #

class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class GapDirection(str, Enum):
    ABOVE_MARKET = "above_market"
    BELOW_MARKET = "below_market"
    AT_MARKET = "at_market"


# --------------------------------------------------------------------------- #
# Value Objects
# --------------------------------------------------------------------------- #

class MoneyAmount(BaseModel):
    """Monetary value with currency."""
    amount: float
    currency: str = "USD"


class PriceGap(BaseModel):
    """Gap between current price and market reference."""
    absolute: float
    percentage: float
    direction: GapDirection


class ProductContext(BaseModel):
    """Product identification context."""
    sku: str
    name: str
    category: str | None = None


class InsightContext(BaseModel):
    """Contextual information about what triggered an insight."""
    trigger: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: dict[str, Any] | None = None


# --------------------------------------------------------------------------- #
# Core Models
# --------------------------------------------------------------------------- #

class Metric(BaseModel):
    """A measurable business metric with change tracking."""
    name: str
    value: float
    unit: str = ""
    change: float | None = None
    change_period: str | None = None
    comparison: str | None = None


class DataSource(BaseModel):
    """Provenance information for a data source."""
    id: str = Field(default_factory=lambda: f"src_{uuid.uuid4().hex[:8]}")
    type: str  # e.g. "database", "api", "csv", "bi_tool"
    name: str
    connection: str | None = None
    query_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    freshness_seconds: int | None = None
    description: str | None = None


class TrustSignal(BaseModel):
    """Trust and quality assessment for the report data."""
    confidence_score: float = Field(ge=0.0, le=1.0)
    data_quality_score: float = Field(ge=0.0, le=1.0, default=1.0)
    validation_results: list[str] = Field(default_factory=list)
    methodology: str | None = None


class Insight(BaseModel):
    """A single business insight extracted from data analysis."""
    id: str = Field(default_factory=lambda: f"insight_{uuid.uuid4().hex[:8]}")
    type: str  # e.g. "price_gap_alert", "trend", "anomaly"
    severity: Severity = Severity.MEDIUM
    finding: dict[str, Any] = Field(default_factory=dict)
    product: ProductContext | None = None
    context: InsightContext | None = None
    metrics: list[Metric] = Field(default_factory=list)
    description: str | None = None


class RecommendationConstraints(BaseModel):
    """Guardrails for a recommendation."""
    min_price: float | None = None
    max_price: float | None = None
    min_margin_percent: float | None = None
    max_margin_percent: float | None = None
    approval_required: bool = False
    custom: dict[str, Any] = Field(default_factory=dict)


class Recommendation(BaseModel):
    """An actionable recommendation derived from insights."""
    id: str = Field(default_factory=lambda: f"action_{uuid.uuid4().hex[:8]}")
    priority: Priority = Priority.MEDIUM
    action_type: str  # e.g. "price_adjustment", "restock", "alert"
    action: str  # e.g. "reduce_price", "increase_inventory"
    product_sku: str | None = None
    product_name: str | None = None
    current_price: MoneyAmount | None = None
    new_price: MoneyAmount | None = None
    reasoning: str = ""
    constraints: RecommendationConstraints = Field(
        default_factory=RecommendationConstraints
    )
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    confidence_basis: str = "model"
    expected_impact: dict[str, Any] = Field(default_factory=dict)

    def is_auto_executable(self) -> bool:
        """Check whether this recommendation can be executed without approval."""
        if self.constraints.approval_required:
            return False
        if self.confidence < 0.7:
            return False
        # Verify price is within guardrails
        if self.new_price and self.constraints.min_price is not None:
            if self.new_price.amount < self.constraints.min_price:
                return False
        if self.new_price and self.constraints.max_price is not None:
            if self.new_price.amount > self.constraints.max_price:
                return False
        return True


class ARBRManifest(BaseModel):
    """Top-level manifest metadata for an ARBR file."""
    title: str = "Untitled Report"
    version: str = "1.0"
    arbr_schema_version: str = "0.1.0"
    created_by: str = "arbr-python-sdk"
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime | None = None
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    insight_count: int = 0
    recommendation_count: int = 0
