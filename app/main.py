import streamlit as st

st.set_page_config(
    page_title="BizPulse AI",
    page_icon="📊",
    layout="wide"
)

st.title("BizPulse AI")
st.subheader("Your AI-powered Business Intelligence Assistant")

st.write(
    "Turn business data into meaningful insights, "
    "visualizations, and actionable recommendations."
)

st.success("Application initialized successfully!")

st.sidebar.title("Navigation")
st.sidebar.info("Your analytics workspace is being built.")