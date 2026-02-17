"""Generate an ARBR pricing analysis report from mock data.

Creates a `competitive_pricing_YYYY-MM-DD.arbr` file using the core library.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure the project root is importable when running as a script
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arbr import (
    ARBRWriter,
    DataSource,
    Insight,
    InsightContext,
    Metric,
    MoneyAmount,
    ProductContext,
    Recommendation,
    RecommendationConstraints,
    TrustSignal,
)
from examples.pricing_agent.mock_data import generate_products, ProductData


def _build_insights(products: list[ProductData]) -> list[Insight]:
    """Derive insights from product data."""
    insights: list[Insight] = []

    for prod in products:
        gap = prod.our_price - prod.market_average
        gap_pct = (gap / prod.market_average) * 100 if prod.market_average else 0

        if abs(gap_pct) < 1.0:
            continue  # not interesting

        severity = "low"
        if abs(gap_pct) > 5:
            severity = "high"
        elif abs(gap_pct) > 2:
            severity = "medium"

        direction = "above_market" if gap > 0 else "below_market"
        trigger = (
            "competitor_price_drop"
            if direction == "above_market"
            else "competitive_advantage"
        )

        insights.append(
            Insight(
                type="price_gap_alert",
                severity=severity,
                finding={
                    "current_price": {"amount": prod.our_price, "currency": prod.currency},
                    "market_average": {"amount": prod.market_average, "currency": prod.currency},
                    "gap": {
                        "absolute": round(abs(gap), 2),
                        "percentage": round(abs(gap_pct), 2),
                        "direction": direction,
                    },
                },
                product=ProductContext(
                    sku=prod.sku, name=prod.name, category=prod.category
                ),
                context=InsightContext(trigger=trigger),
                metrics=[
                    Metric(
                        name="conversion_rate",
                        value=prod.conversion_rate,
                        unit="%",
                    ),
                    Metric(
                        name="daily_units",
                        value=float(prod.daily_units),
                        unit="units/day",
                    ),
                ],
                description=(
                    f"{prod.name} is priced {direction.replace('_', ' ')} "
                    f"by {abs(gap_pct):.1f}%"
                ),
            )
        )

    return insights


def _build_recommendations(
    products: list[ProductData],
    insights: list[Insight],
) -> list[Recommendation]:
    """Generate pricing recommendations for products flagged by insights."""
    recs: list[Recommendation] = []
    insight_skus = {i.product.sku for i in insights if i.product}

    for prod in products:
        if prod.sku not in insight_skus:
            continue

        gap = prod.our_price - prod.market_average
        if gap <= 0:
            continue  # already below market, no action needed

        suggested = round(prod.market_average, 2)
        min_price = round(prod.cost * 1.18, 2)  # maintain 18% margin

        # Ensure suggested doesn't go below minimum
        if suggested < min_price:
            suggested = min_price

        expected_unit_lift = int(prod.daily_units * 0.12)
        expected_revenue = round(suggested * (prod.daily_units + expected_unit_lift), 2)

        lowest = prod.lowest_competitor
        reasoning = (
            f"Match market average — "
            f"lowest competitor ({lowest:.2f}) is "
            f"${prod.our_price - lowest:.2f} below our price"
        )

        recs.append(
            Recommendation(
                priority="high" if gap > 15 else "medium",
                action_type="price_adjustment",
                action="reduce_price",
                product_sku=prod.sku,
                product_name=prod.name,
                current_price=MoneyAmount(amount=prod.our_price, currency=prod.currency),
                new_price=MoneyAmount(amount=suggested, currency=prod.currency),
                reasoning=reasoning,
                constraints=RecommendationConstraints(
                    min_price=min_price,
                    max_price=prod.our_price * 1.10,
                    min_margin_percent=18.0,
                    approval_required=gap > 50,  # large changes need approval
                ),
                confidence=0.87,
                confidence_basis="historical_model",
                expected_impact={
                    "unit_lift_per_day": expected_unit_lift,
                    "estimated_daily_revenue": expected_revenue,
                },
            )
        )

    return recs


def generate_report(
    output_dir: str | Path = "output",
    *,
    sign: bool = True,
) -> Path:
    """Generate and save a competitive pricing ARBR report.

    Returns the path to the written .arbr file.
    """
    products = generate_products()
    insights = _build_insights(products)
    recommendations = _build_recommendations(products, insights)

    writer = ARBRWriter()
    writer.set_title("Competitive Pricing Analysis")
    writer.set_created_by("mock_tableau_exporter v1.0")
    writer.set_description(
        "Automated competitive pricing analysis covering 10 core products "
        "across 5 major retailers."
    )
    writer.add_tag("pricing")
    writer.add_tag("competitive_analysis")

    for ins in insights:
        writer.add_insight(ins)
    for rec in recommendations:
        writer.add_recommendation(rec)

    writer.add_data_source(
        DataSource(
            type="bi_tool",
            name="Tableau Export",
            description="Scheduled extract from Competitive Intelligence dashboard",
        )
    )
    writer.add_data_source(
        DataSource(
            type="api",
            name="Price Scraping Service",
            description="Real-time competitor pricing API (5-min intervals)",
        )
    )

    writer.set_trust_signal(
        TrustSignal(
            confidence_score=0.87,
            data_quality_score=0.92,
            validation_results=[
                "Source data completeness: 98%",
                "Price anomaly check: PASS",
                "Historical model accuracy: 87%",
            ],
            methodology="Weighted moving average with competitor response modelling",
        )
    )

    summary_lines = [
        "# Competitive Pricing Analysis",
        "",
        f"**Generated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"**Products analysed**: {len(products)}",
        f"**Insights found**: {len(insights)}",
        f"**Recommendations**: {len(recommendations)}",
        "",
        "## Key Findings",
        "",
    ]
    for ins in insights[:5]:
        if ins.product:
            summary_lines.append(f"- **{ins.product.name}**: {ins.description}")
    writer.set_human_summary("\n".join(summary_lines))

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    filename = f"competitive_pricing_{today}.arbr"
    out = writer.save(Path(output_dir) / filename, sign=sign)

    return out


if __name__ == "__main__":
    p = generate_report()
    print(f"Report saved to: {p}")
