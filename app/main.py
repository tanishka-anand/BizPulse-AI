import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
import streamlit as st

from app.pages.overview import render_overview_page
from app.pages.intelligence import render_intelligence_page
from app.pages.recommendations import render_recommendations_page
from app.pages.reports import render_reports_page
from app.pages.ai_analyst import render_ai_analyst_page

from app.shared.components import inject_global_styles


st.set_page_config(
    page_title="BizPulse AI | Business Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_global_styles()


# --------------------------------------------------
# APPLICATION PAGES
# --------------------------------------------------

overview = st.Page(
    render_overview_page,
    title="Overview",
    icon=":material/dashboard:",
    default=True,
)

intelligence = st.Page(
    render_intelligence_page,
    title="Intelligence",
    icon=":material/insights:",
)

recommendations = st.Page(
    render_recommendations_page,
    title="Recommendations",
    icon=":material/lightbulb:",
)

reports = st.Page(
    render_reports_page,
    title="Reports",
    icon=":material/description:",
)

ai_analyst = st.Page(
    render_ai_analyst_page,
    title="AI Analyst",
    icon=":material/smart_toy:",
)


pages = [
    overview,
    intelligence,
    recommendations,
    reports,
    ai_analyst,
]


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

navigation = st.navigation(
    pages,
    position="hidden",
)


# --------------------------------------------------
# SIDEBAR BRANDING — NATIVE STREAMLIT COMPONENTS
# --------------------------------------------------

with st.sidebar:

    st.caption("BUSINESS INTELLIGENCE")

    st.markdown("## BizPulse AI")

    st.caption(
        "Intelligence for better business decisions."
    )

    st.divider()

    st.page_link(
        overview,
        label="Overview",
        icon=":material/dashboard:",
    )

    st.page_link(
        intelligence,
        label="Intelligence",
        icon=":material/insights:",
    )

    st.page_link(
        recommendations,
        label="Recommendations",
        icon=":material/lightbulb:",
    )

    st.page_link(
        reports,
        label="Reports",
        icon=":material/description:",
    )

    st.page_link(
        ai_analyst,
        label="AI Analyst",
        icon=":material/smart_toy:",
    )

    st.divider()

    st.caption("DECISION SUPPORT · ANALYTICS · INSIGHTS")


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

navigation.run()