
from app.intelligence import (
    analyze_revenue_trends,
    detect_revenue_anomalies,
    generate_intelligence_findings,
)


def test_revenue_trends_return_success():
    result = analyze_revenue_trends()

    assert result["status"] == "success"
    assert len(result["monthly_changes"]) > 0
    assert len(result["year_over_year"]) > 0
    assert result["recent_period_comparison"] is not None


def test_year_over_year_growth_is_correct():
    result = analyze_revenue_trends()

    comparison = result["year_over_year"][0]

    assert comparison["previous_year"] == 2022
    assert comparison["current_year"] == 2023
    assert comparison["months_compared"] == 9
    assert comparison["growth_percentage"] == 30.86


def test_recent_three_month_comparison_is_correct():
    result = analyze_revenue_trends()

    comparison = result["recent_period_comparison"]

    assert comparison["change_percentage"] == -12.75
    assert comparison["direction"] == "Decreased"


def test_anomaly_detection_returns_expected_months():
    result = detect_revenue_anomalies()

    assert result["status"] == "success"

    months = [
        anomaly["month"]
        for anomaly in result["anomalies"]
    ]

    assert months == ["2023-08", "2023-09"]


def test_anomaly_detection_uses_rolling_mad():
    result = detect_revenue_anomalies()

    assert result["method"] == (
        "Rolling Median Absolute Deviation (MAD)"
    )

    assert result["window_months"] == 6
    assert result["threshold"] == 3.5


def test_intelligence_findings_have_required_fields():
    findings = generate_intelligence_findings()

    required_fields = {
        "category",
        "finding_type",
        "priority",
        "title",
        "observation",
        "evidence",
        "recommendation",
    }

    assert len(findings) >= 1

    for finding in findings:
        assert required_fields.issubset(finding.keys())


def test_intelligence_findings_are_prioritized():
    findings = generate_intelligence_findings()

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2,
    }

    priorities = [
        priority_order[finding["priority"]]
        for finding in findings
    ]

    assert priorities == sorted(priorities)
