from datetime import datetime, timezone

try:
    from app.analytics import (
        get_business_kpis,
        get_top_products,
        get_category_performance,
        get_store_performance,
        get_monthly_performance,
        get_inventory_status,
        get_inventory_summary,
    )
    from app.insights import generate_business_insights
    from app.intelligence import (
        analyze_revenue_trends,
        detect_revenue_anomalies,
        generate_intelligence_findings,
    )

except ModuleNotFoundError:
    from analytics import (
        get_business_kpis,
        get_top_products,
        get_category_performance,
        get_store_performance,
        get_monthly_performance,
        get_inventory_status,
        get_inventory_summary,
    )
    from insights import generate_business_insights
    from intelligence import (
        analyze_revenue_trends,
        detect_revenue_anomalies,
        generate_intelligence_findings,
    )


def _validate_dataframe(data, section_name):
    """Validate that a report section contains usable tabular data."""

    if data is None:
        raise ValueError(f"{section_name} returned no data.")

    if not hasattr(data, "empty") or not hasattr(data, "columns"):
        raise TypeError(
            f"{section_name} must return a pandas DataFrame."
        )

    if data.empty:
        raise ValueError(f"{section_name} contains no records.")

    return data.copy()


def _validate_dictionary(data, section_name, required_keys=None):
    """Validate dictionary-based report sections."""

    if not isinstance(data, dict):
        raise TypeError(
            f"{section_name} must return a dictionary."
        )

    if required_keys:
        missing = [
            key for key in required_keys
            if key not in data
        ]

        if missing:
            raise ValueError(
                f"{section_name} is missing required fields: {missing}"
            )

    return data.copy()


def _get_reporting_period(monthly_data):
    """Determine the first and last reporting months."""

    dates = monthly_data["sales_month"].dropna()

    if dates.empty:
        raise ValueError(
            "Unable to determine the reporting period."
        )

    first_month = dates.min()
    last_month = dates.max()

    return {
        "start": first_month.strftime("%B %Y"),
        "end": last_month.strftime("%B %Y"),
        "start_date": first_month.strftime("%Y-%m-%d"),
        "end_date": last_month.strftime("%Y-%m-%d"),
    }


def collect_report_data():
    """
    Collect and validate all business data required
    for the BizPulse AI business performance report.
    """

    kpis = _validate_dictionary(
        get_business_kpis(),
        "Business KPIs",
        required_keys=[
            "total_revenue",
            "total_cogs",
            "gross_profit",
            "gross_profit_margin",
            "total_units_sold",
            "average_selling_price",
            "total_transactions",
        ],
    )

    top_products = _validate_dataframe(
        get_top_products(),
        "Top products",
    )

    category_performance = _validate_dataframe(
        get_category_performance(),
        "Category performance",
    )

    store_performance = _validate_dataframe(
        get_store_performance(),
        "Store performance",
    )

    monthly_performance = _validate_dataframe(
        get_monthly_performance(),
        "Monthly performance",
    )

    inventory_status = _validate_dataframe(
        get_inventory_status(),
        "Inventory status",
    )

    inventory_summary = _validate_dataframe(
        get_inventory_summary(),
        "Inventory summary",
    )

    business_insights = generate_business_insights()

    if not isinstance(business_insights, list):
        raise TypeError(
            "Business insights must be returned as a list."
        )

    revenue_trends = _validate_dictionary(
        analyze_revenue_trends(),
        "Revenue trends",
        required_keys=["status"],
    )

    revenue_anomalies = _validate_dictionary(
        detect_revenue_anomalies(),
        "Revenue anomalies",
        required_keys=["status"],
    )

    intelligence_findings = generate_intelligence_findings()

    if not isinstance(intelligence_findings, list):
        raise TypeError(
            "Intelligence findings must be returned as a list."
        )

    reporting_period = _get_reporting_period(
        monthly_performance
    )

    report_data = {
        "metadata": {
            "report_title": "Business Performance Report",
            "generated_at": datetime.now(
                timezone.utc
            ).strftime("%Y-%m-%d %H:%M UTC"),
            "reporting_period": reporting_period,
            "source": "BizPulse AI Business Intelligence Platform",
        },

        "kpis": kpis,

        "performance": {
            "top_products": top_products,
            "categories": category_performance,
            "stores": store_performance,
            "monthly": monthly_performance,
        },

        "inventory": {
            "details": inventory_status,
            "summary": inventory_summary,
        },

        "insights": business_insights,

        "intelligence": {
            "revenue_trends": revenue_trends,
            "revenue_anomalies": revenue_anomalies,
            "findings": intelligence_findings,
        },

        "methodology": {
            "revenue_basis": (
                "Estimated using product list price multiplied "
                "by units sold; this is not actual realized revenue."
            ),
            "inventory_basis": (
                "Inventory represents a snapshot of recorded "
                "store-product stock levels, not a time series."
            ),
            "inventory_caveat": (
                "Stock-status categories are screening indicators. "
                "The dataset does not provide supplier lead times, "
                "open purchase orders, or a demand forecast; therefore "
                "the report does not calculate reorder quantities."
            ),
            "anomaly_method": (
                "Rolling Median Absolute Deviation (MAD)."
            ),
            "anomaly_caveat": (
                "Anomalies are statistical signals requiring "
                "investigation, not confirmed business problems. "
                "The analysis does not adjust for seasonality."
            ),
        },
    }

    return report_data


def generate_ai_report_narrative(report_data):
    """
    Generate a business report narrative using verified
    report data and a single Groq API request.
    """

    try:
        from app.llm import get_groq_client, MODEL_NAME
    except ModuleNotFoundError:
        from llm import get_groq_client, MODEL_NAME

    import json

    trends = report_data["intelligence"]["revenue_trends"]
    anomalies = report_data["intelligence"]["revenue_anomalies"]

    context = {
        "reporting_period": report_data["metadata"]["reporting_period"],
        "kpis": report_data["kpis"],
        "top_products": (
            report_data["performance"]["top_products"]
            .head(5)
            .to_dict(orient="records")
        ),
        "categories": (
            report_data["performance"]["categories"]
            .to_dict(orient="records")
        ),
        "recent_trends": trends,
        "anomalies": anomalies,
        "business_insights": report_data["insights"],
        "intelligence_findings": (
            report_data["intelligence"]["findings"]
        ),
        "inventory_summary": (
            report_data["inventory"]["summary"]
            .to_dict(orient="records")
        ),
        "methodology": report_data["methodology"],
    }

    prompt = f"""
You are the senior business analyst for BizPulse AI.

Prepare a professional business performance report narrative
using ONLY the verified information in the supplied data.

REPORT REQUIREMENTS:

1. Executive Summary
2. Financial Performance Analysis
3. Product and Category Performance
4. Revenue Trends and Anomalies
5. Inventory Risks
6. Growth Opportunities
7. Prioritized Business Recommendations

STRICT RULES:

- Never invent numbers, dates, events, or business facts.
- Use only figures present in the supplied data.
- Clearly distinguish year-over-year growth from recent
  three-month revenue movement.
- Statistical anomalies are signals for investigation,
  not proof of business problems.
- Do not treat overlapping revenue findings as independent
  confirmed problems.
- Explain that revenue is estimated using list price multiplied
  by units sold, not actual realized revenue.
- Inventory is a snapshot, not a demand forecast or inventory history.
- Do not recommend specific reorder quantities from this snapshot.
- Frame out-of-stock, critical-stock and low-stock counts as
  screening signals. Recommend validating them against current
  demand, supplier lead times and open purchase orders before
  making replenishment decisions.
- Do not invent customer or transaction-level behavior.
- Keep the language professional and decision-oriented.
- Use concise headings and bullet points.
- Recommendations must be supported by the supplied evidence.

VERIFIED BUSINESS DATA:

{json.dumps(context, default=str, indent=2)}
"""

    client = get_groq_client()

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a rigorous business intelligence analyst. "
                    "Never fabricate or assume business metrics."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        max_completion_tokens=1800,
        temperature=0.2,
    )

    narrative = response.choices[0].message.content

    if not narrative or not narrative.strip():
        raise ValueError("The AI returned an empty report narrative.")

    return narrative.strip()
