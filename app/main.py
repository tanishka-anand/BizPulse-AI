
import streamlit as st
from database import get_connection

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
st.sidebar.info("Your analytics workspace is being built.")

st.divider()

st.header("Dataset Overview")

try:
    con = get_connection()

    sales_count = con.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0]

    product_count = con.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    store_count = con.execute(
        "SELECT COUNT(*) FROM stores"
    ).fetchone()[0]

    inventory_count = con.execute(
        "SELECT COUNT(*) FROM inventory"
    ).fetchone()[0]

    con.close()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Sales Records", f"{sales_count:,}")
    col2.metric("Products", f"{product_count:,}")
    col3.metric("Stores", f"{store_count:,}")
    col4.metric("Inventory Records", f"{inventory_count:,}")

    st.success("Database connected successfully!")

except Exception as error:
    st.error(f"Database connection failed: {error}")
