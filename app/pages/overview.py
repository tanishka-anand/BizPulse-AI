import streamlit as st
import plotly.express as px

from app.analytics import (
    get_filter_options,
    get_business_kpis,
    get_top_products,
    get_category_performance,
    get_store_performance,
    get_monthly_performance,
    get_inventory_summary,
)

from app.shared.components import render_page_header


def format_currency(value):
    """Format large currency values compactly."""

    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"

    if abs(value) >= 1_000:
        return f"${value / 1_000:.2f}K"

    return f"${value:,.2f}"


def configure_chart(fig, height=420):
    """Apply consistent chart styling."""

    fig.update_layout(
        height=height,
        margin=dict(l=15, r=15, t=25, b=15),
        font=dict(
            family="Arial, sans-serif",
            size=12,
            color="#64748b",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(
            bgcolor="#172033",
            font_color="white",
        ),
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#e8edf3",
        zeroline=False,
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#e8edf3",
        zeroline=False,
    )

    return fig


def render_overview_page():

    render_page_header(
        "Business Overview",
        "Monitor business performance, sales trends, and inventory health.",
    )

    # --------------------------------------------------
    # DASHBOARD FILTERS
    # --------------------------------------------------

    with st.container(border=True):

        header_col, reset_col = st.columns([4, 1])

        with header_col:
            st.subheader("Dashboard Filters")
            st.caption(
                "Adjust the reporting period, stores and product categories."
            )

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
                max_date,
            )

        if "dashboard_stores" not in st.session_state:
            st.session_state.dashboard_stores = available_stores.copy()

        if "dashboard_categories" not in st.session_state:
            st.session_state.dashboard_categories = available_categories.copy()

        with reset_col:
            if st.button(
                "Reset Filters",
                use_container_width=True,
                key="overview_clear_filters",
            ):
                st.session_state.dashboard_date_range = (
                    min_date,
                    max_date,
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
                key="dashboard_date_range",
            )

        with filter_col2:
            selected_stores = st.multiselect(
                "Stores",
                options=available_stores,
                key="dashboard_stores",
            )

        selected_categories = st.multiselect(
            "Product Categories",
            options=available_categories,
            key="dashboard_categories",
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

    if not selected_stores or not selected_categories:
        st.warning(
            "Select at least one store and one product category "
            "to display sales analytics."
        )
        return

    analytics_filters = {
        "start_date": start_date,
        "end_date": end_date,
        "store_ids": selected_store_ids,
        "categories": selected_categories,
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

    st.header("Business Performance")

    kpis = get_business_kpis(**analytics_filters)

    primary_metrics = [
        ("Total Revenue", format_currency(kpis["total_revenue"])),
        ("Gross Profit", format_currency(kpis["gross_profit"])),
        ("Gross Profit Margin", f'{kpis["gross_profit_margin"]:.2f}%'),
        ("Total Transactions", f'{kpis["total_transactions"]:,}'),
    ]

    primary_cols = st.columns(4, gap="medium")

    for column, (label, value) in zip(primary_cols, primary_metrics):
        with column:
            with st.container(border=True):
                st.metric(label, value)

    secondary_metrics = [
        ("Units Sold", f'{kpis["total_units_sold"]:,}'),
        ("Average Selling Price", format_currency(kpis["average_selling_price"])),
        ("Cost of Goods Sold", format_currency(kpis["total_cogs"])),
    ]

    secondary_cols = st.columns(3, gap="medium")

    for column, (label, value) in zip(secondary_cols, secondary_metrics):
        with column:
            with st.container(border=True):
                st.metric(label, value)

    st.divider()

    # --------------------------------------------------
    # PRODUCT AND CATEGORY PERFORMANCE
    # --------------------------------------------------

    st.header("Sales Performance")

    product_col, category_col = st.columns(2)

    with product_col:

        st.subheader("Top Products by Revenue")

        top_products = get_top_products(**analytics_filters)

        if not top_products.empty:

            fig_products = px.bar(
                top_products,
                x="revenue",
                y="Product_Name",
                orientation="h",
                labels={
                    "revenue": "Revenue ($)",
                    "Product_Name": "Product",
                },
                hover_data={
                    "revenue": ":$,.2f",
                },
            )

            fig_products.update_layout(
                yaxis={"categoryorder": "total ascending"},
            )

            fig_products.update_xaxes(
                tickprefix="$",
                tickformat="~s",
            )

            fig_products.update_traces(
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Revenue: $%{x:,.2f}"
                    "<extra></extra>"
                )
            )

            configure_chart(fig_products, height=420)

            st.plotly_chart(
                fig_products,
                use_container_width=True,
                config={"displayModeBar": False},
            )

        else:
            st.info("No product performance data available.")

    with category_col:

        st.subheader("Revenue by Category")

        category_data = get_category_performance(**analytics_filters)

        if not category_data.empty:

            fig_category = px.bar(
                category_data,
                x="Product_Category",
                y="revenue",
                labels={
                    "Product_Category": "Category",
                    "revenue": "Revenue ($)",
                },
                text_auto=".2s",
                hover_data={
                    "revenue": ":$,.2f",
                },
            )

            fig_category.update_yaxes(
                tickprefix="$",
                tickformat="~s",
            )

            fig_category.update_traces(
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Revenue: $%{y:,.2f}"
                    "<extra></extra>"
                )
            )

            configure_chart(fig_category, height=420)

            st.plotly_chart(
                fig_category,
                use_container_width=True,
                config={"displayModeBar": False},
            )

        else:
            st.info("No category performance data available.")

    st.divider()

    # --------------------------------------------------
    # MONTHLY REVENUE
    # --------------------------------------------------

    st.header("Monthly Revenue Trend")

    monthly_data = get_monthly_performance(**analytics_filters)

    if not monthly_data.empty:

        fig_monthly = px.line(
            monthly_data,
            x="sales_month",
            y="revenue",
            markers=True,
            labels={
                "sales_month": "Month",
                "revenue": "Revenue ($)",
            },
            hover_data={
                "revenue": ":$,.2f",
            },
        )

        fig_monthly.update_yaxes(
            tickprefix="$",
            tickformat="~s",
        )

        fig_monthly.update_traces(
            line=dict(width=3),
            marker=dict(size=7),
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Revenue: $%{y:,.2f}"
                "<extra></extra>"
            ),
        )

        configure_chart(fig_monthly, height=380)

        st.plotly_chart(
            fig_monthly,
            use_container_width=True,
            config={"displayModeBar": False},
        )

    else:
        st.info("No monthly performance data available.")

    st.divider()

    # --------------------------------------------------
    # STORE PERFORMANCE
    # --------------------------------------------------

    st.header("Store Performance")

    store_data = get_store_performance(**analytics_filters)

    if not store_data.empty:

        store_display = store_data.head(10).copy()

        store_display = store_display.rename(
            columns={
                "Store_Name": "Store",
                "Store_City": "City",
                "units_sold": "Units Sold",
                "revenue": "Revenue ($)",
                "gross_profit": "Gross Profit ($)",
            }
        )

        st.dataframe(
            store_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Revenue ($)": st.column_config.NumberColumn(
                    format="$%,.2f",
                ),
                "Gross Profit ($)": st.column_config.NumberColumn(
                    format="$%,.2f",
                ),
                "Units Sold": st.column_config.NumberColumn(
                    format="%,d",
                ),
            },
        )

    else:
        st.info("No store performance data available.")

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
            inventory_data["product_store_combinations"],
        )
    )

    inventory_statuses = [
        "Out of Stock",
        "Critical Stock",
        "Low Stock",
        "Healthy Stock",
    ]

    inventory_values = [
        inventory_counts.get(status, 0)
        for status in inventory_statuses
    ]

    fig_inventory = px.pie(
        names=inventory_statuses,
        values=inventory_values,
        hole=0.45,
    )

    fig_inventory.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Combinations: %{value:,}<br>"
            "Share: %{percent}"
            "<extra></extra>"
        ),
    )

    configure_chart(fig_inventory, height=380)

    st.plotly_chart(
        fig_inventory,
        use_container_width=True,
        config={"displayModeBar": False},
    )

    st.success("Analytics dashboard loaded successfully.")