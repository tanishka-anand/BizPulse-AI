try:
    from app.analytics import (
        get_business_kpis,
        get_top_products,
        get_category_performance,
        get_store_performance,
        get_monthly_performance,
        get_inventory_summary,
    )
except ModuleNotFoundError:
    from analytics import (
        get_business_kpis,
        get_top_products,
        get_category_performance,
        get_store_performance,
        get_monthly_performance,
        get_inventory_summary,
    )


def generate_business_insights():
    """Generate rule-based business insights from verified analytics."""

    insights = []

    # 1. Overall profitability
    kpis = get_business_kpis()

    gross_profit = kpis["gross_profit"]
    gross_margin = kpis["gross_profit_margin"]
    total_revenue = kpis["total_revenue"]

    if gross_margin < 20:
        priority = "High"
        title = "Profit Margin Needs Attention"
        recommendation = (
            "Review product-level costs and pricing to identify "
            "opportunities to improve gross profitability."
        )
    elif gross_margin < 30:
        priority = "Medium"
        title = "Profitability Improvement Opportunity"
        recommendation = (
            "Analyze product-level gross margins to identify "
            "high-revenue products with relatively low profitability."
        )
    else:
        priority = "Low"
        title = "Healthy Gross Profit Margin"
        recommendation = (
            "Monitor product-level margins and maintain "
            "the current profitability performance."
        )

    insights.append({
        "category": "Profitability",
        "priority": priority,
        "title": title,
        "observation": (
            f"The business generated ${gross_profit:,.2f} in gross profit "
            f"from ${total_revenue:,.2f} in estimated revenue, "
            f"with a gross profit margin of {gross_margin:.2f}%."
        ),
        "recommendation": recommendation
    })

    # 2. Inventory risk
    inventory = get_inventory_summary()

    inventory_counts = dict(
        zip(
            inventory["stock_status"],
            inventory["product_store_combinations"]
        )
    )

    out_of_stock = int(inventory_counts.get("Out of Stock", 0))
    critical_stock = int(inventory_counts.get("Critical Stock", 0))
    low_stock = int(inventory_counts.get("Low Stock", 0))
    healthy_stock = int(inventory_counts.get("Healthy Stock", 0))

    total_stock = (
        out_of_stock
        + critical_stock
        + low_stock
        + healthy_stock
    )

    risky_stock = out_of_stock + critical_stock + low_stock

    risk_percentage = (
        (risky_stock / total_stock) * 100
        if total_stock else 0
    )

    risk_priority = (
        "High" if out_of_stock > 0 or critical_stock > 0
        else "Medium" if low_stock > 0
        else "Low"
    )

    insights.append({
        "category": "Inventory",
        "priority": risk_priority,
        "title": "Inventory Replenishment Risk",
        "observation": (
            f"{risky_stock:,} of {total_stock:,} store-product "
            f"combinations ({risk_percentage:.2f}%) are classified "
            f"as requiring review: {out_of_stock} out of stock, "
            f"{critical_stock} critical stock, and {low_stock} "
            "low stock combinations. These classifications reflect "
            "the available inventory snapshot."
        ),
        "recommendation": (
            "Prioritize reviewing out-of-stock and critically stocked "
            "combinations. Before deciding whether or how much to "
            "replenish, validate current availability against recent "
            "sales demand, supplier lead times and open purchase orders. "
            "Then review low-stock combinations using the same checks. "
            "The snapshot alone does not establish reorder quantities."
        )
    })

    # 3. Top-performing product
    products = get_top_products(limit=1)

    if not products.empty:
        top_product = products.iloc[0]

        gross_profit_margin = (
            top_product["gross_profit"] / top_product["revenue"] * 100
            if top_product["revenue"] else 0
        )

        insights.append({
            "category": "Product Performance",
            "priority": "Medium",
            "title": "Top Revenue-Generating Product",
            "observation": (
                f"{top_product['Product_Name']} generated "
                f"${top_product['revenue']:,.2f} in estimated revenue "
                f"and ${top_product['gross_profit']:,.2f} in gross profit, "
                f"with a gross profit margin of "
                f"{gross_profit_margin:.2f}%."
            ),
            "recommendation": (
                "Compare revenue contribution and gross profit margins "
                "across products before making pricing or inventory decisions."
            )
        })

    # 4. Top-performing category
    categories = get_category_performance()

    if not categories.empty:
        top_category = categories.iloc[0]

        category_margin = (
            top_category["gross_profit"] / top_category["revenue"] * 100
            if top_category["revenue"] else 0
        )

        insights.append({
            "category": "Category Performance",
            "priority": "Medium",
            "title": "Leading Product Category",
            "observation": (
                f"{top_category['Product_Category']} generated "
                f"${top_category['revenue']:,.2f} in estimated revenue "
                f"and ${top_category['gross_profit']:,.2f} in gross profit, "
                f"with a gross profit margin of {category_margin:.2f}%."
            ),
            "recommendation": (
                "Evaluate category-level profitability and identify "
                "products contributing to revenue and gross profit. "
                "Prioritize improving margins in weaker categories."
            )
        })

    # 5. Monthly revenue trend
    monthly = get_monthly_performance()

    if len(monthly) >= 2:
        previous_month = monthly.iloc[-2]
        latest_month = monthly.iloc[-1]

        previous_revenue = previous_month["revenue"]
        latest_revenue = latest_month["revenue"]

        if previous_revenue:
            change = (
                (latest_revenue - previous_revenue)
                / previous_revenue
            ) * 100

            direction = (
                "increased" if change >= 0 else "decreased"
            )

            insights.append({
                "category": "Sales Trend",
                "priority": "Medium",
                "title": "Monthly Revenue Movement",
                "observation": (
                    f"Revenue {direction} by {abs(change):.2f}% "
                    f"from ${previous_revenue:,.2f} in "
                    f"{previous_month['sales_month']:%B %Y} to "
                    f"${latest_revenue:,.2f} in "
                    f"{latest_month['sales_month']:%B %Y}."
                ),
                "recommendation": (
                    "Investigate the products, categories, and stores "
                    "contributing to this revenue movement. "
                    "Compare the results with previous periods "
                    "before making operational decisions."
                )
            })

    return insights
