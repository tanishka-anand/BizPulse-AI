
import streamlit as st
import plotly.express as px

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
from chatbot import run_chatbot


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

st.plotly_chart(fig_products, use_container_width=True)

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

st.plotly_chart(fig_category, use_container_width=True)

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

st.plotly_chart(fig_monthly, use_container_width=True)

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
    use_container_width=True,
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

st.plotly_chart(fig_inventory, use_container_width=True)

st.success("Analytics dashboard loaded successfully!")

st.divider()

# --------------------------------------------------
# AI-POWERED BUSINESS INSIGHTS
# --------------------------------------------------

st.header("AI-Powered Business Insights")

insights = generate_business_insights()

for insight in insights:
    with st.container(border=True):
        st.subheader(insight["title"])

        st.caption(
            f'{insight["category"]} | Priority: {insight["priority"]}'
        )

        st.write(insight["observation"])

        st.markdown(
            f'**Recommendation:** {insight["recommendation"]}'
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

    # Store the user's question.
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_prompt
    })

    # Generate the AI response.
    with st.spinner("BizPulse AI is analysing your data..."):

        ai_response = run_chatbot(
            user_prompt,
            conversation_history=previous_history
        )

    # Store the AI response.
    st.session_state.chat_history.append({
        "role": "assistant",
        "content": ai_response
    })

# Display conversation.
for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

