
from app.database import get_connection

TABLES = [
    "calendar",
    "data_dictionary",
    "inventory",
    "products",
    "sales",
    "stores",
]


def validate_data():
    con = get_connection()

    try:
        for table in TABLES:
            print(f"\n--- {table.upper()} ---")

            columns = con.execute(
                f'DESCRIBE "{table}"'
            ).fetchall()

            # Check missing values in each column
            for column in columns:
                column_name = column[0]
                safe_name = column_name.replace('"', '""')

                null_count = con.execute(
                    f'SELECT COUNT(*) FROM "{table}" '
                    f'WHERE "{safe_name}" IS NULL'
                ).fetchone()[0]

                if null_count > 0:
                    print(f"Missing values in {column_name}: {null_count}")

            # Count duplicate rows beyond the first occurrence
            duplicate_count = con.execute(
    f"""
    SELECT COUNT(*)
    FROM (
        SELECT *
        FROM "{table}"
        GROUP BY ALL
        HAVING COUNT(*) > 1
    )
    """
).fetchone()[0]

            print(f"Duplicate rows: {duplicate_count}")

    finally:
        con.close()

def validate_relationships():
    con = get_connection()

    checks = {
        "Sales with invalid Product_ID": """
            SELECT COUNT(*)
            FROM sales s
            LEFT JOIN products p ON s.Product_ID = p.Product_ID
            WHERE p.Product_ID IS NULL
        """,
        "Sales with invalid Store_ID": """
            SELECT COUNT(*)
            FROM sales s
            LEFT JOIN stores st ON s.Store_ID = st.Store_ID
            WHERE st.Store_ID IS NULL
        """,
        "Inventory with invalid Product_ID": """
            SELECT COUNT(*)
            FROM inventory i
            LEFT JOIN products p ON i.Product_ID = p.Product_ID
            WHERE p.Product_ID IS NULL
        """,
        "Inventory with invalid Store_ID": """
            SELECT COUNT(*)
            FROM inventory i
            LEFT JOIN stores st ON i.Store_ID = st.Store_ID
            WHERE st.Store_ID IS NULL
        """
    }

    try:
        for description, query in checks.items():
            result = con.execute(query).fetchone()[0]
            print(f"{description}: {result}")
    finally:
        con.close()

if __name__ == "__main__":
    validate_data()
    validate_relationships()