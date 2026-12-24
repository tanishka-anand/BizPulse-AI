
import streamlit as st

from app.report_generator import (
    collect_report_data,
    generate_ai_report_narrative,
)

from app.report_pdf import generate_pdf_report

from app.shared.components import render_page_header


def render_reports_page():
    render_page_header(
        "Business Reports",
        "Generate downloadable business performance reports with AI-powered analysis.",
    )

    st.write(
        "Create a comprehensive business report containing KPIs, "
        "product and category performance, store analysis, revenue "
        "trends, inventory health, business insights and recommendations."
    )

    st.info(
        "Reports use the complete dataset, independent of dashboard filters. "
        "Generating a report makes one Groq API request for its AI narrative. "
        "This may consume your available free-tier API quota. "
        "No paid upgrade or payment is initiated."
    )

    if "report_pdf_bytes" not in st.session_state:
        st.session_state.report_pdf_bytes = None

    if "report_data" not in st.session_state:
        st.session_state.report_data = None

    if "report_narrative" not in st.session_state:
        st.session_state.report_narrative = None

    if "report_ai_error" not in st.session_state:
        st.session_state.report_ai_error = None

    if st.button(
        "Generate Business Report",
        type="primary",
        use_container_width=True,
        key="generate_business_report",
    ):
        st.session_state.report_pdf_bytes = None
        st.session_state.report_data = None
        st.session_state.report_narrative = None
        st.session_state.report_ai_error = None

        try:
            with st.spinner("Collecting business performance data..."):
                report_data = collect_report_data()

            st.session_state.report_data = report_data

            try:
                with st.spinner("Generating AI business commentary..."):
                    narrative = generate_ai_report_narrative(report_data)

                st.session_state.report_narrative = narrative

            except Exception as ai_error:
                st.session_state.report_ai_error = str(ai_error)

            with st.spinner("Building your PDF report..."):
                pdf_bytes = generate_pdf_report(
                    report_data,
                    ai_narrative=st.session_state.report_narrative,
                )

            st.session_state.report_pdf_bytes = pdf_bytes

            st.success("Business report generated successfully.")

            if st.session_state.report_ai_error:
                st.warning(
                    "The PDF was generated, but AI commentary was unavailable. "
                    "The report still contains its analytical sections and methodology."
                )

        except Exception as report_error:
            st.session_state.report_pdf_bytes = None
            st.error(f"Report generation failed: {report_error}")

    if st.session_state.report_pdf_bytes:

        report_data = st.session_state.report_data

        st.divider()
        st.subheader("Report Preview")

        metadata = report_data["metadata"]
        report_kpis = report_data["kpis"]

        st.caption(
            f"Reporting Period: "
            f"{metadata['reporting_period']['start']} – "
            f"{metadata['reporting_period']['end']}"
        )

        # Give Total Revenue additional width to prevent truncation.
        col1, col2, col3 = st.columns([1.4, 1.4, 1])

        with col1:
            with st.container(border=True):
                st.metric(
                    "Total Revenue",
                    f"${report_kpis['total_revenue']:,.2f}",
                )

        with col2:
            with st.container(border=True):
                st.metric(
                    "Gross Profit",
                    f"${report_kpis['gross_profit']:,.2f}",
                )

        with col3:
            with st.container(border=True):
                st.metric(
                    "Gross Profit Margin",
                    f"{report_kpis['gross_profit_margin']:.2f}%",
                )

        if st.session_state.report_narrative:
            with st.expander("AI-Generated Executive Summary"):
                st.markdown(st.session_state.report_narrative)

        else:
            st.warning(
                "AI-generated narrative is unavailable. "
                "The PDF contains the analytical sections and methodology."
            )

        st.download_button(
            label="Download Business Report (PDF)",
            data=st.session_state.report_pdf_bytes,
            file_name="bizpulse_business_report.pdf",
            mime="application/pdf",
            use_container_width=True,
            key="download_business_report",
        )
