# ARBR Usage Examples

## 1. Basic Read/Write

```python
from arbr import ARBRWriter, ARBRReader, Insight, Recommendation

# Create
writer = ARBRWriter()
writer.set_title("Sales Report Q4")
writer.add_insight(Insight(
    type="revenue_trend",
    severity="high",
    finding={"growth": 12.5, "period": "Q4 2025"},
    description="Revenue grew 12.5% QoQ"
))
writer.save("sales_q4.arbr", sign=True)

# Read
report = ARBRReader("sales_q4.arbr")
for insight in report.get_insights():
    print(f"[{insight.severity.value}] {insight.description}")
```

## 2. Pricing Recommendations with Constraints

```python
from arbr import (
    ARBRWriter, Recommendation, MoneyAmount,
    RecommendationConstraints, TrustSignal
)

writer = ARBRWriter()
writer.set_title("Price Optimization")

writer.add_recommendation(Recommendation(
    action_type="price_adjustment",
    action="reduce_price",
    product_sku="SKU-100",
    product_name="Wireless Headphones",
    current_price=MoneyAmount(amount=149.99),
    new_price=MoneyAmount(amount=139.99),
    reasoning="Competitor dropped to $134.99",
    confidence=0.91,
    constraints=RecommendationConstraints(
        min_price=120.00,
        max_price=160.00,
        min_margin_percent=20.0,
        approval_required=False,
    ),
    expected_impact={
        "unit_lift_per_day": 15,
        "estimated_daily_revenue": 8400,
    },
))

writer.set_trust_signal(TrustSignal(confidence_score=0.91))
writer.save("pricing.arbr", sign=True)
```

## 3. Validation

```python
from arbr import ARBRValidator

# Strict validation
validator = ARBRValidator(
    max_age_seconds=3600,     # data must be < 1 hour old
    min_confidence=0.80,      # reject low-confidence reports
)
result = validator.validate("pricing.arbr")

if result.is_valid:
    print("✅ File passed all checks")
else:
    for err in result.errors:
        print(f"❌ {err}")
for warn in result.warnings:
    print(f"⚠️  {warn}")
```

## 4. Agent Processing Pattern

```python
from arbr import ARBRReader, ARBRValidator

validator = ARBRValidator(min_confidence=0.75)
result = validator.validate("report.arbr")

if not result.is_valid:
    raise ValueError(f"Invalid report: {result.errors}")

report = ARBRReader("report.arbr")
for rec in report.get_recommendations():
    if rec.is_auto_executable():
        execute_action(rec)  # your business logic
    else:
        queue_for_approval(rec)
```

## 5. CLI Commands

```bash
# Validate
arbr validate pricing.arbr --min-confidence 0.8

# View summary
arbr view pricing.arbr

# Extract insights as JSON
arbr extract --insights pricing.arbr

# Convert to Markdown
arbr to-markdown pricing.arbr > report.md

# Create from template
arbr create --template pricing_analysis new_report.arbr

# Sign a file
arbr sign unsigned.arbr --key private_key.pem
```
