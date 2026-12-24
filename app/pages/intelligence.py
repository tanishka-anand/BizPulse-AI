
import streamlit as st

from app.insights import generate_business_insights
from app.intelligence import generate_intelligence_findings
from app.shared.components import (
    render_page_header,
    render_intelligence_evidence,
)


def render_intelligence_page():
    """Render business insights and automated intelligence findings."""

    render_page_header(
        "Business Intelligence",
        "Discover business trends, performance patterns, risks and growth opportunities."
    )

    # --------------------------------------------------
    # BUSINESS INSIGHTS
    # --------------------------------------------------

    st.header("Business Insights")

    st.caption(
        "These insights are calculated using the complete dataset, "
        "independent of dashboard filters."
    )

    insights = generate_business_insights()

    if insights:

        for insight in insights:

            with st.container(border=True):

                st.subheader(insight["title"])

                st.caption(
                    f'{insight["category"]} | '
                    f'Priority: {insight["priority"]}'
                )

                st.write(insight["observation"])

                st.markdown(
                    f'**Recommendation:** {insight["recommendation"]}'
                )

    else:
        st.info("No business insights are currently available.")

    st.divider()

    # --------------------------------------------------
    # AUTOMATED BUSINESS INTELLIGENCE
    # --------------------------------------------------

    st.header("Automated Business Intelligence")

    st.write(
        "Discover revenue trends, unusual performance patterns, "
        "business risks and growth opportunities."
    )

    st.caption(
        "Automated intelligence findings use the complete dataset, "
        "independent of dashboard filters."
    )

    intelligence_findings = generate_intelligence_findings()

    if intelligence_findings:

        for finding in intelligence_findings:

            with st.container(border=True):

                st.subheader(finding["title"])

                st.caption(
                    f'{finding["category"]} | '
                    f'{finding["finding_type"]} | '
                    f'Priority: {finding["priority"]}'
                )

                st.write(finding["observation"])

                render_intelligence_evidence(finding)

                st.markdown("**Recommended Action**")

                st.write(finding["recommendation"])

    else:

        st.info(
            "No significant business intelligence findings available."
        )

    st.divider()


    # --------------------------------------------------
    # METHODOLOGY
    # --------------------------------------------------

    st.divider()

    with st.container(border=True):

        st.subheader("Understanding Automated Findings")

        st.write(
            "Automated findings are generated using rule-based analysis "
            "and statistical methods."
        )

        st.write(
            "Statistical anomalies are signals requiring investigation, "
            "not confirmed business problems. Review all findings in "
            "the context of actual business operations before making decisions."
        )
