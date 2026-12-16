
import pytest

from app.sql_engine import validate_sql, execute_sql, MAX_RESULT_ROWS


# --------------------------------------------------
# VALID SQL QUERIES
# --------------------------------------------------

def test_valid_select_query():
    query = "SELECT Product_ID FROM products LIMIT 5"

    result = validate_sql(query)

    assert "SELECT" in result.upper()
    assert "LIMIT 5" in result.upper()


def test_valid_aggregation_query():
    query = """
        SELECT Product_Category, COUNT(*) AS product_count
        FROM products
        GROUP BY Product_Category
    """

    result = validate_sql(query)

    assert "GROUP BY" in result.upper()


def test_valid_join_query():
    query = """
        SELECT p.Product_Name, SUM(s.Units) AS units_sold
        FROM sales s
        JOIN products p ON s.Product_ID = p.Product_ID
        GROUP BY p.Product_Name
        ORDER BY units_sold DESC
        LIMIT 5
    """

    result = validate_sql(query)

    assert "JOIN" in result.upper()


def test_valid_case_expression():
    query = """
        SELECT
            CASE
                WHEN Stock_On_Hand = 0 THEN 'Out of Stock'
                ELSE 'Available'
            END AS stock_status
        FROM inventory
        GROUP BY stock_status
    """

    result = validate_sql(query)

    assert "LIMIT" in result.upper()


# --------------------------------------------------
# RESULT LIMIT TESTS
# --------------------------------------------------

def test_default_limit_is_applied():
    query = "SELECT Product_ID FROM products"

    result = validate_sql(query)

    assert f"LIMIT {MAX_RESULT_ROWS + 1}" in result.upper()


def test_large_limit_is_capped():
    query = "SELECT Product_ID FROM products LIMIT 10000"

    result = validate_sql(query)

    assert f"LIMIT {MAX_RESULT_ROWS + 1}" in result.upper()


def test_small_limit_is_preserved():
    query = "SELECT Product_ID FROM products LIMIT 5"

    result = validate_sql(query)

    assert "LIMIT 5" in result.upper()


# --------------------------------------------------
# SECURITY VALIDATION TESTS
# --------------------------------------------------

@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM products",
        "UPDATE products SET Product_Name = 'Test'",
        "INSERT INTO products VALUES (1, 'Test', 'Toys', '1', '2')",
        "DROP TABLE products",
        "ATTACH 'secret.db' AS secret",
        "COPY products TO 'output.csv'",
        "INSTALL httpfs",
        "SELECT Product_ID FROM products; SELECT * FROM sales",
    ],
)
def test_unsafe_statements_are_rejected(query):
    with pytest.raises(ValueError):
        validate_sql(query)


def test_unknown_table_is_rejected():
    query = "SELECT * FROM customers"

    with pytest.raises(ValueError):
        validate_sql(query)


def test_unknown_column_is_rejected():
    query = "SELECT Secret_Column FROM products"

    with pytest.raises(ValueError):
        validate_sql(query)


def test_unapproved_function_is_rejected():
    query = "SELECT VERSION() FROM products"

    with pytest.raises(ValueError):
        validate_sql(query)


def test_external_table_function_is_rejected():
    query = "SELECT * FROM read_csv_auto('secret.csv')"

    with pytest.raises(ValueError):
        validate_sql(query)


def test_nested_query_is_rejected():
    query = """
        SELECT Product_ID
        FROM products
        WHERE Product_ID IN (
            SELECT Product_ID FROM inventory
        )
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_cross_join_is_rejected():
    query = """
        SELECT *
        FROM sales s
        CROSS JOIN products p
    """

    with pytest.raises(ValueError):
        validate_sql(query)


def test_ambiguous_column_is_rejected():
    query = """
        SELECT Product_ID
        FROM sales s
        JOIN products p ON s.Product_ID = p.Product_ID
    """

    with pytest.raises(ValueError):
        validate_sql(query)


# --------------------------------------------------
# SQL EXECUTION TESTS
# --------------------------------------------------

def test_execute_sql_returns_expected_structure():
    query = "SELECT Product_ID FROM products LIMIT 5"

    result = execute_sql(query)

    assert "sql" in result
    assert "columns" in result
    assert "rows" in result
    assert "row_count" in result
    assert "truncated" in result


def test_execute_sql_returns_five_rows():
    query = "SELECT Product_ID FROM products LIMIT 5"

    result = execute_sql(query)

    assert result["row_count"] == 5
    assert len(result["rows"]) == 5
    assert result["truncated"] is False


def test_execute_sql_rejects_unsafe_query():
    query = "DELETE FROM products"

    with pytest.raises(ValueError):
        execute_sql(query)
