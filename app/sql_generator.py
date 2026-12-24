
from app.llm import get_groq_client, MODEL_NAME
from app.sql_engine import validate_sql

MAX_QUESTION_LENGTH = 1000
MAX_SQL_TOKENS = 512

SCHEMA_DESCRIPTION = """
You are generating SQL for the BizPulse AI business analytics platform.

APPROVED TABLES AND COLUMNS:
1. sales: Sale_ID, Date, Store_ID, Product_ID, Units
2. products: Product_ID, Product_Name, Product_Category, Product_Cost, Product_Price
3. stores: Store_ID, Store_Name, Store_City, Store_Location, Store_Open_Date
4. inventory: Store_ID, Product_ID, Stock_On_Hand
5. calendar: Date
6. data_dictionary: Table, Field, Description

JOIN RELATIONSHIPS:
- sales.Product_ID = products.Product_ID
- sales.Store_ID = stores.Store_ID
- sales.Date = calendar.Date
- inventory.Product_ID = products.Product_ID
- inventory.Store_ID = stores.Store_ID

IMPORTANT BUSINESS DEFINITIONS:
- Revenue = SUM(Units * numeric Product_Price)
- Product_Price is stored as a string containing a dollar sign.
- Convert it using:
  CAST(REPLACE(Product_Price, '$', '') AS DECIMAL(10,2))
- COGS = SUM(Units * numeric Product_Cost)
- Gross Profit = Revenue - COGS
- Transactions = COUNT(DISTINCT Sale_ID)
- Units Sold = SUM(Units)
- Revenue represents estimated list-price revenue, not actual realized transaction revenue.
- Inventory is a current snapshot, not historical inventory.
- Do not join inventory directly to sales when calculating sales metrics because this can multiply sales records.

INVENTORY CLASSIFICATION:
- Stock_On_Hand = 0: Out of Stock
- Stock_On_Hand <= 5: Critical Stock
- Stock_On_Hand <= 15: Low Stock
- Stock_On_Hand > 15: Healthy Stock

INVENTORY AGGREGATION RULES:
- When the user asks for product-level inventory or wants to
  identify products with the lowest or highest stock, aggregate
  Stock_On_Hand across all stores using SUM().
- Group product-level results by Product_ID and Product_Name.
- Return one row per product, not one row per store-product record.
- When the user explicitly asks for inventory by store, group by
  Store_ID and Store_Name as well as the product where applicable.
- When the user asks for a specific product's stock across stores,
  return the aggregated stock across all stores.
- When the user asks for a specific product's stock at each store,
  retain separate store-level records.
- Never use individual inventory rows to answer a product-level
  total stock question.

SQL RESTRICTIONS:
- Generate exactly one SELECT query.
- Use only approved tables and columns.
- Use only approved SQL functions.
- Do not use CTEs or nested SELECT queries.
- Do not use UNION.
- Do not use CROSS JOIN.
- Every JOIN must include an explicit ON condition.
- Do not use external files, table functions, or system functions.
- Never generate INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, ATTACH, COPY, INSTALL, or other modification commands.
- Do not generate multiple SQL statements.
- Prefer explicit column names instead of SELECT *.
- Use DuckDB-compatible SQL.
- Do not invent tables or columns.
- If the question cannot be answered using the approved schema, explain that it is unsupported instead of inventing a query.
- Do not add Markdown or code fences.
- Return only the SQL query when the question is supported.
"""

def generate_sql(question):
    """
    Convert a natural-language business question into SQL.

    The generated SQL is validated before being returned.
    It is not executed inside this function.
    """

    # Validate the user's question.
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Please enter a business question.")

    question = question.strip()

    if len(question) > MAX_QUESTION_LENGTH:
        raise ValueError(
            "Your question is too long. "
            "Please keep it under 1000 characters."
        )

    # Generate SQL using Groq.
    client = get_groq_client()

    messages = [
        {
            "role": "system",
            "content": SCHEMA_DESCRIPTION
        },
        {
            "role": "user",
            "content": (
                "Generate one SQL SELECT query for this business question:\n\n"
                f"{question}"
            )
        }
    ]

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_completion_tokens=MAX_SQL_TOKENS,
        temperature=0
    )

    generated_sql = response.choices[0].message.content

    if not generated_sql:
        raise ValueError(
            "The AI did not generate a SQL query."
        )

    generated_sql = generated_sql.strip()

    # Remove Markdown code fences if the model returns them.
    if generated_sql.startswith("```"):
        lines = generated_sql.splitlines()

        if lines[-1].strip() == "```":
            lines = lines[1:-1]
        else:
            lines = lines[1:]

        generated_sql = "\n".join(lines).strip()

    # Reject explanations or unsupported requests.
    if not generated_sql.upper().startswith("SELECT"):
        raise ValueError(
            "This question cannot be answered using the "
            "available database tables and columns. "
            "Please ask a question about sales, products, "
            "stores, or inventory."
        )

    # Validate SQL before returning it.
    validated_sql = validate_sql(generated_sql)

    return validated_sql
