
"""
AI Business Decision Support

Consolidates related business intelligence findings and
converts them into prioritised, actionable recommendations.
"""


def consolidate_findings(findings):
    """
    Consolidate overlapping findings while preserving their evidence.

    Revenue decline and unusually low revenue observations are grouped
    into one revenue-risk recommendation when both are present.
    """

    consolidated = []
    revenue_risk_titles = {
        "Recent Revenue Decline",
        "Unusually Low Revenue Observations"
    }

    revenue_risk_findings = [
        finding for finding in findings
        if finding.get("title") in revenue_risk_titles
    ]

    if revenue_risk_findings:

        primary_finding = next(
            (
                finding for finding in revenue_risk_findings
                if finding.get("title") == "Recent Revenue Decline"
            ),
            revenue_risk_findings[0]
        )

        supporting_findings = [
            finding for finding in revenue_risk_findings
            if finding is not primary_finding
        ]

        combined_evidence = {
            "primary_evidence": primary_finding.get("evidence", {}),
            "supporting_evidence": [
                {
                    "title": finding.get("title"),
                    "evidence": finding.get("evidence", {})
                }
                for finding in supporting_findings
            ]
        }

        combined_observation = primary_finding.get(
            "observation", ""
        )

        if supporting_findings:
            combined_observation += (
                " Additional statistical anomaly signals "
                "were detected in the revenue history."
            )

        consolidated.append({
            "title": "Revenue Performance Risk",
            "category": "Revenue Performance",
            "finding_type": "Risk",
            "priority": "High" if any(
                finding.get("priority") == "High"
                for finding in revenue_risk_findings
            ) else "Medium",
            "observation": combined_observation,
            "evidence": combined_evidence,
            "recommendation": (
                "Investigate the recent revenue movement alongside "
                "the unusual monthly observations. Compare product, "
                "category and store performance to identify the "
                "main contributors."
            ),
            "related_findings": [
                finding.get("title")
                for finding in revenue_risk_findings
            ]
        })

    for finding in findings:

        if finding.get("title") in revenue_risk_titles:
            continue

        consolidated.append({
            **finding,
            "related_findings": [
                finding.get("title")
            ]
        })

    return consolidated


def generate_recommendations(findings=None):
    """
    Generate structured recommendations from business intelligence findings.
    """

    if findings is None:
        from app.intelligence import generate_intelligence_findings
        findings = generate_intelligence_findings()

    consolidated_findings = consolidate_findings(findings)

    recommendations = []

    recommendation_templates = {

        "Revenue Performance Risk": {
            "business_impact": (
                "Sustained revenue weakness or unusual revenue "
                "movements may affect business growth and profitability. "
                "Further investigation is needed to identify the cause."
            ),
            "action_steps": [
                "Compare revenue across the affected reporting periods.",
                "Identify products, categories and stores contributing most.",
                "Investigate whether the movement is broad-based or isolated.",
                "Review operational factors before taking corrective action.",
                "Monitor subsequent reporting periods for recovery."
            ]
        },

        "Recent Revenue Growth": {
            "business_impact": (
                "Sustained growth may indicate opportunities to strengthen "
                "successful products and business segments."
            ),
            "action_steps": [
                "Identify products and stores driving revenue growth.",
                "Check whether growth is consistent across periods.",
                "Review inventory availability for high-performing products.",
                "Monitor whether the growth continues."
            ]
        },

        "Unusually High Revenue Observations": {
            "business_impact": (
                "Unusually strong revenue periods may reveal products "
                "or segments worth examining for repeatable performance."
            ),
            "action_steps": [
                "Identify products and stores contributing to the increase.",
                "Compare performance with surrounding months.",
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
                "Identify categories contributing to growth.",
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

    for finding in consolidated_findings:

        title = finding.get("title", "")

        template = recommendation_templates.get(title)

        if not template:
            continue

        recommendations.append({
            "title": f"Action: {title}",
            "source_finding": title,
            "related_findings": finding.get(
                "related_findings", [title]
            ),
            "category": finding.get(
                "category", "Business Performance"
            ),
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
