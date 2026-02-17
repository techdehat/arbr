# ARBR Format Specification v0.1.0

## Overview

ARBR (Agent-Readable Business Reports) is a file format designed to package business intelligence insights into machine-readable, agent-actionable containers. An `.arbr` file is a ZIP archive containing structured JSON documents with optional cryptographic signatures.

## File Structure

```
.arbr file (ZIP container):
├── manifest.json              # Required — metadata, version, schema
├── insights/
│   ├── structured.json        # Required — machine-readable findings
│   └── metrics.json           # Required — KPIs, trends, anomalies
├── actions/
│   ├── recommendations.json   # Required — suggested actions
│   └── constraints.json       # Required — guardrails
├── provenance/
│   ├── sources.json           # Required — data lineage
│   └── signatures.json        # Optional — Ed25519 cryptographic proof
├── trust/
│   └── confidence.json        # Required — quality scores
└── human/                     # Optional
    └── summary.md             # Human-readable summary
```

## Manifest

The `manifest.json` file contains top-level metadata:

| Field | Type | Required | Description |
|---|---|---|---|
| `title` | string | ✅ | Report title |
| `version` | string | ✅ | Report version |
| `arbr_schema_version` | string | ✅ | Schema version (e.g., "0.1.0") |
| `created_by` | string | ✅ | Creator identity |
| `created_at` | datetime | ✅ | Creation timestamp (ISO 8601) |
| `updated_at` | datetime | ❌ | Last update timestamp |
| `description` | string | ❌ | Report description |
| `tags` | string[] | ❌ | Categorization tags |
| `insight_count` | integer | ❌ | Number of insights |
| `recommendation_count` | integer | ❌ | Number of recommendations |

## Insights

Each insight in `insights/structured.json` represents a single finding:

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | ✅ | Unique identifier |
| `type` | string | ✅ | Insight type (e.g., "price_gap_alert") |
| `severity` | enum | ✅ | low, medium, high, critical |
| `finding` | object | ❌ | Structured finding data |
| `product` | object | ❌ | Product context (sku, name, category) |
| `context` | object | ❌ | Trigger and timestamp |
| `metrics` | array | ❌ | Related metrics |
| `description` | string | ❌ | Human-readable description |

## Recommendations

Each recommendation in `actions/recommendations.json`:

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | ✅ | Unique identifier |
| `priority` | enum | ✅ | low, medium, high, critical |
| `action_type` | string | ✅ | Action category |
| `action` | string | ✅ | Specific action verb |
| `constraints` | object | ❌ | Min/max price, margin, approval rules |
| `confidence` | float | ❌ | 0.0–1.0 confidence score |
| `expected_impact` | object | ❌ | Projected outcome |

### Auto-execution Rules

A recommendation is auto-executable when:
1. `constraints.approval_required` is `false`
2. `confidence` ≥ 0.7
3. Price is within `constraints.min_price` / `constraints.max_price` bounds

## Cryptographic Signing

ARBR files use **Ed25519** signatures:

1. All ZIP entries (excluding `provenance/signatures.json`) are serialized
2. SHA-256 hash of the unsigned ZIP bytes is computed
3. The hash is signed with an Ed25519 private key
4. Signature record is stored in `provenance/signatures.json`

**Signature record fields:**

| Field | Type | Description |
|---|---|---|
| `algorithm` | string | "Ed25519" |
| `public_key` | hex string | Public key bytes |
| `content_hash` | hex string | SHA-256 of unsigned content |
| `signature` | hex string | Ed25519 signature |
| `signed_at` | datetime | Signing timestamp |

## Trust Signals

`trust/confidence.json` contains quality assessment:

| Field | Type | Required | Description |
|---|---|---|---|
| `confidence_score` | float | ✅ | Overall confidence (0.0–1.0) |
| `data_quality_score` | float | ❌ | Data quality (0.0–1.0) |
| `validation_results` | string[] | ❌ | Validation check results |
| `methodology` | string | ❌ | Analysis methodology |

## MIME Type

Recommended: `application/vnd.arbr+zip`

## Versioning

The `arbr_schema_version` in the manifest follows semantic versioning. Readers should check this field and reject files with incompatible major versions.
