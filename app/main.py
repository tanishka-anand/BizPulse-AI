
import streamlit as st
import plotly.express as px
import pandas as pd

from database import get_connection
from analytics import (
    get_business_kpis,
    get_top_products,
    get_category_performance,
    get_store_performance,
    get_monthly_performance,
    get_inventory_summary,
)
from insights import generate_business_insights
from intelligence import generate_intelligence_findings
from chatbot import run_chatbot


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

def render_intelligence_evidence(finding):
    """Display structured intelligence evidence in a readable format."""

    evidence = finding["evidence"]
    title = finding["title"]

    st.markdown("**Supporting Evidence**")

    # Revenue movement evidence.
    if title in [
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

    # Revenue anomaly evidence.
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

    # Year-over-year evidence.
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
# BUSINESS KPIs
# --------------------------------------------------

st.header("Business Performance Overview")

kpis = get_business_kpis()

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Revenue",
    f"${kpis['total_revenue'] / 1_000_000:.2f}M"
)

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

top_products = get_top_products()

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

st.divider()


# --------------------------------------------------
# CATEGORY PERFORMANCE
# --------------------------------------------------

st.header("Category Performance")

category_data = get_category_performance()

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

st.divider()


# --------------------------------------------------
# MONTHLY PERFORMANCE
# --------------------------------------------------

st.header("Monthly Revenue Trend")

monthly_data = get_monthly_performance()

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

st.divider()


# --------------------------------------------------
# STORE PERFORMANCE
# --------------------------------------------------

st.header("Store Performance")

store_data = get_store_performance()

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

st.divider()


# --------------------------------------------------
# INVENTORY HEALTH
# --------------------------------------------------

st.header("Inventory Health")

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
# AI BUSINESS ANALYST CHATBOT
# --------------------------------------------------

st.header("Ask BizPulse AI")

st.write(
    "Ask questions about business performance, products, "
    "sales, stores, categories and inventory."
)


# Initialise conversation history.

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# Clear conversation button.

if st.button("Clear Conversation"):

    st.session_state.chat_history = []
    st.rerun()


# Chat input.

user_prompt = st.chat_input(
    "Ask a business question..."
)


# Process a new question.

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


# Display conversation.

for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])
