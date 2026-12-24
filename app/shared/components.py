import pandas as pd
import streamlit as st


def inject_global_styles():
    """Apply consistent BizPulse AI styling across the application."""

    st.markdown(
        """
        <style>
        :root {
            --bp-ink: #172033;
            --bp-muted: #64748b;
            --bp-border: #e2e8f0;
            --bp-surface: #ffffff;
            --bp-accent: #2563eb;
            --bp-soft: #eff6ff;
        }

        .block-container {
            padding-top: 2.25rem;
            padding-bottom: 3rem;
            max-width: 1600px;
        }

        [data-testid="stSidebar"] {
            border-right: 1px solid var(--bp-border);
        }

        h1, h2, h3 {
            color: var(--bp-ink);
            letter-spacing: -0.025em;
        }

        h1 {
            font-weight: 750;
        }

        h2, h3 {
            font-weight: 680;
        }

        [data-testid="stMetric"] {
            padding: 0.35rem 0.15rem;
        }

        [data-testid="stMetricLabel"] p {
            color: var(--bp-muted);
            font-weight: 550;
        }

        [data-testid="stMetricValue"] {
            color: var(--bp-ink);
            font-weight: 700;
            letter-spacing: -0.035em;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: var(--bp-border);
            border-radius: 14px;
        }

        [data-testid="stButton"] button,
        [data-testid="stDownloadButton"] button {
            border-radius: 9px;
            font-weight: 600;
            min-height: 2.65rem;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid var(--bp-border);
            border-radius: 12px;
            overflow: hidden;
        }

        [data-testid="stAlert"] {
            border-radius: 10px;
        }

        hr {
            border-color: var(--bp-border);
        }

        @media (max-width: 800px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
                padding-top: 1.25rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title, description, eyebrow=None):

    st.title(title)

    st.markdown(
        f"""
        <p style="
            color: #64748b;
            font-size: 16px;
            line-height: 1.6;
            margin: 0 0 24px 0;
            padding: 0;
        ">
            {description}
        </p>
        """,
        unsafe_allow_html=True,
    )

    st.divider()


def style_plotly_figure(fig, height=None):
    """Apply consistent Plotly styling without changing chart data."""

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial, sans-serif",
            color="#334155",
            size=12,
        ),
        title_font=dict(
            color="#172033",
            size=16,
        ),
        margin=dict(
            l=18,
            r=18,
            t=24,
            b=18,
        ),
        hoverlabel=dict(
            bgcolor="#172033",
            bordercolor="#172033",
            font=dict(color="#ffffff"),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#edf2f7",
        zeroline=False,
        linecolor="#dbe3ed",
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#edf2f7",
        zeroline=False,
        linecolor="#dbe3ed",
    )

    if height is not None:
        fig.update_layout(height=height)

    return fig


def render_priority(priority):
    """Render a consistent priority label."""

    normalized = str(priority).strip().lower()

    colors = {
        "high": ("#b91c1c", "#fef2f2", "High priority"),
        "medium": ("#a16207", "#fffbeb", "Medium priority"),
        "low": ("#166534", "#f0fdf4", "Low priority"),
    }

    foreground, background, label = colors.get(
        normalized,
        ("#475569", "#f1f5f9", str(priority)),
    )

    st.markdown(
        f"""
        <span style="
            display: inline-block;
            padding: 4px 10px;
            border-radius: 999px;
            background: {background};
            color: {foreground};
            font-size: 0.78rem;
            font-weight: 700;
        ">
            {label}
        </span>
        """,
        unsafe_allow_html=True,
    )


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
                f"{primary_evidence['change_percentage']:+.2f}%",
            )

            col2.metric(
                "Previous Period Revenue",
                f"${primary_evidence['previous_revenue']:,.2f}",
            )

            col3.metric(
                "Recent Period Revenue",
                f"${primary_evidence['recent_revenue']:,.2f}",
            )

        elif "observations" in primary_evidence:

            render_intelligence_evidence(
                {
                    "title": "Unusually Low Revenue Observations",
                    "evidence": primary_evidence,
                },
                show_heading=False,
            )

        if supporting_evidence:

            with st.expander("Additional Statistical Signals"):

                for supporting_finding in supporting_evidence:

                    st.caption(supporting_finding["title"])

                    render_intelligence_evidence(
                        {
                            "title": supporting_finding["title"],
                            "evidence": supporting_finding["evidence"],
                        },
                        show_heading=False,
                    )

        st.caption(
            "Combined findings represent related revenue risk signals. "
            "Statistical anomalies require investigation and are not "
            "confirmed business problems."
        )

    elif title in [
        "Recent Revenue Decline",
        "Recent Revenue Growth",
    ]:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Revenue Change",
            f"{evidence['change_percentage']:+.2f}%",
        )

        col2.metric(
            "Previous Period Revenue",
            f"${evidence['previous_revenue']:,.2f}",
        )

        col3.metric(
            "Recent Period Revenue",
            f"${evidence['recent_revenue']:,.2f}",
        )

    elif title in [
        "Unusually Low Revenue Observations",
        "Unusually High Revenue Observations",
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
                    "direction": "Detection",
                }
            )

            display_columns = [
                "Month",
                "Actual Revenue ($)",
                "Historical Median ($)",
                "Deviation (%)",
                "Robust Z-Score",
                "Detection",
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
                    ),
                },
            )

        st.caption(
            "Anomalies are statistical signals requiring investigation, "
            "not confirmed business problems."
        )

    elif "previous_year" in evidence:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Revenue Growth",
            f"{evidence['growth_percentage']:+.2f}%",
        )

        col2.metric(
            f"{evidence['previous_year']} Revenue",
            f"${evidence['previous_revenue']:,.2f}",
        )

        col3.metric(
            f"{evidence['current_year']} Revenue",
            f"${evidence['current_revenue']:,.2f}",
        )

        st.caption(
            f"Comparison based on {evidence['months_compared']} "
            "comparable calendar months."
        )

    else:
        st.write("Supporting evidence is unavailable.")