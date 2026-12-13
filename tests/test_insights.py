
from app.insights import generate_business_insights


def test_generate_business_insights_returns_five_insights():
    insights = generate_business_insights()

    assert len(insights) == 5


def test_each_insight_has_required_fields():
    insights = generate_business_insights()

    required_fields = {
        "category",
        "priority",
        "title",
        "observation",
        "recommendation",
    }

    for insight in insights:
        assert required_fields.issubset(insight.keys())


def test_inventory_insight_identifies_high_priority():
    insights = generate_business_insights()

    inventory_insight = next(
        insight for insight in insights
        if insight["category"] == "Inventory"
    )

    assert inventory_insight["priority"] == "High"
    assert "57.31%" in inventory_insight["observation"]


def test_product_insight_includes_gross_profit():
    insights = generate_business_insights()

    product_insight = next(
        insight for insight in insights
        if insight["category"] == "Product Performance"
    )

    assert "gross profit" in product_insight["observation"]


def test_monthly_insight_includes_comparison():
    insights = generate_business_insights()

    sales_insight = next(
        insight for insight in insights
        if insight["category"] == "Sales Trend"
    )

    assert "August 2023" in sales_insight["observation"]
    assert "September 2023" in sales_insight["observation"]
