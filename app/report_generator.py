
from datetime import datetime, timezone
import json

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
    from app.recommendations import generate_recommendations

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
    from recommendations import generate_recommendations


# --------------------------------------------------
# DATA VALIDATION
# --------------------------------------------------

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


# --------------------------------------------------
# REPORT DATA COLLECTION
# --------------------------------------------------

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

    # Generate consolidated recommendations from existing findings.
    recommendations = generate_recommendations(
        intelligence_findings
    )

    if not isinstance(recommendations, list):
        raise TypeError(
            "Business recommendations must be returned as a list."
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

        "recommendations": recommendations,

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


# --------------------------------------------------
# AI REPORT NARRATIVE
# --------------------------------------------------

def generate_ai_report_narrative(report_data):
    """
    Generate an evidence-based business report narrative
    using verified data and one Groq API request.
    """

    try:
        from app.llm import get_groq_client, MODEL_NAME
    except ModuleNotFoundError:
        from llm import get_groq_client, MODEL_NAME

    trends = report_data["intelligence"]["revenue_trends"]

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
            .head(5)
            .to_dict(orient="records")
        ),

        "top_stores": (
            report_data["performance"]["stores"]
            .head(5)
            .to_dict(orient="records")
        ),

        "revenue_trends": {
            "status": trends.get("status"),
            "recent_period_comparison": trends.get(
                "recent_period_comparison", {}
            ),
            "year_over_year": trends.get("year_over_year", []),
        },

        "business_insights": report_data["insights"],

        "consolidated_recommendations": [
            {
                "title": item.get("title"),
                "priority": item.get("priority"),
                "observation": item.get("observation"),
                "evidence": item.get("evidence"),
                "business_impact": item.get("business_impact"),
                "recommendation": item.get("recommendation"),
                "action_steps": item.get("action_steps"),
            }
            for item in report_data["recommendations"]
        ],

        "inventory_summary": (
            report_data["inventory"]["summary"]
            .to_dict(orient="records")
        ),

        "methodology": report_data["methodology"],
    }

    compact_context = json.dumps(
        context,
        default=str,
        separators=(",", ":"),
    )

    prompt = f"""
Prepare a concise, professional business performance report
for BizPulse AI using only the verified business data below.

Use exactly these eight headings:

1. Executive Summary
2. Financial Performance Analysis
3. Product and Category Performance
4. Store Performance Analysis
5. Revenue Trends
6. Inventory Risks
7. Growth Opportunities
8. Prioritized Business Recommendations

REPORT LENGTH AND FORMAT:

- Write approximately 300-400 words in total.
- Include all eight sections.
- Use 2-3 concise sentences per section where practical.
- Use professional business language.
- Include only the most relevant verified figures.
- Avoid repeating the same figures unnecessarily.
- Do not create Markdown tables.
- Keep the report factual and concise.

CRITICAL RECOMMENDATION RULE:

The supplied consolidated_recommendations are the ONLY
authorized business recommendations.

- Do not create additional recommendations or action items.
- Do not introduce new priorities.
- Preserve the supplied recommendation titles and priorities.
- Summarize only their supplied observations, evidence and actions.
- Do not add product-margin analysis or other new initiatives
  unless explicitly included in the supplied recommendations.
- Present every supplied consolidated recommendation.

NUMERICAL ACCURACY:

- Use only figures supplied in the context.
- Verify comparison direction and reporting periods.
- Do not invent calculations or metrics.
- Do not invent profitability rankings.
- Do not infer causes of revenue or profit movements.
- Do not predict future performance.

BUSINESS DATA LIMITATIONS:

- Revenue is estimated using product list price multiplied
  by units sold, not actual realized revenue.
- Inventory is a snapshot, not historical inventory movement.
- Do not recommend specific reorder quantities.
- Stock classifications are screening indicators.
- Statistical anomalies require investigation and are not
  confirmed business problems.
- The anomaly analysis does not adjust for seasonality.
- Do not invent customer, payment, discount or returns behaviour.

SECTION GUIDANCE:

Executive Summary:
Summarize financial performance and the main business risks.

Financial Performance Analysis:
Summarize revenue, COGS, gross profit and gross margin.

Product and Category Performance:
Describe the strongest supplied product and category figures.

Store Performance Analysis:
Discuss the supplied top-performing stores using actual figures.

Revenue Trends:
Distinguish recent three-month movement from year-over-year growth.

Inventory Risks:
Summarize stock-status distribution and its limitations.

Growth Opportunities:
Discuss only opportunities directly supported by the supplied data.
Do not introduce new recommendations or future predictions.

Prioritized Business Recommendations:
Present only the supplied consolidated recommendations,
respecting their titles, priorities and evidence.

VERIFIED BUSINESS DATA:

{compact_context}
"""

    client = get_groq_client()

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a rigorous business intelligence analyst. "
                    "Your highest priorities are factual accuracy, "
                    "numerical consistency and evidence-based reporting. "
                    "Never invent business recommendations."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        max_completion_tokens=900,
        temperature=0.1,
    )

    choice = response.choices[0]

    if getattr(choice, "finish_reason", None) == "length":
        raise ValueError(
            "The AI report narrative was truncated. "
            "Please regenerate the report."
        )

    narrative = choice.message.content

    if not narrative or not narrative.strip():
        raise ValueError(
            "The AI returned an empty report narrative."
        )

    return narrative.strip()
