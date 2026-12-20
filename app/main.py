
import streamlit as st
import plotly.express as px
import pandas as pd

from datetime import date

from analytics import (
    get_filter_options,
    get_business_kpis,
    get_top_products,
    get_category_performance,
    get_store_performance,
    get_monthly_performance,
    get_inventory_summary,
)
from insights import generate_business_insights
from intelligence import generate_intelligence_findings
from recommendations import generate_recommendations
from chatbot import run_chatbot
from report_generator import (
    collect_report_data,
    generate_ai_report_narrative,
)
from report_pdf import generate_pdf_report


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="BizPulse AI",
    page_icon="📊",
    layout="wide"
)


# --------------------------------------------------
# INTELLIGENCE EVIDENCE FORMATTER
# --------------------------------------------------


def render_intelligence_evidence(finding, show_heading=True):
    """Display structured intelligence evidence in a readable format."""

    evidence = finding["evidence"]
    title = finding["title"]

    if show_heading:
        st.markdown("**Supporting Evidence**")

    # Consolidated revenue risk: revenue decline + anomaly evidence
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
            render_intelligence_evidence({
                "title": "Unusually Low Revenue Observations",
                "evidence": primary_evidence
            }, show_heading=False)

        if supporting_evidence:
            st.markdown("**Additional Statistical Signals**")

            for supporting_finding in supporting_evidence:
                st.caption(supporting_finding["title"])

                render_intelligence_evidence({
                    "title": supporting_finding["title"],
                    "evidence": supporting_finding["evidence"]
                }, show_heading=False)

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

        anomaly_data = pd.DataFrame(
            evidence["observations"]
        )

        if not anomaly_data.empty:

            anomaly_data = anomaly_data.rename(columns={
                "month": "Month",
                "actual_revenue": "Actual Revenue ($)",
                "historical_median": "Historical Median ($)",
                "mad": "Median Absolute Deviation ($)",
                "robust_z_score": "Robust Z-Score",
                "deviation_percentage": "Deviation (%)",
                "direction": "Detection"
            })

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

# --------------------------------------------------
# APPLICATION HEADER
# --------------------------------------------------

st.title("BizPulse AI")

st.subheader("Your AI-powered Business Intelligence Assistant")

st.write(
    "Turn business data into meaningful insights, "
    "visualizations, and actionable recommendations."
)

st.sidebar.title("Navigation")
st.sidebar.info("Analytics Dashboard")

st.divider()


# --------------------------------------------------
# GLOBAL FILTER PANEL
# --------------------------------------------------

st.header("Dashboard Filters")

filter_options = get_filter_options()

min_date = filter_options["min_date"]
max_date = filter_options["max_date"]

store_lookup = {
    store["store_name"]: store["store_id"]
    for store in filter_options["stores"]
}

available_stores = list(store_lookup.keys())
available_categories = filter_options["categories"]

if "dashboard_date_range" not in st.session_state:
    st.session_state.dashboard_date_range = (
        min_date,
        max_date
    )

if "dashboard_stores" not in st.session_state:
    st.session_state.dashboard_stores = available_stores.copy()

if "dashboard_categories" not in st.session_state:
    st.session_state.dashboard_categories = available_categories.copy()


if st.button("Clear Filters"):

    st.session_state.dashboard_date_range = (
        min_date,
        max_date
    )

    st.session_state.dashboard_stores = available_stores.copy()

    st.session_state.dashboard_categories = available_categories.copy()

    st.rerun()


filter_col1, filter_col2 = st.columns(2)

with filter_col1:

    selected_dates = st.date_input(
        "Sales Date Range",
        min_value=min_date,
        max_value=max_date,
        key="dashboard_date_range"
    )

with filter_col2:

    selected_stores = st.multiselect(
        "Select Stores",
        options=available_stores,
        key="dashboard_stores"
    )

selected_categories = st.multiselect(
    "Select Product Categories",
    options=available_categories,
    key="dashboard_categories"
)


selected_store_ids = [
    store_lookup[name]
    for name in selected_stores
]


if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

    start_date, end_date = selected_dates

elif isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 1:

    start_date = selected_dates[0]
    end_date = selected_dates[0]

else:

    start_date = selected_dates
    end_date = selected_dates


# --------------------------------------------------
# FILTERED ANALYTICS
# --------------------------------------------------

if not selected_stores or not selected_categories:

    st.warning(
        "Select at least one store and one product category "
        "to display sales analytics."
    )

    st.stop()


analytics_filters = {
    "start_date": start_date,
    "end_date": end_date,
    "store_ids": selected_store_ids,
    "categories": selected_categories
}

st.caption(
    f"Showing sales analytics from {start_date} to {end_date} "
    f"for {len(selected_stores)} store(s) and "
    f"{len(selected_categories)} product categor(ies)."
)

st.divider()


# --------------------------------------------------
# BUSINESS KPIs
# --------------------------------------------------

st.header("Business Performance Overview")

kpis = get_business_kpis(**analytics_filters)

col1, col2, col3, col4 = st.columns(4)

revenue = kpis["total_revenue"]

revenue_display = (
    f"${revenue / 1_000_000:.2f}M"
    if abs(revenue) >= 1_000_000
    else f"${revenue:,.2f}"
)

col1.metric("Total Revenue", revenue_display)

col2.metric(
    "Gross Profit",
    f"${kpis['gross_profit']:,.2f}"
)

col3.metric(
    "Gross Profit Margin",
    f"{kpis['gross_profit_margin']:.2f}%"
)

col4.metric(
    "Total Transactions",
    f"{kpis['total_transactions']:,}"
)

col5, col6, col7 = st.columns(3)

col5.metric(
    "Units Sold",
    f"{kpis['total_units_sold']:,}"
)

col6.metric(
    "Average Selling Price",
    f"${kpis['average_selling_price']:.2f}"
)

col7.metric(
    "Cost of Goods Sold",
    f"${kpis['total_cogs']:,.2f}"
)

st.divider()


# --------------------------------------------------
# PRODUCT PERFORMANCE
# --------------------------------------------------

st.header("Product Performance")

top_products = get_top_products(
    **analytics_filters
)

if not top_products.empty:

    fig_products = px.bar(
        top_products,
        x="revenue",
        y="Product_Name",
        orientation="h",
        title="Top 10 Products by Revenue",
        labels={
            "revenue": "Revenue ($)",
            "Product_Name": "Product"
        }
    )

    fig_products.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig_products, width="stretch")

else:
    st.info("No product performance data for the selected filters.")

st.divider()


# --------------------------------------------------
# CATEGORY PERFORMANCE
# --------------------------------------------------

st.header("Category Performance")

category_data = get_category_performance(
    **analytics_filters
)

if not category_data.empty:

    fig_category = px.bar(
        category_data,
        x="Product_Category",
        y="revenue",
        title="Revenue by Product Category",
        labels={
            "Product_Category": "Category",
            "revenue": "Revenue ($)"
        },
        text_auto=".2s"
    )

    st.plotly_chart(fig_category, width="stretch")

else:
    st.info("No category performance data for the selected filters.")

st.divider()


# --------------------------------------------------
# MONTHLY PERFORMANCE
# --------------------------------------------------

st.header("Monthly Revenue Trend")

monthly_data = get_monthly_performance(
    **analytics_filters
)

if not monthly_data.empty:

    fig_monthly = px.line(
        monthly_data,
        x="sales_month",
        y="revenue",
        markers=True,
        title="Monthly Revenue",
        labels={
            "sales_month": "Month",
            "revenue": "Revenue ($)"
        }
    )

    st.plotly_chart(fig_monthly, width="stretch")

else:
    st.info("No monthly performance data for the selected filters.")

st.divider()


# --------------------------------------------------
# STORE PERFORMANCE
# --------------------------------------------------

st.header("Store Performance")

store_data = get_store_performance(
    **analytics_filters
)

if not store_data.empty:

    store_display = store_data.head(10).copy()

    store_display = store_display.rename(columns={
        "Store_Name": "Store",
        "Store_City": "City",
        "units_sold": "Units Sold",
        "revenue": "Revenue ($)",
        "gross_profit": "Gross Profit ($)"
    })

    st.dataframe(
        store_display,
        width="stretch",
        hide_index=True,
        column_config={
            "Revenue ($)": st.column_config.NumberColumn(
                format="$%.2f"
            ),
            "Gross Profit ($)": st.column_config.NumberColumn(
                format="$%.2f"
            ),
            "Units Sold": st.column_config.NumberColumn(
                format="%d"
            )
        }
    )

else:
    st.info("No store performance data for the selected filters.")

st.divider()


# --------------------------------------------------
# INVENTORY HEALTH
# --------------------------------------------------

st.header("Inventory Health")

st.caption(
    "Inventory health represents the current database snapshot "
    "and is not affected by sales date filters."
)

inventory_data = get_inventory_summary()

inventory_counts = dict(
    zip(
        inventory_data["stock_status"],
        inventory_data["product_store_combinations"]
    )
)

inventory_statuses = [
    "Out of Stock",
    "Critical Stock",
    "Low Stock",
    "Healthy Stock"
]

inventory_values = [
    inventory_counts.get(status, 0)
    for status in inventory_statuses
]

inventory_chart_data = {
    "Stock Status": inventory_statuses,
    "Product-Store Combinations": inventory_values
}

fig_inventory = px.pie(
    inventory_chart_data,
    names="Stock Status",
    values="Product-Store Combinations",
    title="Inventory Health Distribution",
    hole=0.45
)

st.plotly_chart(fig_inventory, width="stretch")

st.success("Analytics dashboard loaded successfully!")

st.divider()


# --------------------------------------------------
# EXISTING BUSINESS INSIGHTS
# --------------------------------------------------

st.header("Business Insights")

st.caption(
    "These insights are calculated using the complete dataset, "
    "independent of the dashboard filters."
)

insights = generate_business_insights()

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
    "Automated intelligence findings currently use the complete "
    "dataset, independent of dashboard filters."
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

st.caption(
    "Automated findings are generated using rule-based analysis "
    "and statistical methods. They should be reviewed in business context."
)

st.divider()


# --------------------------------------------------
# BUSINESS RECOMMENDATIONS & DECISION SUPPORT
# --------------------------------------------------

st.header("Business Recommendations & Decision Support")

st.write(
    "Convert identified business trends and performance signals "
    "into practical actions, with supporting evidence and priority levels."
)

st.caption(
    "Recommendations are generated from the complete dataset's "
    "automated intelligence findings, independent of dashboard filters."
)

recommendations = generate_recommendations(
    intelligence_findings
)

if recommendations:

    for item in recommendations:

        with st.container(border=True):

            st.subheader(item["title"])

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

                render_intelligence_evidence({
                    "title": item["source_finding"],
                    "evidence": evidence
                })

            else:

                st.markdown("**Supporting Evidence**")
                st.write("No supporting evidence available.")

            st.markdown("**Potential Business Impact**")
            st.write(item["business_impact"])

            st.markdown("**Recommended Action**")
            st.write(item["recommendation"])

            st.markdown("**Action Steps**")

            for step in item["action_steps"]:
                st.markdown(f"- {step}")

else:

    st.info(
        "No actionable recommendations are currently available."
    )

st.caption(
    "Recommendations are rule-based decision-support suggestions. "
    "Validate them against operational context before taking action."
)

st.divider()


# --------------------------------------------------
# BUSINESS REPORT GENERATION
# --------------------------------------------------

st.header("Business Report Generation")

st.write(
    "Generate a downloadable business performance report containing "
    "KPIs, product and category performance, store analysis, revenue "
    "trends, inventory health, business insights and recommendations."
)

st.info(
    "The PDF report currently uses the complete dataset, independent "
    "of dashboard filters. Generating a report makes one Groq API "
    "request for its AI narrative. This may consume your available "
    "free-tier API quota. No paid upgrade or payment is initiated."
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
    type="primary"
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

            with st.spinner("Generating AI-powered report narrative..."):

                narrative = generate_ai_report_narrative(
                    report_data
                )

            st.session_state.report_narrative = narrative

        except Exception as ai_error:

            st.session_state.report_ai_error = str(ai_error)
            st.session_state.report_narrative = None

        with st.spinner("Building your PDF report..."):

            pdf_bytes = generate_pdf_report(
                report_data,
                ai_narrative=st.session_state.report_narrative
            )

        st.session_state.report_pdf_bytes = pdf_bytes

        st.success("Business report generated successfully.")

        if st.session_state.report_ai_error:
            st.warning(
                "The PDF was generated, but the AI narrative could not "
                "be created. The report clearly identifies that the "
                "AI narrative was unavailable."
            )

    except Exception as report_error:

        st.session_state.report_pdf_bytes = None

        st.error(
            f"Report generation failed: {report_error}"
        )


if st.session_state.report_pdf_bytes:

    report_data = st.session_state.report_data

    st.divider()

    st.subheader("Report Preview")

    metadata = report_data["metadata"]

    st.write(
        f"**Reporting Period:** "
        f"{metadata['reporting_period']['start']} – "
        f"{metadata['reporting_period']['end']}"
    )

    report_kpis = report_data["kpis"]

    preview_col1, preview_col2, preview_col3 = st.columns(3)

    preview_col1.metric(
        "Total Revenue",
        f"${report_kpis['total_revenue']:,.2f}"
    )

    preview_col2.metric(
        "Gross Profit",
        f"${report_kpis['gross_profit']:,.2f}"
    )

    preview_col3.metric(
        "Gross Profit Margin",
        f"{report_kpis['gross_profit_margin']:.2f}%"
    )

    if st.session_state.report_narrative:

        with st.expander(
            "AI-Generated Executive Summary",
            expanded=True
        ):

            st.markdown(
                st.session_state.report_narrative
            )

    else:

        st.warning(
            "AI-generated narrative is unavailable for this report. "
            "The PDF contains the analytical sections and methodology."
        )

    st.download_button(
        label="Download Business Report (PDF)",
        data=st.session_state.report_pdf_bytes,
        file_name="bizpulse_business_report.pdf",
        mime="application/pdf",
        width="stretch"
    )

st.divider()


# --------------------------------------------------
# AI BUSINESS ANALYST CHATBOT
# --------------------------------------------------

st.header("Ask BizPulse AI")

st.write(
    "Ask questions about business performance, products, "
    "sales, stores, categories and inventory."
)

st.caption(
    "The chatbot currently analyses the complete dataset, "
    "independent of dashboard filters."
)


if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


if st.button("Clear Conversation"):

    st.session_state.chat_history = []
    st.rerun()


user_prompt = st.chat_input(
    "Ask a business question..."
)


if user_prompt:

    previous_history = st.session_state.chat_history.copy()

    st.session_state.chat_history.append({
        "role": "user",
        "content": user_prompt
    })

    with st.spinner("BizPulse AI is analysing your data..."):

        ai_response = run_chatbot(
            user_prompt,
            conversation_history=previous_history
        )

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": ai_response
    })


for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])
