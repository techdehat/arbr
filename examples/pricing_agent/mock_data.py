"""Mock competitive pricing data generator.

Produces realistic product data for use in the ARBR pricing agent demo.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class CompetitorPrice:
    retailer: str
    price: float
    currency: str = "USD"
    observed_at: str = ""

    def __post_init__(self) -> None:
        if not self.observed_at:
            self.observed_at = datetime.now(timezone.utc).isoformat()


@dataclass
class ProductData:
    sku: str
    name: str
    category: str
    our_price: float
    cost: float
    currency: str
    conversion_rate: float
    daily_units: int
    inventory: int
    competitors: list[CompetitorPrice]

    @property
    def margin_percent(self) -> float:
        return ((self.our_price - self.cost) / self.our_price) * 100

    @property
    def market_average(self) -> float:
        if not self.competitors:
            return self.our_price
        return round(
            sum(c.price for c in self.competitors) / len(self.competitors), 2
        )

    @property
    def lowest_competitor(self) -> float:
        if not self.competitors:
            return self.our_price
        return min(c.price for c in self.competitors)


# --------------------------------------------------------------------------- #
# Catalogue
# --------------------------------------------------------------------------- #

_PRODUCTS = [
    {
        "sku": "PROD-001",
        "name": "Sony WH-1000XM5 Headphones",
        "category": "Electronics / Audio",
        "base_price": 349.99,
        "cost": 210.00,
    },
    {
        "sku": "PROD-002",
        "name": 'Samsung 65" QLED 4K TV',
        "category": "Electronics / Television",
        "base_price": 1299.99,
        "cost": 780.00,
    },
    {
        "sku": "PROD-003",
        "name": "Apple iPad Air 11-inch",
        "category": "Electronics / Tablets",
        "base_price": 599.99,
        "cost": 420.00,
    },
    {
        "sku": "PROD-004",
        "name": "Dyson V15 Detect Vacuum",
        "category": "Home / Appliances",
        "base_price": 749.99,
        "cost": 375.00,
    },
    {
        "sku": "PROD-005",
        "name": "Nintendo Switch OLED",
        "category": "Electronics / Gaming",
        "base_price": 349.99,
        "cost": 250.00,
    },
    {
        "sku": "PROD-006",
        "name": "Bose QuietComfort Ultra Earbuds",
        "category": "Electronics / Audio",
        "base_price": 299.99,
        "cost": 150.00,
    },
    {
        "sku": "PROD-007",
        "name": "LG C4 55\" OLED TV",
        "category": "Electronics / Television",
        "base_price": 1499.99,
        "cost": 900.00,
    },
    {
        "sku": "PROD-008",
        "name": "Kindle Scribe 10.2\"",
        "category": "Electronics / E-readers",
        "base_price": 339.99,
        "cost": 175.00,
    },
    {
        "sku": "PROD-009",
        "name": "Logitech MX Master 3S Mouse",
        "category": "Electronics / Peripherals",
        "base_price": 99.99,
        "cost": 38.00,
    },
    {
        "sku": "PROD-010",
        "name": "Sonos Era 300 Speaker",
        "category": "Electronics / Audio",
        "base_price": 449.99,
        "cost": 225.00,
    },
]

_RETAILERS = ["Amazon", "Best Buy", "Walmart", "Target", "Newegg"]


def generate_products(*, seed: int | None = 42) -> list[ProductData]:
    """Generate mock product data with competitor prices.

    Args:
        seed: RNG seed for reproducible output. ``None`` for random.

    Returns:
        A list of ``ProductData`` instances.
    """
    rng = random.Random(seed)
    products: list[ProductData] = []

    for p in _PRODUCTS:
        base = p["base_price"]
        competitors = []
        for retailer in rng.sample(_RETAILERS, k=rng.randint(2, 4)):
            delta = rng.uniform(-0.08, 0.05) * base  # type: ignore[arg-type]
            comp_price = round(base + delta, 2)  # type: ignore[operator]
            competitors.append(CompetitorPrice(retailer=retailer, price=comp_price))

        products.append(
            ProductData(
                sku=p["sku"],  # type: ignore[arg-type]
                name=p["name"],  # type: ignore[arg-type]
                category=p["category"],  # type: ignore[arg-type]
                our_price=base,  # type: ignore[arg-type]
                cost=p["cost"],  # type: ignore[arg-type]
                currency="USD",
                conversion_rate=round(rng.uniform(1.5, 8.0), 2),
                daily_units=rng.randint(5, 120),
                inventory=rng.randint(50, 5000),
                competitors=competitors,
            )
        )

    return products


if __name__ == "__main__":
    for prod in generate_products():
        gap = prod.our_price - prod.market_average
        print(
            f"{prod.sku}  {prod.name:40s}  "
            f"${prod.our_price:>8.2f}  mkt avg ${prod.market_average:>8.2f}  "
            f"gap ${gap:>+7.2f}"
        )
