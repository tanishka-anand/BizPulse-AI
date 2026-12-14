
try:
    from app.database import get_connection
except ModuleNotFoundError:
    from database import get_connection

def get_business_kpis():
    con = get_connection()

    try:
        query = """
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
        """

        result = con.execute(query).fetchdf()

        total_revenue = float(result["total_revenue"].iloc[0])
        total_cogs = float(result["total_cogs"].iloc[0])
        total_units = int(result["total_units_sold"].iloc[0])
        transactions = int(result["total_transactions"].iloc[0])

        gross_profit = total_revenue - total_cogs

        gross_margin = (
            (gross_profit / total_revenue) * 100
            if total_revenue else 0
        )

        average_selling_price = (
            total_revenue / total_units
            if total_units else 0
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



def get_top_products(limit=10):
    con = get_connection()

    try:
        query = """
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

            GROUP BY p.Product_Name

            ORDER BY revenue DESC

            LIMIT ?
        """

        return con.execute(query, [limit]).fetchdf()

    finally:
        con.close()



def get_category_performance():
    con = get_connection()

    try:
        query = """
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

            GROUP BY p.Product_Category

            ORDER BY revenue DESC
        """

        return con.execute(query).fetchdf()

    finally:
        con.close()


def get_store_performance():
    con = get_connection()

    try:
        query = """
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

            GROUP BY
                st.Store_Name,
                st.Store_City

            ORDER BY revenue DESC
        """

        return con.execute(query).fetchdf()

    finally:
        con.close()

def get_monthly_performance():
    con = get_connection()

    try:
        query = """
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

            GROUP BY sales_month

            ORDER BY sales_month
        """

        return con.execute(query).fetchdf()

    finally:
        con.close()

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
