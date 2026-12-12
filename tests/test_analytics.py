from app.analytics import (
    get_business_kpis,
    get_top_products,
    get_category_performance,
    get_store_performance,
    get_monthly_performance,
    get_inventory_summary
)


def test_business_kpis():
    kpis = get_business_kpis()

    assert kpis["total_revenue"] > 0
    assert kpis["gross_profit"] > 0
    assert kpis["total_units_sold"] > 0
    assert kpis["total_transactions"] == 829262


def test_top_products():
    result = get_top_products()

    assert not result.empty
    assert len(result) > 0


def test_category_performance():
    result = get_category_performance()

    assert not result.empty


def test_store_performance():
    result = get_store_performance()

    assert not result.empty


def test_monthly_performance():
    result = get_monthly_performance()

    assert not result.empty


def test_inventory_summary():
    result = get_inventory_summary()

    assert not result.empty