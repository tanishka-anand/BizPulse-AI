
import streamlit as st

from app.intelligence import generate_intelligence_findings
from app.recommendations import generate_recommendations
from app.shared.components import (
    render_page_header,
    render_intelligence_evidence,
)


def render_recommendations_page():
    """Render consolidated business recommendations and decision support."""

    render_page_header(
        "Business Recommendations",
        "Translate business performance signals into practical, evidence-backed actions."
    )

    st.caption(
        "Recommendations are generated from the complete dataset, "
        "independent of dashboard filters."
    )

    # --------------------------------------------------
    # GENERATE CONSOLIDATED RECOMMENDATIONS
    # --------------------------------------------------

    intelligence_findings = generate_intelligence_findings()

    recommendations = generate_recommendations(
        intelligence_findings
    )

    if not recommendations:

        st.info(
            "No actionable recommendations are currently available."
        )

        return

    # --------------------------------------------------
    # RECOMMENDATION SUMMARY
    # --------------------------------------------------

    high_priority = sum(
        1 for item in recommendations
        if item["priority"] == "High"
    )

    medium_priority = sum(
        1 for item in recommendations
        if item["priority"] == "Medium"
    )

    low_priority = sum(
        1 for item in recommendations
        if item["priority"] == "Low"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Recommendations",
        len(recommendations)
    )

    col2.metric(
        "High Priority",
        high_priority
    )

    col3.metric(
        "Medium Priority",
        medium_priority
    )

    col4.metric(
        "Low Priority",
        low_priority
    )

    st.divider()

    # --------------------------------------------------
    # RECOMMENDATION DETAILS
    # --------------------------------------------------

    st.header("Actionable Business Recommendations")

    for index, item in enumerate(recommendations, start=1):

        with st.container(border=True):

            st.subheader(
                f"{index}. {item['title']}"
            )

            priority = item["priority"]

            st.caption(
                f'{item["category"]} | Priority: {priority}'
            )

            if priority == "High":
                st.error("High Priority")

            elif priority == "Medium":
                st.warning("Medium Priority")

            else:
                st.info("Low Priority")

            st.markdown("**Business Observation**")

            st.write(item["observation"])

            evidence = item["evidence"]

            if evidence:

                render_intelligence_evidence(
                    {
                        "title": item["source_finding"],
                        "evidence": evidence
                    }
                )

            else:

                st.markdown("**Supporting Evidence**")

                st.write(
                    "No supporting evidence available."
                )

            st.markdown("**Potential Business Impact**")

            st.write(item["business_impact"])

            st.markdown("**Recommended Action**")

            st.write(item["recommendation"])

            st.markdown("**Action Steps**")

            for step in item["action_steps"]:

                st.markdown(
                    f"- {step}"
                )

    st.divider()

    st.caption(
        "Recommendations are rule-based decision-support suggestions. "
        "Validate them against operational context before taking action."
    )
