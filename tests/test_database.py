
from app.database import get_connection


def test_database_tables():
    con = get_connection()

    tables = {
        row[0]
        for row in con.execute("SHOW TABLES").fetchall()
    }

    expected_tables = {
        "calendar",
        "data_dictionary",
        "inventory",
        "products",
        "sales",
        "stores",
    }

    assert tables == expected_tables
    con.close()


def test_sales_record_count():
    con = get_connection()

    count = con.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0]

    assert count == 829262
    con.close()


def test_product_count():
    con = get_connection()

    count = con.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    assert count == 35
    con.close()


def test_store_count():
    con = get_connection()

    count = con.execute(
        "SELECT COUNT(*) FROM stores"
    ).fetchone()[0]

    assert count == 50
    con.close()
