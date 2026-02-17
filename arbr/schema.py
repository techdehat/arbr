"""JSON Schema definitions for ARBR file validation.

Schemas are defined as Python dicts and also written as standalone .json files
in the ``schemas/`` directory for external tooling.
"""

from __future__ import annotations

from typing import Any

import jsonschema

# --------------------------------------------------------------------------- #
# Schemas
# --------------------------------------------------------------------------- #

MANIFEST_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ARBR Manifest",
    "type": "object",
    "required": ["title", "version", "arbr_schema_version", "created_by", "created_at"],
    "properties": {
        "title": {"type": "string", "minLength": 1},
        "version": {"type": "string"},
        "arbr_schema_version": {"type": "string"},
        "created_by": {"type": "string"},
        "created_at": {"type": "string", "format": "date-time"},
        "updated_at": {"type": ["string", "null"], "format": "date-time"},
        "description": {"type": ["string", "null"]},
        "tags": {"type": "array", "items": {"type": "string"}},
        "insight_count": {"type": "integer", "minimum": 0},
        "recommendation_count": {"type": "integer", "minimum": 0},
    },
    "additionalProperties": False,
}

INSIGHT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ARBR Insight",
    "type": "object",
    "required": ["id", "type", "severity"],
    "properties": {
        "id": {"type": "string"},
        "type": {"type": "string"},
        "severity": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
        "finding": {"type": "object"},
        "product": {
            "type": ["object", "null"],
            "properties": {
                "sku": {"type": "string"},
                "name": {"type": "string"},
                "category": {"type": ["string", "null"]},
            },
        },
        "context": {
            "type": ["object", "null"],
            "properties": {
                "trigger": {"type": "string"},
                "timestamp": {"type": "string", "format": "date-time"},
                "details": {"type": ["object", "null"]},
            },
        },
        "metrics": {"type": "array"},
        "description": {"type": ["string", "null"]},
    },
    "additionalProperties": False,
}

RECOMMENDATION_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ARBR Recommendation",
    "type": "object",
    "required": ["id", "priority", "action_type", "action"],
    "properties": {
        "id": {"type": "string"},
        "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
        "action_type": {"type": "string"},
        "action": {"type": "string"},
        "product_sku": {"type": ["string", "null"]},
        "product_name": {"type": ["string", "null"]},
        "current_price": {
            "type": ["object", "null"],
            "properties": {
                "amount": {"type": "number"},
                "currency": {"type": "string"},
            },
        },
        "new_price": {
            "type": ["object", "null"],
            "properties": {
                "amount": {"type": "number"},
                "currency": {"type": "string"},
            },
        },
        "reasoning": {"type": "string"},
        "constraints": {"type": "object"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "confidence_basis": {"type": "string"},
        "expected_impact": {"type": "object"},
    },
    "additionalProperties": False,
}

DATA_SOURCE_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ARBR Data Source",
    "type": "object",
    "required": ["id", "type", "name"],
    "properties": {
        "id": {"type": "string"},
        "type": {"type": "string"},
        "name": {"type": "string"},
        "connection": {"type": ["string", "null"]},
        "query_timestamp": {"type": "string", "format": "date-time"},
        "freshness_seconds": {"type": ["integer", "null"]},
        "description": {"type": ["string", "null"]},
    },
    "additionalProperties": False,
}

TRUST_SIGNAL_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ARBR Trust Signal",
    "type": "object",
    "required": ["confidence_score"],
    "properties": {
        "confidence_score": {"type": "number", "minimum": 0, "maximum": 1},
        "data_quality_score": {"type": "number", "minimum": 0, "maximum": 1},
        "validation_results": {"type": "array", "items": {"type": "string"}},
        "methodology": {"type": ["string", "null"]},
    },
    "additionalProperties": False,
}


# --------------------------------------------------------------------------- #
# Registry & helpers
# --------------------------------------------------------------------------- #

SCHEMAS: dict[str, dict[str, Any]] = {
    "manifest": MANIFEST_SCHEMA,
    "insight": INSIGHT_SCHEMA,
    "recommendation": RECOMMENDATION_SCHEMA,
    "data_source": DATA_SOURCE_SCHEMA,
    "trust_signal": TRUST_SIGNAL_SCHEMA,
}


def validate_against_schema(
    data: dict[str, Any],
    schema_name: str,
) -> list[str]:
    """Validate *data* against the named schema.

    Returns a list of validation error messages (empty == valid).
    """
    schema = SCHEMAS.get(schema_name)
    if schema is None:
        return [f"Unknown schema: {schema_name}"]

    validator = jsonschema.Draft202012Validator(schema)
    return [err.message for err in validator.iter_errors(data)]
