
"""
AI Business Decision Support
Converts business intelligence findings into actionable recommendations.
"""


def generate_recommendations(findings=None):
    """
    Generate structured business recommendations from intelligence findings.
    """

    if findings is None:
        from app.intelligence import generate_intelligence_findings
        findings = generate_intelligence_findings()

    recommendations = []

    recommendation_templates = {
        "Recent Revenue Decline": {
            "business_impact": (
                "Continued revenue decline may affect business growth "
                "and profitability."
            ),
            "action_steps": [
                "Compare revenue by product, category and store.",
                "Identify the segments contributing most to the decline.",
                "Investigate operational or sales factors behind the change.",
                "Monitor performance in subsequent reporting periods."
            ]
        },

        "Recent Revenue Growth": {
            "business_impact": (
                "Sustained growth may indicate opportunities to strengthen "
                "successful products and business segments."
            ),
            "action_steps": [
                "Identify the products and stores driving growth.",
                "Check whether growth is consistent across periods.",
                "Review inventory availability for high-performing products.",
                "Monitor whether the growth continues."
            ]
        },

        "Unusually Low Revenue Observations": {
            "business_impact": (
                "Unusual revenue declines may indicate performance issues "
                "requiring further investigation."
            ),
            "action_steps": [
                "Review sales performance during the affected months.",
                "Compare affected stores and product categories.",
                "Check for unusual changes in product-level sales.",
                "Investigate potential operational causes."
            ]
        },

        "Unusually High Revenue Observations": {
            "business_impact": (
                "Unusually strong revenue periods may reveal products "
                "or segments worth examining for repeatable performance."
            ),
            "action_steps": [
                "Identify products and stores contributing to the increase.",
                "Compare the performance with surrounding months.",
                "Review stock availability during the affected period.",
                "Determine whether the increase was sustained."
            ]
        },

        "Positive Year-over-Year Revenue Growth": {
            "business_impact": (
                "Positive year-over-year growth may indicate improving "
                "business performance."
            ),
            "action_steps": [
                "Identify the categories contributing to growth.",
                "Compare performance across individual stores.",
                "Review the strongest-performing products.",
                "Monitor growth across future comparable periods."
            ]
        },

        "Year-over-Year Revenue Contraction": {
            "business_impact": (
                "Declining year-over-year revenue may indicate weakening "
                "business performance."
            ),
            "action_steps": [
                "Compare revenue across matching calendar months.",
                "Identify the weakest-performing stores and categories.",
                "Investigate products with declining sales.",
                "Track performance in subsequent reporting periods."
            ]
        }
    }

    for finding in findings:

        title = finding.get("title", "")

        template = recommendation_templates.get(title)

        if not template:
            continue

        recommendations.append({
            "title": f"Action: {title}",
            "source_finding": title,
            "category": finding.get("category", "Business Performance"),
            "priority": finding.get("priority", "Low"),
            "observation": finding.get("observation", ""),
            "evidence": finding.get("evidence", {}),
            "recommendation": finding.get("recommendation", ""),
            "business_impact": template["business_impact"],
            "action_steps": template["action_steps"]
        })

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    recommendations.sort(
        key=lambda item: priority_order.get(
            item["priority"], 3
        )
    )

    return recommendations
