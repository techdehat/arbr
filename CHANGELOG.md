# Changelog

All notable changes to ARBR will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-02-16

### Added
- **Core Library** (`arbr/`)
  - `ARBRWriter` — create and sign `.arbr` files with Ed25519
  - `ARBRReader` — load, parse, and query `.arbr` files
  - `ARBRValidator` — validate signatures, schemas, freshness, and confidence
  - Pydantic v2 data models: `Insight`, `Recommendation`, `Metric`, `DataSource`, `TrustSignal`
  - JSON Schema definitions for all entities
- **CLI** (`cli/arbr_cli.py`)
  - Commands: `validate`, `view`, `extract`, `to-markdown`, `create`, `sign`
- **Pricing Agent Example** (`examples/pricing_agent/`)
  - Mock data generator (10 products, 5 competitors)
  - Report generator using ARBRWriter
  - Autonomous pricing agent with auto-execute logic
  - End-to-end demo with rich console output
- **Tests** — 40 unit tests covering writer, reader, and validator
- **Documentation** — README, format specification, usage examples
- **Docker** support for isolated testing
