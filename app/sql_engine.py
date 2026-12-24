
from pathlib import Path

import duckdb
import sqlglot
from sqlglot import exp


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "bizpulse.duckdb"

MAX_QUERY_LENGTH = 10_000
MAX_RESULT_ROWS = 500

# DuckDB execution resource limits.
MAX_THREADS = 2
MAX_MEMORY = "2GB"
MAX_TEMP_STORAGE = "1GB"
MAX_EXECUTION_TIME_MS = 10_000


# --------------------------------------------------
# APPROVED DATABASE SCHEMA
# --------------------------------------------------

ALLOWED_SCHEMA = {
    "calendar": {"date"},
    "data_dictionary": {"table", "field", "description"},
    "inventory": {"store_id", "product_id", "stock_on_hand"},
    "products": {
        "product_id",
        "product_name",
        "product_category",
        "product_cost",
        "product_price",
    },
    "sales": {"sale_id", "date", "store_id", "product_id", "units"},
    "stores": {
        "store_id",
        "store_name",
        "store_city",
        "store_location",
        "store_open_date",
    },
}

ALLOWED_TABLES = set(ALLOWED_SCHEMA)


# --------------------------------------------------
# APPROVED SQL FUNCTIONS
# --------------------------------------------------

ALLOWED_FUNCTIONS = {
    "DATE_TRUNC",
    "DATE_PART",
    "STRFTIME",
    "YEAR",
    "MONTH",
    "QUARTER",
    "DAY",
    "REPLACE",
    "ROUND",
    "COALESCE",
    "NULLIF",
    "ABS",
    "LOWER",
    "UPPER",
    "TRIM",
    "CONCAT",
    "GREATEST",
    "LEAST",
    "SUM",
    "AVG",
    "COUNT",
    "MIN",
    "MAX",
    "CAST",
    "TIMESTAMP_TRUNC",
    "CASE",
    "IF",
    "TIME_TO_STR",
}


# --------------------------------------------------
# COLUMN VALIDATION
# --------------------------------------------------

def validate_columns(expression, table_aliases):
    """
    Validate columns against the approved database schema.

    Supports aliases, joins, qualified columns,
    unambiguous unqualified columns and ORDER BY aliases.
    """

    select_aliases = {
        projection.alias.lower()
        for projection in expression.expressions
        if isinstance(projection, exp.Alias)
    }

    for column in expression.find_all(exp.Column):

        column_name = column.name.lower()
        table_alias = column.table.lower() if column.table else None

        if column.db or column.catalog:
            raise ValueError(
                "Qualified database column references are not permitted."
            )

        if table_alias:

            if table_alias not in table_aliases:
                raise ValueError(
                    f"Unknown table alias '{column.table}'."
                )

            if column_name == "*":
                continue

            actual_table = table_aliases[table_alias]

            if column_name not in ALLOWED_SCHEMA[actual_table]:
                raise ValueError(
                    f"Column '{column.name}' is not approved "
                    f"for table '{actual_table}'."
                )

        else:

            if column_name == "*":
                continue

            is_select_alias = (
                column_name in select_aliases
                and (
                    column.find_ancestor(exp.Order) is not None
                    or column.find_ancestor(exp.Group) is not None
                )
            )

            if is_select_alias:
                continue

            matching_tables = [
                table_name
                for table_name in table_aliases.values()
                if column_name in ALLOWED_SCHEMA[table_name]
            ]

            if not matching_tables:
                raise ValueError(
                    f"Column '{column.name}' does not exist "
                    "in the approved schema."
                )

            if len(matching_tables) > 1:
                raise ValueError(
                    f"Column '{column.name}' is ambiguous. "
                    "Use a table alias to qualify it."
                )


# --------------------------------------------------
# SQL VALIDATION
# --------------------------------------------------

def validate_sql(query):
    """
    Validate SQL before execution.

    Only one SELECT statement using approved tables,
    columns and functions is permitted.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("SQL query must be a non-empty string.")

    query = query.strip()

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(
            "SQL query exceeds the maximum allowed length."
        )

    try:
        statements = sqlglot.parse(query, read="duckdb")
    except Exception as error:
        raise ValueError("Invalid SQL syntax.") from error

    if not statements or len(statements) != 1:
        raise ValueError("Only one SQL statement is permitted.")

    expression = statements[0]

    if not isinstance(expression, exp.Select):
        raise ValueError("Only SELECT queries are permitted.")

    # CTEs and nested queries are not supported yet.
    if expression.find(exp.CTE):
        raise ValueError("CTEs are not supported yet.")

    if expression.find(exp.Subquery):
        raise ValueError("Nested queries are not supported yet.")

    if len(list(expression.find_all(exp.Select))) > 1:
        raise ValueError(
            "Nested SELECT queries are not supported yet."
        )

    # --------------------------------------------------
    # TABLE VALIDATION
    # --------------------------------------------------

    tables = list(expression.find_all(exp.Table))

    if not tables:
        raise ValueError(
            "The query must reference an approved database table."
        )

    table_aliases = {}

    for table in tables:

        if not isinstance(table.this, exp.Identifier):
            raise ValueError(
                "Table functions and external data sources "
                "are not permitted."
            )

        if table.db or table.catalog:
            raise ValueError(
                "Qualified database and catalog references "
                "are not permitted."
            )

        table_name = table.name.lower()

        if table_name not in ALLOWED_TABLES:
            raise ValueError(
                f"Table '{table.name}' is not approved."
            )

        alias = table.alias_or_name.lower()

        if alias in table_aliases:
            raise ValueError(
                f"Duplicate table alias '{alias}'."
            )

        table_aliases[alias] = table_name

    # --------------------------------------------------
    # COLUMN VALIDATION
    # --------------------------------------------------

    validate_columns(expression, table_aliases)

    # --------------------------------------------------
    # JOIN VALIDATION
    # --------------------------------------------------

    for join in expression.find_all(exp.Join):

        if join.args.get("kind") == "CROSS":
            raise ValueError(
                "CROSS JOIN is not permitted."
            )

        if join.args.get("on") is None:
            raise ValueError(
                "Every JOIN must include an explicit ON condition."
            )

        # --------------------------------------------------
    # FUNCTION VALIDATION
    # --------------------------------------------------

    for function in expression.find_all(exp.Func):

        # Logical operators are SQL expressions, not functions.
        if isinstance(function, (exp.And, exp.Or, exp.Not)):
            continue

        function_name = function.sql_name().upper()

        if function_name not in ALLOWED_FUNCTIONS:
            raise ValueError(
                f"SQL function '{function_name}' is not approved."
            )
    # --------------------------------------------------
    # RESULT LIMIT
    # --------------------------------------------------

    limit_node = expression.args.get("limit")

    if limit_node is None:

        expression = expression.limit(MAX_RESULT_ROWS + 1)

    else:

        limit_expression = limit_node.args.get("expression")

        if (
            not isinstance(limit_expression, exp.Literal)
            or not limit_expression.is_int
        ):
            raise ValueError(
                "Only non-negative integer LIMIT values are permitted."
            )

        requested_limit = int(limit_expression.this)

        if requested_limit < 0:
            raise ValueError("LIMIT cannot be negative.")

        safe_limit = min(
            requested_limit,
            MAX_RESULT_ROWS + 1,
        )

        expression = expression.limit(safe_limit)

    return expression.sql(dialect="duckdb")


# --------------------------------------------------
# READ-ONLY SQL EXECUTION
# --------------------------------------------------

def execute_sql(query):
    """
    Validate and execute SQL against DuckDB.

    Applies:
    - Read-only database access.
    - CPU thread limit.
    - Memory limit.
    - Temporary storage limit.
    - Query execution time limit.
    - Maximum 500 displayed result rows.
    """

    validated_query = validate_sql(query)

    con = duckdb.connect(
        str(DB_PATH),
        read_only=True,
    )

    try:

        # Apply resource limits to this connection.
        con.execute(f"SET threads = {MAX_THREADS}")
        con.execute(f"SET memory_limit = '{MAX_MEMORY}'")
        con.execute(
            f"SET max_temp_directory_size = '{MAX_TEMP_STORAGE}'"
        )
        con.execute(
            f"SET max_execution_time = {MAX_EXECUTION_TIME_MS}"
        )

        result = con.execute(validated_query).fetchdf()

        truncated = len(result) > MAX_RESULT_ROWS

        if truncated:
            result = result.head(MAX_RESULT_ROWS)

        return {
            "sql": validated_query,
            "columns": result.columns.tolist(),
            "rows": result.to_dict(orient="records"),
            "row_count": len(result),
            "truncated": truncated,
        }

    finally:
        con.close()
