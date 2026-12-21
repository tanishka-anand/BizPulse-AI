
import streamlit as st

from app.pages.overview import render_overview_page
from app.pages.intelligence import render_intelligence_page
from app.pages.recommendations import render_recommendations_page
from app.pages.reports import render_reports_page
from app.pages.ai_analyst import render_ai_analyst_page


st.set_page_config(
    page_title="BizPulse AI | Business Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Define application pages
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

# Disable automatic navigation rendering
navigation = st.navigation(pages, position="hidden")

# Custom sidebar
with st.sidebar:

    st.markdown(
        """
        <div style="padding: 10px 0 18px 0;">
            <h2 style="margin-bottom: 5px;">BizPulse AI</h2>
            <p style="color: #808080; font-size: 14px; margin: 0;">
                Intelligence for better business decisions.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.page_link(overview, label="Overview", icon=":material/dashboard:")
    st.page_link(intelligence, label="Intelligence", icon=":material/insights:")
    st.page_link(recommendations, label="Recommendations", icon=":material/lightbulb:")
    st.page_link(reports, label="Reports", icon=":material/description:")
    st.page_link(ai_analyst, label="AI Analyst", icon=":material/smart_toy:")

# Run selected page
navigation.run()
