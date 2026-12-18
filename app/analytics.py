
import pandas as pd
from app.database import get_connection


# --------------------------------------------------
# FILTER OPTIONS
# --------------------------------------------------

def get_filter_options():
    """
    Retrieve available dashboard filter options from DuckDB.
    """

    con = get_connection()

    try:
        date_result = con.execute("""
            SELECT
                MIN(Date) AS min_date,
                MAX(Date) AS max_date
            FROM sales
        """).fetchone()

        stores = con.execute("""
            SELECT
                Store_ID,
                Store_Name
            FROM stores
            ORDER BY Store_Name
        """).fetchall()

        categories = con.execute("""
            SELECT DISTINCT Product_Category
            FROM products
            ORDER BY Product_Category
        """).fetchall()

        return {
            "min_date": date_result[0],
            "max_date": date_result[1],
            "stores": [
                {"store_id": row[0], "store_name": row[1]}
                for row in stores
            ],
            "categories": [row[0] for row in categories]
        }

    finally:
        con.close()


# --------------------------------------------------
# SALES FILTER BUILDER
# --------------------------------------------------

def _build_sales_filters(
    start_date=None,
    end_date=None,
    store_ids=None,
    categories=None
):
    """
    Build parameterised SQL conditions for sales analytics.
    Empty store/category selections intentionally return no sales.
    """

    conditions = []
    params = []

    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

    if start_date is not None:
        conditions.append("s.Date >= ?")
        params.append(start_date)

    if end_date is not None:
        conditions.append("s.Date <= ?")
        params.append(end_date)

    if store_ids is not None:
        if not store_ids:
            conditions.append("1 = 0")
        else:
            placeholders = ", ".join("?" for _ in store_ids)
            conditions.append(f"s.Store_ID IN ({placeholders})")
            params.extend(store_ids)

    if categories is not None:
        if not categories:
            conditions.append("1 = 0")
        else:
            placeholders = ", ".join("?" for _ in categories)
            conditions.append(
                f"p.Product_Category IN ({placeholders})"
            )
            params.extend(categories)

    if conditions:
        return " WHERE " + " AND ".join(conditions), params

    return "", []


# --------------------------------------------------
# BUSINESS KPIs
# --------------------------------------------------

def get_business_kpis(
    start_date=None,
    end_date=None,
    store_ids=None,
    categories=None
):
    con = get_connection()

    try:
        where_clause, params = _build_sales_filters(
            start_date,
            end_date,
            store_ids,
            categories
        )

        query = f"""
            SELECT
                SUM(s.Units * CAST(
                    REPLACE(p.Product_Price, '$', '') AS DECIMAL(10, 2)
                )) AS total_revenue,

                SUM(s.Units * CAST(
                    REPLACE(p.Product_Cost, '$', '') AS DECIMAL(10, 2)
                )) AS total_cogs,

                SUM(s.Units) AS total_units_sold,

                COUNT(DISTINCT s.Sale_ID) AS total_transactions

            FROM sales s

            JOIN products p
                ON s.Product_ID = p.Product_ID

            {where_clause}
        """

        result = con.execute(query, params).fetchdf()

        total_revenue = (
            float(result["total_revenue"].iloc[0])
            if pd.notna(result["total_revenue"].iloc[0])
            else 0.0
        )

        total_cogs = (
            float(result["total_cogs"].iloc[0])
            if pd.notna(result["total_cogs"].iloc[0])
            else 0.0
        )

        total_units = (
            int(result["total_units_sold"].iloc[0])
            if pd.notna(result["total_units_sold"].iloc[0])
            else 0
        )

        transactions = int(
            result["total_transactions"].iloc[0] or 0
        )

        gross_profit = total_revenue - total_cogs

        gross_margin = (
            (gross_profit / total_revenue) * 100
            if total_revenue else 0.0
        )

        average_selling_price = (
            total_revenue / total_units
            if total_units else 0.0
        )

        return {
            "total_revenue": total_revenue,
            "total_cogs": total_cogs,
            "gross_profit": gross_profit,
            "gross_profit_margin": gross_margin,
            "total_units_sold": total_units,
            "average_selling_price": average_selling_price,
            "total_transactions": transactions
        }

    finally:
        con.close()


# --------------------------------------------------
# TOP PRODUCTS
# --------------------------------------------------

def get_top_products(
    limit=10,
    start_date=None,
    end_date=None,
    store_ids=None,
    categories=None
):
    if not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("Limit must be an integer between 1 and 100.")

    con = get_connection()

    try:
        where_clause, params = _build_sales_filters(
            start_date,
            end_date,
            store_ids,
            categories
        )

        query = f"""
            SELECT
                p.Product_Name,
                SUM(s.Units) AS units_sold,

                SUM(
                    s.Units * CAST(
                        REPLACE(p.Product_Price, '$', '')
                        AS DECIMAL(10, 2)
                    )
                ) AS revenue,

                SUM(
                    s.Units * (
                        CAST(
                            REPLACE(p.Product_Price, '$', '')
                            AS DECIMAL(10, 2)
                        )
                        -
                        CAST(
                            REPLACE(p.Product_Cost, '$', '')
                            AS DECIMAL(10, 2)
                        )
                    )
                ) AS gross_profit

            FROM sales s

            JOIN products p
                ON s.Product_ID = p.Product_ID

            {where_clause}

            GROUP BY p.Product_Name

            ORDER BY revenue DESC

            LIMIT ?
        """

        return con.execute(query, params + [limit]).fetchdf()

    finally:
        con.close()


# --------------------------------------------------
# CATEGORY PERFORMANCE
# --------------------------------------------------

def get_category_performance(
    start_date=None,
    end_date=None,
    store_ids=None,
    categories=None
):
    con = get_connection()

    try:
        where_clause, params = _build_sales_filters(
            start_date,
            end_date,
            store_ids,
            categories
        )

        query = f"""
            SELECT
                p.Product_Category,
                SUM(s.Units) AS units_sold,

                SUM(
                    s.Units * CAST(
                        REPLACE(p.Product_Price, '$', '')
                        AS DECIMAL(10, 2)
                    )
                ) AS revenue,

                SUM(
                    s.Units * (
                        CAST(
                            REPLACE(p.Product_Price, '$', '')
                            AS DECIMAL(10, 2)
                        )
                        -
                        CAST(
                            REPLACE(p.Product_Cost, '$', '')
                            AS DECIMAL(10, 2)
                        )
                    )
                ) AS gross_profit,

                SUM(
                    s.Units * CAST(
                        REPLACE(p.Product_Price, '$', '')
                        AS DECIMAL(10, 2)
                    )
                ) / NULLIF(SUM(s.Units), 0)
                    AS average_selling_price

            FROM sales s

            JOIN products p
                ON s.Product_ID = p.Product_ID

            {where_clause}

            GROUP BY p.Product_Category

            ORDER BY revenue DESC
        """

        return con.execute(query, params).fetchdf()

    finally:
        con.close()


# --------------------------------------------------
# STORE PERFORMANCE
# --------------------------------------------------

def get_store_performance(
    start_date=None,
    end_date=None,
    store_ids=None,
    categories=None
):
    con = get_connection()

    try:
        where_clause, params = _build_sales_filters(
            start_date,
            end_date,
            store_ids,
            categories
        )

        query = f"""
            SELECT
                st.Store_Name,
                st.Store_City,

                SUM(s.Units) AS units_sold,

                SUM(
                    s.Units * CAST(
                        REPLACE(p.Product_Price, '$', '')
                        AS DECIMAL(10, 2)
                    )
                ) AS revenue,

                SUM(
                    s.Units * (
                        CAST(
                            REPLACE(p.Product_Price, '$', '')
                            AS DECIMAL(10, 2)
                        )
                        -
                        CAST(
                            REPLACE(p.Product_Cost, '$', '')
                            AS DECIMAL(10, 2)
                        )
                    )
                ) AS gross_profit

            FROM sales s

            JOIN products p
                ON s.Product_ID = p.Product_ID

            JOIN stores st
                ON s.Store_ID = st.Store_ID

            {where_clause}

            GROUP BY
                st.Store_Name,
                st.Store_City

            ORDER BY revenue DESC
        """

        return con.execute(query, params).fetchdf()

    finally:
        con.close()


# --------------------------------------------------
# MONTHLY PERFORMANCE
# --------------------------------------------------

def get_monthly_performance(
    start_date=None,
    end_date=None,
    store_ids=None,
    categories=None
):
    con = get_connection()

    try:
        where_clause, params = _build_sales_filters(
            start_date,
            end_date,
            store_ids,
            categories
        )

        query = f"""
            SELECT
                DATE_TRUNC(
                    'month',
                    CAST(s.Date AS DATE)
                ) AS sales_month,

                SUM(s.Units) AS units_sold,

                SUM(
                    s.Units * CAST(
                        REPLACE(p.Product_Price, '$', '')
                        AS DECIMAL(10, 2)
                    )
                ) AS revenue,

                SUM(
                    s.Units * (
                        CAST(
                            REPLACE(p.Product_Price, '$', '')
                            AS DECIMAL(10, 2)
                        )
                        -
                        CAST(
                            REPLACE(p.Product_Cost, '$', '')
                            AS DECIMAL(10, 2)
                        )
                    )
                ) AS gross_profit

            FROM sales s

            JOIN products p
                ON s.Product_ID = p.Product_ID

            {where_clause}

            GROUP BY sales_month

            ORDER BY sales_month
        """

        return con.execute(query, params).fetchdf()

    finally:
        con.close()


# --------------------------------------------------
# INVENTORY STATUS
# --------------------------------------------------

def get_inventory_status():
    con = get_connection()

    try:
        query = """
            SELECT
                st.Store_Name,
                p.Product_Name,
                p.Product_Category,
                i.Stock_On_Hand,

                CASE
                    WHEN i.Stock_On_Hand = 0 THEN 'Out of Stock'
                    WHEN i.Stock_On_Hand <= 5 THEN 'Critical Stock'
                    WHEN i.Stock_On_Hand <= 15 THEN 'Low Stock'
                    ELSE 'Healthy Stock'
                END AS stock_status

            FROM inventory i

            JOIN products p
                ON i.Product_ID = p.Product_ID

            JOIN stores st
                ON i.Store_ID = st.Store_ID

            ORDER BY i.Stock_On_Hand ASC
        """

        return con.execute(query).fetchdf()

    finally:
        con.close()


# --------------------------------------------------
# INVENTORY SUMMARY
# --------------------------------------------------

def get_inventory_summary():
    con = get_connection()

    try:
        query = """
            SELECT
                CASE
                    WHEN Stock_On_Hand = 0 THEN 'Out of Stock'
                    WHEN Stock_On_Hand <= 5 THEN 'Critical Stock'
                    WHEN Stock_On_Hand <= 15 THEN 'Low Stock'
                    ELSE 'Healthy Stock'
                END AS stock_status,

                COUNT(*) AS product_store_combinations

            FROM inventory

            GROUP BY stock_status

            ORDER BY
                CASE stock_status
                    WHEN 'Out of Stock' THEN 1
                    WHEN 'Critical Stock' THEN 2
                    WHEN 'Low Stock' THEN 3
                    ELSE 4
                END
        """

        return con.execute(query).fetchdf()

    finally:
        con.close()
