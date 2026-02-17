# ARBR — Agent-Readable Business Reports

> **File format for AI agents** — A structured file format that packages business intelligence insights into machine-readable, agent-actionable containers.

[![CI](https://github.com/techdehat/arbr/actions/workflows/ci.yml/badge.svg)](https://github.com/techdehat/arbr/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Why ARBR?

Standard business reporting formats like PDFs and spreadsheets are essential for human review and archival. However, as autonomous agents begin to play a larger role in business workflows, there is a growing need for a format designed specifically for machine consumption.

**ARBR complements traditional reporting.** An `.arbr` file packages insights, recommendations, and provenance into a single machine-readable container with cryptographic trust. This allows agents to parse, validate, and execute recommendations with high confidence and minimal friction.

```
Human Workflow: Dashboard → PDF → Human Review → Action (Hours/Days)
Agent Workflow: Dashboard → ARBR → Agent Validation → Action (Seconds)
```

## What's Inside an `.arbr` File?

- 📊 **Insights** — trends, anomalies, price gaps (machine-readable)
- 🎯 **Recommendations** — actionable steps with confidence scores and constraints
- 🔒 **Provenance** — data lineage and Ed25519 cryptographic signatures
- ✅ **Trust signals** — confidence and data quality scores
- 📝 **Human summaries** — optional Markdown for human review

Under the hood, `.arbr` is a ZIP file containing JSON documents — easy to create, read, and verify in any language.

---

## Quick Start

### Install

```bash
git clone https://github.com/techdehat/arbr.git
cd arbr
pip install -e .
```

### Create an ARBR File

```python
from arbr import ARBRWriter, Insight, Recommendation

writer = ARBRWriter()
writer.set_title("Pricing Analysis")

writer.add_insight(Insight(
    type="price_gap",
    severity="medium",
    finding={"gap": 2.94, "direction": "above_market"}
))

writer.add_recommendation(Recommendation(
    action_type="price_adjustment",
    action="reduce_price",
    confidence=0.87
))

writer.save("pricing.arbr", sign=True)
```

### Read an ARBR File

```python
from arbr import ARBRReader

report = ARBRReader("pricing.arbr")
print(report.title)        # "Pricing Analysis"
print(report.confidence)   # 0.87

for rec in report.get_recommendations():
    if rec.is_auto_executable():
        print(f"Auto-execute: {rec.action}")
```

### Validate

```python
from arbr import ARBRValidator

result = ARBRValidator().validate("pricing.arbr")
print(result.is_valid)   # True
print(result.warnings)   # ["File is not signed"] etc.
```

---

## Run the Demo

Experience the full pipeline — data generation → ARBR report → agent processing → audit trail:

```bash
python examples/pricing_agent/demo.py
```

The demo generates mock competitor pricing data for 10 products, creates a signed `.arbr` report, processes it through an autonomous pricing agent, and generates an audit trail — all in under a second.

---

## CLI

```bash
arbr validate report.arbr            # Validate structure + signature
arbr view report.arbr                # Pretty-print summary
arbr extract --insights report.arbr  # Dump insights as JSON
arbr to-markdown report.arbr         # Convert to Markdown
arbr create --template pricing_analysis out.arbr
arbr sign report.arbr --key key.pem
```

---

## Docker

Run tests and the demo without installing anything locally:

```bash
docker build -t arbr-test .
docker run --rm arbr-test          # Run tests + demo
docker run --rm -it arbr-test bash # Interactive exploration
```

---

## Testing

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

40 tests covering writer, reader, validator, signing, round-trips, tamper detection, and error handling.

---

## File Format

`.arbr` = ZIP container with:

| Entry | Description |
|---|---|
| `manifest.json` | Metadata, version, schema |
| `insights/structured.json` | Machine-readable findings |
| `insights/metrics.json` | KPIs and trends |
| `actions/recommendations.json` | Suggested actions with constraints |
| `actions/constraints.json` | Guardrails and limits |
| `provenance/sources.json` | Data lineage |
| `provenance/signatures.json` | Ed25519 cryptographic signature |
| `trust/confidence.json` | Quality and confidence scores |
| `human/summary.md` | Optional human-readable summary |

See [docs/SPECIFICATION.md](docs/SPECIFICATION.md) for the full format spec, [docs/EXAMPLES.md](docs/EXAMPLES.md) for usage examples, and [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md) for BI platform guides.

---

## Project Structure

```
arbr/
├── arbr/                  # Core library
│   ├── models.py          # Pydantic v2 data models
│   ├── writer.py          # Create & sign .arbr files
│   ├── reader.py          # Parse & query .arbr files
│   ├── validator.py       # Validate signatures, schemas, freshness
│   └── schema.py          # JSON Schema definitions
├── examples/
│   └── pricing_agent/     # End-to-end pricing agent demo
├── cli/                   # CLI tools (Click)
├── tests/                 # Unit tests (pytest)
├── schemas/               # Standalone JSON Schema files
└── docs/                  # Specification & examples
```

---

## Roadmap

- [ ] More example agents (sales forecasting, inventory, finance)
- [ ] TypeScript/Go/Rust SDKs
- [ ] Schema registry and versioning
- [ ] ARBR-over-HTTP protocol
- [ ] VS Code extension for `.arbr` file preview
- [ ] Integration with LangChain / AutoGen / CrewAI

---

## Contributing

*Want to build an official connector? See [CONTRIBUTING.md](CONTRIBUTING.md) to join the ARBR ecosystem.*

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

### Legal Disclaimer

**Trademarks**: *All product names, logos, and brands are property of their respective owners. Names such as Tableau, Power BI, and Looker are used purely for compatibility and integration guidance purposes. Use of these names does not imply any affiliation with, sponsorship of, or endorsement by the trademark owners.*

**No Financial Advice**: *The information and examples provided in this repository (including the Pricing Agent demo) are for educational and demonstrative purposes only. They do not constitute financial, investment, or business advice. Users are responsible for validating all automated actions in their own environments.*

**Software Usage**: *This software is provided "as is", without warranty of any kind. Users should exercise caution and perform thorough testing before deploying autonomous agents in production or high-stakes environments.*
