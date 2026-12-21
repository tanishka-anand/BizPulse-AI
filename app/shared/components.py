
import pandas as pd
import streamlit as st


def render_page_header(title, description):
    """Render a consistent page heading."""

    st.title(title)
    st.caption(description)
    st.divider()


def render_intelligence_evidence(finding, show_heading=True):
    """Display structured intelligence evidence in a readable format."""

    evidence = finding["evidence"]
    title = finding["title"]

    if show_heading:
        st.markdown("**Supporting Evidence**")

    if title == "Revenue Performance Risk":

        primary_evidence = evidence.get("primary_evidence", {})
        supporting_evidence = evidence.get("supporting_evidence", [])

        st.markdown("**Revenue Movement**")

        if "change_percentage" in primary_evidence:
            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Revenue Change",
                f"{primary_evidence['change_percentage']:+.2f}%"
            )

            col2.metric(
                "Previous Period Revenue",
                f"${primary_evidence['previous_revenue']:,.2f}"
            )

            col3.metric(
                "Recent Period Revenue",
                f"${primary_evidence['recent_revenue']:,.2f}"
            )

        elif "observations" in primary_evidence:
            render_intelligence_evidence(
                {
                    "title": "Unusually Low Revenue Observations",
                    "evidence": primary_evidence
                },
                show_heading=False
            )

        if supporting_evidence:
            st.markdown("**Additional Statistical Signals**")

            for supporting_finding in supporting_evidence:
                st.caption(supporting_finding["title"])

                render_intelligence_evidence(
                    {
                        "title": supporting_finding["title"],
                        "evidence": supporting_finding["evidence"]
                    },
                    show_heading=False
                )

        st.caption(
            "Combined findings represent related revenue risk signals. "
            "Statistical anomalies require investigation and are not "
            "confirmed business problems."
        )

    elif title in [
        "Recent Revenue Decline",
        "Recent Revenue Growth"
    ]:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Revenue Change",
            f"{evidence['change_percentage']:+.2f}%"
        )

        col2.metric(
            "Previous Period Revenue",
            f"${evidence['previous_revenue']:,.2f}"
        )

        col3.metric(
            "Recent Period Revenue",
            f"${evidence['recent_revenue']:,.2f}"
        )

    elif title in [
        "Unusually Low Revenue Observations",
        "Unusually High Revenue Observations"
    ]:

        st.caption(
            f"{evidence['anomaly_count']} unusual observation(s) detected."
        )

        anomaly_data = pd.DataFrame(evidence["observations"])

        if not anomaly_data.empty:

            anomaly_data = anomaly_data.rename(
                columns={
                    "month": "Month",
                    "actual_revenue": "Actual Revenue ($)",
                    "historical_median": "Historical Median ($)",
                    "mad": "Median Absolute Deviation ($)",
                    "robust_z_score": "Robust Z-Score",
                    "deviation_percentage": "Deviation (%)",
                    "direction": "Detection"
                }
            )

            display_columns = [
                "Month",
                "Actual Revenue ($)",
                "Historical Median ($)",
                "Deviation (%)",
                "Robust Z-Score",
                "Detection"
            ]

            st.dataframe(
                anomaly_data[display_columns],
                width="stretch",
                hide_index=True,
                column_config={
                    "Actual Revenue ($)": st.column_config.NumberColumn(
                        format="$%.2f"
                    ),
                    "Historical Median ($)": st.column_config.NumberColumn(
                        format="$%.2f"
                    ),
                    "Deviation (%)": st.column_config.NumberColumn(
                        format="%.2f%%"
                    ),
                    "Robust Z-Score": st.column_config.NumberColumn(
                        format="%.2f"
                    )
                }
            )

        st.caption(
            "Anomalies are statistical signals requiring investigation, "
            "not confirmed business problems."
        )

    elif "previous_year" in evidence:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Revenue Growth",
            f"{evidence['growth_percentage']:+.2f}%"
        )

        col2.metric(
            f"{evidence['previous_year']} Revenue",
            f"${evidence['previous_revenue']:,.2f}"
        )

        col3.metric(
            f"{evidence['current_year']} Revenue",
            f"${evidence['current_revenue']:,.2f}"
        )

        st.caption(
            f"Comparison based on {evidence['months_compared']} "
            "comparable calendar months."
        )

    else:
        st.write("Supporting evidence is unavailable.")
