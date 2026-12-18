
from datetime import date

import pytest

from app.analytics import (
    get_filter_options,
    get_business_kpis,
    get_top_products,
    get_category_performance,
    get_store_performance,
    get_monthly_performance,
    get_inventory_summary,
)


# --------------------------------------------------
# EXISTING ANALYTICS TESTS
# --------------------------------------------------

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


# --------------------------------------------------
# FILTER OPTIONS TESTS
# --------------------------------------------------

def test_filter_options_are_loaded_from_database():
    options = get_filter_options()

    assert options["min_date"] is not None
    assert options["max_date"] is not None
    assert options["min_date"] <= options["max_date"]

    assert len(options["stores"]) == 50
    assert len(options["categories"]) == 5


# --------------------------------------------------
# FILTERED ANALYTICS TESTS
# --------------------------------------------------

def test_combined_date_store_category_filters():
    kpis = get_business_kpis(
        start_date=date(2022, 1, 1),
        end_date=date(2022, 3, 31),
        store_ids=[24],
        categories=["Art & Crafts"]
    )

    assert kpis["total_revenue"] == pytest.approx(587.31)
    assert kpis["gross_profit"] == pytest.approx(181.00)
    assert kpis["total_units_sold"] == 169
    assert kpis["total_transactions"] == 118


def test_filtered_monthly_data_respects_date_range():
    result = get_monthly_performance(
        start_date=date(2022, 1, 1),
        end_date=date(2022, 3, 31),
        store_ids=[24],
        categories=["Art & Crafts"]
    )

    assert len(result) == 3
    assert result["units_sold"].sum() == 169


def test_empty_store_selection_returns_no_sales():
    kpis = get_business_kpis(
        store_ids=[]
    )

    assert kpis["total_revenue"] == 0
    assert kpis["total_units_sold"] == 0
    assert kpis["total_transactions"] == 0


def test_reversed_date_range_is_rejected():
    with pytest.raises(ValueError):
        get_business_kpis(
            start_date=date(2023, 1, 1),
            end_date=date(2022, 1, 1)
        )
