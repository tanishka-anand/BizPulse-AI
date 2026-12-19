
from app.recommendations import generate_recommendations


def test_generate_recommendations_from_findings():

    findings = [
        {
            "title": "Recent Revenue Decline",
            "category": "Revenue Trend",
            "priority": "High",
            "observation": "Revenue declined by 12.75%.",
            "evidence": {
                "change_percentage": -12.75,
                "previous_revenue": 2461309.81,
                "recent_revenue": 2147420.41
            },
            "recommendation": "Investigate the revenue decline."
        }
    ]

    recommendations = generate_recommendations(findings)

    assert len(recommendations) == 1
    assert recommendations[0]["source_finding"] == "Recent Revenue Decline"
    assert recommendations[0]["priority"] == "High"
    assert recommendations[0]["category"] == "Revenue Trend"
    assert recommendations[0]["observation"] == "Revenue declined by 12.75%."
    assert recommendations[0]["evidence"]["change_percentage"] == -12.75


def test_recommendation_contains_business_impact():

    findings = [
        {
            "title": "Recent Revenue Decline",
            "category": "Revenue Trend",
            "priority": "High",
            "observation": "Revenue declined.",
            "evidence": {},
            "recommendation": "Investigate the decline."
        }
    ]

    recommendations = generate_recommendations(findings)

    assert recommendations[0]["business_impact"]
    assert isinstance(recommendations[0]["business_impact"], str)


def test_recommendation_contains_action_steps():

    findings = [
        {
            "title": "Recent Revenue Growth",
            "category": "Revenue Trend",
            "priority": "Medium",
            "observation": "Revenue increased.",
            "evidence": {},
            "recommendation": "Review growth drivers."
        }
    ]

    recommendations = generate_recommendations(findings)

    assert len(recommendations[0]["action_steps"]) > 0

    for step in recommendations[0]["action_steps"]:
        assert isinstance(step, str)
        assert step.strip()


def test_recommendations_sorted_by_priority():

    findings = [
        {
            "title": "Recent Revenue Growth",
            "category": "Revenue Trend",
            "priority": "Medium",
            "observation": "Revenue increased.",
            "evidence": {},
            "recommendation": "Monitor growth."
        },
        {
            "title": "Recent Revenue Decline",
            "category": "Revenue Trend",
            "priority": "High",
            "observation": "Revenue declined.",
            "evidence": {},
            "recommendation": "Investigate decline."
        }
    ]

    recommendations = generate_recommendations(findings)

    assert recommendations[0]["priority"] == "High"
    assert recommendations[1]["priority"] == "Medium"


def test_unsupported_findings_are_skipped():

    findings = [
        {
            "title": "Unknown Finding",
            "category": "Other",
            "priority": "Low",
            "observation": "Unknown observation.",
            "evidence": {},
            "recommendation": "Unknown recommendation."
        }
    ]

    recommendations = generate_recommendations(findings)

    assert recommendations == []


def test_empty_findings_return_empty_recommendations():

    recommendations = generate_recommendations([])

    assert recommendations == []


def test_multiple_findings_generate_multiple_recommendations():

    findings = [
        {
            "title": "Recent Revenue Decline",
            "category": "Revenue Trend",
            "priority": "High",
            "observation": "Revenue declined.",
            "evidence": {},
            "recommendation": "Investigate decline."
        },
        {
            "title": "Positive Year-over-Year Revenue Growth",
            "category": "Year-over-Year Performance",
            "priority": "Medium",
            "observation": "Revenue increased year over year.",
            "evidence": {},
            "recommendation": "Monitor growth."
        }
    ]

    recommendations = generate_recommendations(findings)

    assert len(recommendations) == 2
    assert recommendations[0]["priority"] == "High"
    assert recommendations[1]["priority"] == "Medium"
