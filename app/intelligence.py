
import pandas as pd
import numpy as np

try:
    from app.analytics import get_monthly_performance
except ModuleNotFoundError:
    from analytics import get_monthly_performance


def _get_monthly_data():
    """Fetch and validate monthly revenue data."""

    monthly = get_monthly_performance().copy()

    required_columns = {"sales_month", "revenue"}

    if not required_columns.issubset(monthly.columns):
        raise ValueError(
            "Monthly performance data must contain "
            "'sales_month' and 'revenue' columns."
        )

    monthly["sales_month"] = pd.to_datetime(
        monthly["sales_month"], errors="coerce"
    )

    monthly["revenue"] = pd.to_numeric(
        monthly["revenue"], errors="coerce"
    )

    monthly = monthly.dropna(
        subset=["sales_month", "revenue"]
    )

    monthly["sales_month"] = (
        monthly["sales_month"].dt.to_period("M")
    )

    if monthly["sales_month"].duplicated().any():
        raise ValueError(
            "Duplicate monthly periods found in revenue data."
        )

    monthly = monthly.sort_values(
        "sales_month"
    ).reset_index(drop=True)

    return monthly


def analyze_revenue_trends():
    """Analyse monthly, year-over-year and recent revenue trends."""

    monthly = _get_monthly_data()

    if monthly.empty:
        return {
            "status": "insufficient_data",
            "message": "No monthly revenue data is available.",
            "monthly_changes": [],
            "year_over_year": [],
            "recent_period_comparison": None,
        }

    expected_months = pd.period_range(
        start=monthly["sales_month"].iloc[0],
        end=monthly["sales_month"].iloc[-1],
        freq="M"
    )

    if not monthly["sales_month"].reset_index(
        drop=True
    ).equals(pd.Series(expected_months)):
        raise ValueError(
            "Missing monthly periods found in revenue data."
        )

    monthly_changes = []

    # Month-over-month comparisons.
    for index in range(1, len(monthly)):
        previous = monthly.iloc[index - 1]
        current = monthly.iloc[index]

        previous_revenue = float(previous["revenue"])
        current_revenue = float(current["revenue"])

        if previous_revenue == 0:
            continue

        change_percentage = (
            (current_revenue - previous_revenue)
            / previous_revenue
        ) * 100

        direction = (
            "Increased" if change_percentage > 0
            else "Decreased" if change_percentage < 0
            else "Unchanged"
        )

        monthly_changes.append({
            "month": str(current["sales_month"]),
            "previous_month": str(previous["sales_month"]),
            "revenue": round(current_revenue, 2),
            "previous_revenue": round(previous_revenue, 2),
            "change_percentage": round(change_percentage, 2),
            "direction": direction,
        })

    # Year-over-year comparisons.
    monthly["year"] = monthly["sales_month"].map(
        lambda period: period.year
    )

    monthly["month_number"] = monthly["sales_month"].map(
        lambda period: period.month
    )

    year_over_year = []

    for year in sorted(monthly["year"].unique()):
        previous_year = monthly[monthly["year"] == year - 1]
        current_year = monthly[monthly["year"] == year]

        comparable_months = sorted(
            set(previous_year["month_number"])
            .intersection(current_year["month_number"])
        )

        if not comparable_months:
            continue

        previous_revenue = float(
            previous_year[
                previous_year["month_number"].isin(comparable_months)
            ]["revenue"].sum()
        )

        current_revenue = float(
            current_year[
                current_year["month_number"].isin(comparable_months)
            ]["revenue"].sum()
        )

        if previous_revenue == 0:
            continue

        growth_percentage = (
            (current_revenue - previous_revenue)
            / previous_revenue
        ) * 100

        year_over_year.append({
            "previous_year": int(year - 1),
            "current_year": int(year),
            "months_compared": len(comparable_months),
            "previous_revenue": round(previous_revenue, 2),
            "current_revenue": round(current_revenue, 2),
            "growth_percentage": round(growth_percentage, 2),
        })

    # Recent three-month comparison.
    recent_period_comparison = None

    if len(monthly) >= 6:
        previous_period = monthly.iloc[-6:-3]
        recent_period = monthly.iloc[-3:]

        previous_revenue = float(
            previous_period["revenue"].sum()
        )

        recent_revenue = float(
            recent_period["revenue"].sum()
        )

        if previous_revenue != 0:
            change_percentage = (
                (recent_revenue - previous_revenue)
                / previous_revenue
            ) * 100

            recent_period_comparison = {
                "previous_period_start": str(
                    previous_period.iloc[0]["sales_month"]
                ),
                "previous_period_end": str(
                    previous_period.iloc[-1]["sales_month"]
                ),
                "recent_period_start": str(
                    recent_period.iloc[0]["sales_month"]
                ),
                "recent_period_end": str(
                    recent_period.iloc[-1]["sales_month"]
                ),
                "previous_revenue": round(previous_revenue, 2),
                "recent_revenue": round(recent_revenue, 2),
                "change_percentage": round(change_percentage, 2),
                "direction": (
                    "Increased" if change_percentage > 0
                    else "Decreased" if change_percentage < 0
                    else "Unchanged"
                ),
            }

    return {
        "status": "success",
        "monthly_changes": monthly_changes,
        "year_over_year": year_over_year,
        "recent_period_comparison": recent_period_comparison,
    }


def detect_revenue_anomalies(window=6, threshold=3.5):
    """
    Detect unusual monthly revenue using a rolling historical
    median and Median Absolute Deviation (MAD).
    """

    if (
        not isinstance(window, int)
        or isinstance(window, bool)
        or window < 3
    ):
        raise ValueError(
            "Window must be an integer of at least 3."
        )

    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError(
            "Threshold must be a positive finite number."
        )

    monthly = _get_monthly_data()

    if len(monthly) <= window:
        return {
            "status": "insufficient_data",
            "message": (
                f"At least {window + 1} consecutive months "
                "are required."
            ),
            "anomalies": [],
            "observations_evaluated": 0,
        }

    revenues = monthly["revenue"].to_numpy(dtype=float)

    anomalies = []
    observations_evaluated = 0

    for index in range(window, len(monthly)):
        historical_revenue = revenues[index - window:index]
        current_revenue = float(revenues[index])

        historical_median = float(
            np.median(historical_revenue)
        )

        absolute_deviations = np.abs(
            historical_revenue - historical_median
        )

        mad = float(np.median(absolute_deviations))

        observations_evaluated += 1

        if mad == 0:
            continue

        robust_z_score = (
            0.6745
            * (current_revenue - historical_median)
            / mad
        )

        if abs(robust_z_score) >= threshold:
            direction = (
                "Unusually High"
                if robust_z_score > 0
                else "Unusually Low"
            )

            deviation_percentage = (
                (current_revenue - historical_median)
                / historical_median
                * 100
                if historical_median != 0
                else None
            )

            anomalies.append({
                "month": str(
                    monthly.iloc[index]["sales_month"]
                ),
                "actual_revenue": round(current_revenue, 2),
                "historical_median": round(historical_median, 2),
                "mad": round(mad, 2),
                "robust_z_score": round(robust_z_score, 2),
                "deviation_percentage": (
                    round(deviation_percentage, 2)
                    if deviation_percentage is not None
                    else None
                ),
                "direction": direction,
            })

    return {
        "status": "success",
        "method": "Rolling Median Absolute Deviation (MAD)",
        "window_months": window,
        "threshold": threshold,
        "observations_evaluated": observations_evaluated,
        "anomalies": anomalies,
    }


def generate_intelligence_findings():
    """
    Combine revenue trends and anomaly detection into
    prioritized, evidence-based business findings.
    """

    trends = analyze_revenue_trends()
    anomaly_results = detect_revenue_anomalies()

    findings = []

    # 1. Recent revenue movement.
    recent = trends.get("recent_period_comparison")

    if recent:
        change = recent["change_percentage"]

        if change <= -10:
            priority = "High"
        elif change < 0:
            priority = "Medium"
        elif change >= 10:
            priority = "Medium"
        else:
            priority = "Low"

        if change < 0:
            findings.append({
                "category": "Revenue Trend",
                "finding_type": "Risk",
                "priority": priority,
                "title": "Recent Revenue Decline",
                "observation": (
                    f"Revenue decreased by {abs(change):.2f}% "
                    f"from ${recent['previous_revenue']:,.2f} "
                    f"({recent['previous_period_start']} to "
                    f"{recent['previous_period_end']}) to "
                    f"${recent['recent_revenue']:,.2f} "
                    f"({recent['recent_period_start']} to "
                    f"{recent['recent_period_end']})."
                ),
                "evidence": {
                    "change_percentage": change,
                    "previous_revenue": recent["previous_revenue"],
                    "recent_revenue": recent["recent_revenue"],
                },
                "recommendation": (
                    "Compare product, category and store revenue "
                    "across both periods to identify where the "
                    "decline is concentrated. Investigate the "
                    "largest contributors before deciding on "
                    "operational changes."
                ),
            })

        elif change > 0:
            findings.append({
                "category": "Revenue Trend",
                "finding_type": "Opportunity",
                "priority": priority,
                "title": "Recent Revenue Growth",
                "observation": (
                    f"Revenue increased by {change:.2f}% "
                    f"from ${recent['previous_revenue']:,.2f} "
                    f"to ${recent['recent_revenue']:,.2f} "
                    "across the two compared three-month periods."
                ),
                "evidence": {
                    "change_percentage": change,
                    "previous_revenue": recent["previous_revenue"],
                    "recent_revenue": recent["recent_revenue"],
                },
                "recommendation": (
                    "Identify which products, categories and stores "
                    "contributed most to the increase. Evaluate "
                    "whether the improvement is consistent before "
                    "expanding inventory or operational capacity."
                ),
            })

    # 2. Revenue anomalies.
    anomalies = anomaly_results.get("anomalies", [])

    low_anomalies = [
        item for item in anomalies
        if item["direction"] == "Unusually Low"
    ]

    high_anomalies = [
        item for item in anomalies
        if item["direction"] == "Unusually High"
    ]

    if low_anomalies:
        anomaly_months = ", ".join(
            item["month"] for item in low_anomalies
        )

        priority = (
            "High" if len(low_anomalies) >= 2
            else "Medium"
        )

        findings.append({
            "category": "Anomaly Detection",
            "finding_type": "Risk",
            "priority": priority,
            "title": "Unusually Low Revenue Observations",
            "observation": (
                f"{len(low_anomalies)} month(s) showed revenue "
                f"below the rolling historical baseline: "
                f"{anomaly_months}. "
                "These observations exceeded the configured "
                "robust MAD threshold."
            ),
            "evidence": {
                "months": anomaly_months,
                "anomaly_count": len(low_anomalies),
                "observations": low_anomalies,
            },
            "recommendation": (
                "Investigate the affected months by comparing "
                "product, category and store performance against "
                "their preceding periods. Check whether the "
                "movement is associated with a broad decline or "
                "a smaller number of business segments."
            ),
        })

    if high_anomalies:
        anomaly_months = ", ".join(
            item["month"] for item in high_anomalies
        )

        findings.append({
            "category": "Anomaly Detection",
            "finding_type": "Opportunity",
            "priority": "Medium",
            "title": "Unusually High Revenue Observations",
            "observation": (
                f"{len(high_anomalies)} month(s) showed revenue "
                f"above the rolling historical baseline: "
                f"{anomaly_months}."
            ),
            "evidence": {
                "months": anomaly_months,
                "anomaly_count": len(high_anomalies),
                "observations": high_anomalies,
            },
            "recommendation": (
                "Identify the products, categories and stores "
                "contributing to these unusually high results. "
                "Check whether the performance was sustained "
                "or limited to a single period."
            ),
        })

    # 3. Year-over-year performance.
    for comparison in trends.get("year_over_year", []):
        growth = comparison["growth_percentage"]

        if growth >= 10:
            priority = "Medium"
        elif growth > 0:
            priority = "Low"
        elif growth <= -10:
            priority = "High"
        else:
            priority = "Medium"

        if growth > 0:
            finding_type = "Opportunity"
            title = "Positive Year-over-Year Revenue Growth"
            recommendation = (
                "Identify the categories and stores contributing "
                "to year-over-year growth. Monitor whether the "
                "performance is broad-based and sustainable."
            )
        elif growth < 0:
            finding_type = "Risk"
            title = "Year-over-Year Revenue Contraction"
            recommendation = (
                "Compare matching months across years at product, "
                "category and store level to locate the largest "
                "revenue declines."
            )
        else:
            continue

        findings.append({
            "category": "Year-over-Year Performance",
            "finding_type": finding_type,
            "priority": priority,
            "title": title,
            "observation": (
                f"Revenue {('grew' if growth > 0 else 'declined')} "
                f"by {abs(growth):.2f}% across "
                f"{comparison['months_compared']} comparable months "
                f"from {comparison['previous_year']} to "
                f"{comparison['current_year']}."
            ),
            "evidence": comparison,
            "recommendation": recommendation,
        })

    # Sort findings by priority.
    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2,
    }

    findings.sort(
        key=lambda item: priority_order[item["priority"]]
    )

    return findings
