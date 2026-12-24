import streamlit as st

from app.intelligence import generate_intelligence_findings
from app.recommendations import generate_recommendations
from app.shared.components import (
    render_page_header,
    render_intelligence_evidence,
    render_priority,
)


def render_recommendations_page():
    render_page_header(
        "Business Recommendations",
        "Translate business performance signals into practical, evidence-backed actions.",
    )

    st.caption(
        "Recommendations are generated from the complete dataset "
        "and are independent of dashboard filters."
    )

    intelligence_findings = generate_intelligence_findings()
    recommendations = generate_recommendations(intelligence_findings)

    if not recommendations:
        st.info("No actionable recommendations are currently available.")
        return

    high_priority = sum(
        1 for item in recommendations if item["priority"] == "High"
    )
    medium_priority = sum(
        1 for item in recommendations if item["priority"] == "Medium"
    )
    low_priority = sum(
        1 for item in recommendations if item["priority"] == "Low"
    )

    st.subheader("Recommendation Overview")

    col1, col2, col3, col4 = st.columns(4)

    metrics = [
        ("Total Recommendations", len(recommendations)),
        ("High Priority", high_priority),
        ("Medium Priority", medium_priority),
        ("Low Priority", low_priority),
    ]

    for column, (label, value) in zip(
        [col1, col2, col3, col4],
        metrics,
    ):
        with column:
            with st.container(border=True):
                st.metric(label, value)

    st.divider()

    st.subheader("Actionable Business Recommendations")

    for index, item in enumerate(recommendations, start=1):

        with st.container(border=True):

            header_col, priority_col = st.columns(
                [4, 1],
                vertical_alignment="center",
            )

            with header_col:
                st.markdown(f"### {index}. {item['title']}")
                st.caption(item["category"])

            with priority_col:
                render_priority(item["priority"])

            st.divider()

            st.markdown("**Business Observation**")
            st.write(item["observation"])

            evidence = item.get("evidence")

            if evidence:
                with st.expander("View supporting evidence"):
                    render_intelligence_evidence(
                        {
                            "title": item["source_finding"],
                            "evidence": evidence,
                        },
                        show_heading=False,
                    )
            else:
                st.caption("No additional supporting evidence available.")

            impact_col, action_col = st.columns(2)

            with impact_col:
                st.markdown("**Potential Business Impact**")
                st.write(item["business_impact"])

            with action_col:
                st.markdown("**Recommended Action**")
                st.write(item["recommendation"])

            st.markdown("**Action Steps**")

            action_steps = item.get("action_steps", [])

            if action_steps:
                for step_number, step in enumerate(
                    action_steps,
                    start=1,
                ):
                    st.markdown(f"{step_number}. {step}")
            else:
                st.caption("No specific action steps provided.")

    st.divider()

    st.caption(
        "Recommendations are rule-based decision-support suggestions. "
        "Validate them against operational context before taking action."
    )