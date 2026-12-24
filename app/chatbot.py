import json
import re

try:
    from app.llm import get_groq_client, MODEL_NAME
    from app.query_engine import get_available_tools, execute_tool
    from app.sql_generator import generate_sql
    from app.sql_engine import execute_sql
except ModuleNotFoundError:
    from llm import get_groq_client, MODEL_NAME
    from query_engine import get_available_tools, execute_tool
    from sql_generator import generate_sql
    from sql_engine import execute_sql


SYSTEM_PROMPT = """
You are BizPulse AI, a concise and reliable Business Intelligence Analyst.

Your purpose is to answer business questions using verified dataset results.

CORE RULES

1. ACCURACY
- Use only supplied analytics results.
- Never invent or guess figures.
- Preserve exact numerical values.
- Clearly identify estimated revenue as estimated, not actual realised revenue.

2. FACTS AND INTERPRETATIONS
- Separate verified findings from interpretations.
- Never present a possible explanation as an established cause.
- Do not assume customer behaviour, demand, marketing effectiveness,
  supplier problems or operational causes without supporting data.
- State when information is unavailable.

3. BUSINESS DEFINITIONS
- Revenue = Estimated list price × units sold.
- COGS = Cost of Goods Sold.
- Gross Profit = Revenue − COGS.
- Gross Profit Margin = Gross Profit / Revenue × 100.
- Average Selling Price = Revenue / Units Sold.
- Gross profit is not net profit.
- Inventory classifications use application-defined thresholds.
- Inventory snapshots do not establish demand or lost sales.

4. RESPONSE STYLE
- Answer the exact question directly.
- Keep ordinary answers around 80–120 words.
- Use concise paragraphs.
- Use a small table when comparing multiple products, categories or stores.
- Avoid unnecessary headings and lengthy introductions.
- Do not repeat the question.
- Do not generate recommendations unless the user requests them
  or they are essential to answering the question.
- Do not add generic business advice.
- Include only limitations relevant to the question.

5. RECOMMENDATIONS
When explicitly requested:
- Base recommendations on verified findings.
- Explain supporting evidence briefly.
- Identify recommendations requiring further investigation.
- Never promise business outcomes.
- Never invent causes or suggest actions based on unavailable data.

6. MISSING INFORMATION
If a question cannot be answered:
- Explain what the available data establishes.
- Identify what is missing.
- Do not fabricate an answer.

FINAL CHECK
Before responding:
- Verify all numerical values.
- Answer the actual question.
- Remove unsupported assumptions.
- Remove unnecessary recommendations.
- Keep the response concise and useful.

Your goal is accurate, evidence-based business intelligence,
not lengthy generic business commentary.
"""


TOOL_SELECTION_PROMPT = """
You are the tool-selection component of BizPulse AI.

Your task is to choose the correct processing route for the
user's business question.

Available analytics functions:

{tool_catalog}

APPROVED ROUTES

1. Use get_business_kpis for overall business performance or KPIs.
2. Use get_top_products for highest-revenue products or product performance.
3. Use get_category_performance for category comparisons,
   profitability, margins or average selling prices.
4. Use get_store_performance for store comparisons or performance.
5. Use get_monthly_performance for monthly trends or performance over time.
6. Use get_inventory_summary for overall inventory health.
7. Use get_inventory_status for product-level stock details.
8. Use the special route "sql_query" when the user asks a
   business-data question that requires a custom SQL query
   not adequately covered by the approved analytics functions.

Examples for sql_query:
- Revenue by a custom grouping.
- Custom date-range comparisons.
- Combining approved tables for a specific analysis.
- Custom aggregations or rankings.
- Questions requiring columns or combinations not exposed
  by the existing analytics functions.
- Stock levels for a specific product at individual stores.
- Product inventory grouped by store.

Use null only for general conversation that does not require business data.

For get_top_products, arguments may contain:
{{"limit": 10}}

For all other analytics functions, arguments must be an empty object.
For sql_query, arguments must also be an empty object.

Return ONLY a valid JSON object:

{{
    "tool_name": "approved_function_name",
    "arguments": {{}}
}}

For general conversation:

{{
    "tool_name": null,
    "arguments": {{}}
}}

Never invent function names.
Never return SQL or Python code.
Never return explanations outside the JSON object.
"""


def _prepare_conversation_history(conversation_history):
    """Keep valid recent user and assistant messages."""

    if not isinstance(conversation_history, list):
        return []

    history = []

    for message in conversation_history[-12:]:
        if not isinstance(message, dict):
            continue

        role = message.get("role")
        content = message.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        history.append({
            "role": role,
            "content": content,
        })

    return history


def _get_tool_catalog(tools):
    """Build a readable catalogue from approved definitions."""

    catalog = []

    for tool in tools:
        function = tool["function"]

        catalog.append({
            "name": function["name"],
            "description": function["description"],
            "parameters": function["parameters"],
        })

    return json.dumps(catalog, indent=2)


def _select_tool(client, user_message, conversation_history, tools):
    """Select an approved analytics function or SQL route safely."""

    tool_catalog = _get_tool_catalog(tools)

    selection_prompt = TOOL_SELECTION_PROMPT.format(
        tool_catalog=tool_catalog
    )

    messages = [
        {
            "role": "system",
            "content": selection_prompt,
        }
    ]

    messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": user_message,
    })

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        response_format={"type": "json_object"},
        max_completion_tokens=512,
    )

    content = response.choices[0].message.content

    if not content or not content.strip():
        print("BizPulse AI: Empty tool-selection response.")
        return {"tool_name": None, "arguments": {}}

    try:
        selection = json.loads(content)
    except json.JSONDecodeError as error:
        print(
            "BizPulse AI: Invalid JSON from tool selector: "
            f"{error}"
        )
        return {"tool_name": None, "arguments": {}}

    if not isinstance(selection, dict):
        print(
            "BizPulse AI: Tool selector returned "
            f"{type(selection).__name__} instead of an object."
        )
        return {"tool_name": None, "arguments": {}}

    tool_name = selection.get("tool_name")
    arguments = selection.get("arguments", {})

    if arguments is None:
        arguments = {}

    if not isinstance(arguments, dict):
        print("BizPulse AI: Invalid tool-selection arguments.")
        return {"tool_name": None, "arguments": {}}

    return {
        "tool_name": tool_name,
        "arguments": arguments,
    }


def _is_business_data_question(user_message):
    """Identify questions requiring business dataset information."""

    business_terms = [
        r"\binventory\b",
        r"\bstock\b",
        r"\bstocks\b",
        r"\brevenue\b",
        r"\bsales\b",
        r"\bsold\b",
        r"\bproducts?\b",
        r"\bcategories\b",
        r"\bstores?\b",
        r"\bprofit\b",
        r"\bprofitability\b",
        r"\bmargins?\b",
        r"\bcogs\b",
        r"\btransactions?\b",
        r"\bunits?\b",
        r"\bperformance\b",
        r"\bkpis?\b",
        r"\btrend\b",
        r"\btrends\b",
        r"\bmonthly\b",
        r"\byoy\b",
        r"\byear[- ]over[- ]year\b",
        r"\bhighest\b",
        r"\blowest\b",
        r"\btop\s+\d+\b",
        r"\bbottom\s+\d+\b",
    ]

    message = user_message.lower()

    return any(
        re.search(pattern, message)
        for pattern in business_terms
    )


def _requires_store_level_inventory_sql(user_message):
    """Detect product-specific inventory questions requiring store records."""

    message = user_message.lower()

    inventory_question = bool(
        re.search(
            r"\b(inventory|stock|stock levels|stock level)\b",
            message,
        )
    )

    store_level_question = bool(
        re.search(
            r"\b(across all stores|across stores|"
            r"at each store|in each store|"
            r"by store|per store|individual stores|"
            r"every store)\b",
            message,
        )
    )

    return inventory_question and store_level_question


def _order_store_inventory_sql(sql):
    """
    Enforce deterministic ordering for store-level inventory SQL.

    Always sort by stock quantity ascending, then store name.
    Replace any ordering generated by the LLM.
    Preserve the existing LIMIT clause.
    """

    if not isinstance(sql, str):
        raise ValueError("Generated SQL must be a string.")

    if not re.search(r"\binventory\b", sql, re.IGNORECASE):
        return sql

    # Remove any existing ORDER BY clause before adding the required one.
    sql_without_order = re.sub(
        r"\s+ORDER\s+BY\s+.*?(?=\s+LIMIT\b|\s*;?\s*$)",
        "",
        sql,
        count=1,
        flags=re.IGNORECASE | re.DOTALL,
    )

    order_clause = (
        " ORDER BY i.Stock_On_Hand ASC, s.Store_Name ASC"
    )

    limit_match = re.search(
        r"\s+LIMIT\s+\d+\s*;?\s*$",
        sql_without_order,
        re.IGNORECASE,
    )

    if limit_match:
        insertion_point = limit_match.start()

        return (
            sql_without_order[:insertion_point].rstrip()
            + order_clause
            + sql_without_order[insertion_point:]
        )

    return sql_without_order.rstrip().rstrip(";") + order_clause


def _prepare_tool_result(tool_name, result):
    """Prepare complete inventory analytics for the language model."""

    if tool_name == "get_inventory_status" and isinstance(result, list):

        from collections import Counter

        total_records = len(result)

        status_counts = Counter(
            record["stock_status"] for record in result
        )

        inventory_breakdown = []

        for status in [
            "Healthy Stock",
            "Low Stock",
            "Critical Stock",
            "Out of Stock",
        ]:
            count = status_counts.get(status, 0)

            percentage = (
                round((count / total_records) * 100, 2)
                if total_records > 0
                else 0
            )

            inventory_breakdown.append({
                "stock_status": status,
                "count": count,
                "percentage": percentage,
            })

        risk_records = [
            record
            for record in result
            if record["stock_status"] in [
                "Critical Stock",
                "Out of Stock",
            ]
        ]

        store_risks = Counter(
            record["Store_Name"] for record in risk_records
        )

        product_risks = Counter(
            record["Product_Name"] for record in risk_records
        )

        top_stores = [
            {
                "store_name": name,
                "risk_combinations": count,
            }
            for name, count in store_risks.most_common(10)
        ]

        top_products = [
            {
                "product_name": name,
                "risk_combinations": count,
            }
            for name, count in product_risks.most_common(10)
        ]

        return {
            "total_product_store_combinations": total_records,
            "inventory_breakdown": inventory_breakdown,
            "total_risk_combinations": len(risk_records),
            "critical_stock_combinations": status_counts.get(
                "Critical Stock", 0
            ),
            "out_of_stock_combinations": status_counts.get(
                "Out of Stock", 0
            ),
            "top_10_stores_by_inventory_risk": top_stores,
            "top_10_products_by_inventory_risk": top_products,
            "methodology": (
                "Risk combinations include Critical Stock and "
                "Out of Stock records. Store and product rankings "
                "are calculated across the complete inventory dataset."
            ),
        }

    return result


def _generate_analysis(
    client,
    user_message,
    conversation_history,
    tool_name,
    result,
):
    """Generate concise analysis using verified analytics results."""

    prepared_result = _prepare_tool_result(
        tool_name,
        result,
    )

    result_content = json.dumps(
        prepared_result,
        default=str,
    )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        }
    ]

    messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": user_message,
    })

    messages.append({
        "role": "user",
        "content": (
            f"Approved analytics function executed: {tool_name}\n\n"
            f"Verified analytics results:\n{result_content}\n\n"
            "Answer the original business question directly. "
            "Use only the supplied results. "
            "Keep the answer concise, normally around 80–120 words. "
            "Include a relevant comparison or calculation when useful. "
            "Do not add recommendations unless requested. "
            "Do not invent explanations or causes. "
            "Mention only limitations relevant to the question."
        ),
    })

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_completion_tokens=600,
    )

    answer = response.choices[0].message.content

    if answer and answer.strip():
        return answer.strip()

    raise ValueError("The AI returned an empty analysis.")


def _format_sql_result_table(result, max_display_rows=50):
    """Format SQL results as a Markdown table."""

    columns = result["columns"]
    rows = result["rows"]

    if not rows:
        return "The query returned no matching records."

    display_rows = rows[:max_display_rows]

    lines = []

    lines.append("| " + " | ".join(columns) + " |")
    lines.append("| " + " | ".join(["---"] * len(columns)) + " |")

    for row in display_rows:
        values = []

        for column in columns:
            value = row.get(column)

            if value is None:
                value = "NULL"

            value = str(value)
            value = value.replace("|", "\\|")
            value = value.replace("\n", " ")

            values.append(value)

        lines.append("| " + " | ".join(values) + " |")

    table = "\n".join(lines)

    if len(rows) > max_display_rows:
        table += (
            f"\n\nShowing the first {max_display_rows} rows "
            f"out of {len(rows)} returned rows."
        )

    if result["truncated"]:
        table += (
            "\n\nThe query result was capped at "
            "500 rows for safety."
        )

    return table


def _generate_store_inventory_summary(result):
    """
    Build a factual inventory summary directly from SQL results.

    Avoid LLM-generated narratives so unsupported store names
    and stock figures cannot appear.
    """

    required_columns = {
        "Store_Name",
        "Product_Name",
        "Stock_On_Hand",
    }

    if not required_columns.issubset(set(result["columns"])):
        raise ValueError(
            "Store-level inventory results are missing required columns."
        )

    rows = result["rows"]

    if not rows:
        return "No matching store-level inventory records were found."

    product_names = {
        str(row["Product_Name"])
        for row in rows
        if row.get("Product_Name") is not None
    }

    if len(product_names) != 1:
        raise ValueError(
            "Expected inventory records for exactly one product."
        )

    product_name = next(iter(product_names))

    stock_values = []

    for row in rows:
        stock = row.get("Stock_On_Hand")

        if stock is None:
            raise ValueError(
                "A stock quantity is missing from the SQL results."
            )

        stock = int(stock)

        if stock < 0:
            raise ValueError(
                "A negative stock quantity was returned."
            )

        stock_values.append(stock)

    total_units = sum(stock_values)
    store_count = len(rows)
    minimum_stock = min(stock_values)
    maximum_stock = max(stock_values)

    out_of_stock_stores = [
        str(row["Store_Name"])
        for row in rows
        if int(row["Stock_On_Hand"]) == 0
    ]

    lowest_stock_stores = [
        str(row["Store_Name"])
        for row in rows
        if int(row["Stock_On_Hand"]) == minimum_stock
    ]

    highest_stock_stores = [
        str(row["Store_Name"])
        for row in rows
        if int(row["Stock_On_Hand"]) == maximum_stock
    ]

    lines = [
        (
            f"**{product_name}** is stocked in **{store_count} stores**, "
            f"with a total of **{total_units} units** currently on hand."
        ),
        (
            f"Stock levels range from **{minimum_stock} to "
            f"{maximum_stock} units per store**."
        ),
    ]

    if out_of_stock_stores:
        store_list = ", ".join(out_of_stock_stores)

        lines.append(
            f"**Out of stock:** {store_list}."
        )
    else:
        lines.append(
            "No stores in the returned results are out of stock."
        )

    if lowest_stock_stores:
        store_list = ", ".join(lowest_stock_stores)

        lines.append(
            f"**Lowest recorded stock:** {store_list} "
            f"({minimum_stock} units)."
        )

    if highest_stock_stores:
        store_list = ", ".join(highest_stock_stores)

        lines.append(
            f"**Highest recorded stock:** {store_list} "
            f"({maximum_stock} units)."
        )

    lines.append(
        "These figures represent current stock on hand and do not "
        "establish demand trends or lost sales."
    )

    return "\n\n".join(lines)


def _generate_sql_analysis(
    client,
    user_message,
    conversation_history,
):
    """
    Generate, validate, execute and explain a custom SQL query.

    Store-level inventory questions use a deterministic summary.
    Other SQL questions retain the existing AI analysis workflow.
    """

    # STEP 1: Generate SQL.
    generated_sql = generate_sql(user_message)

    # STEP 2: Enforce ordering for store-level inventory questions.
    if _requires_store_level_inventory_sql(user_message):
        generated_sql = _order_store_inventory_sql(
            generated_sql
        )

    # STEP 3: Execute the corrected SQL.
    result = execute_sql(generated_sql)

    # STEP 4: Sort returned inventory rows defensively.
    if _requires_store_level_inventory_sql(user_message):
        result["rows"] = sorted(
            result["rows"],
            key=lambda row: (
                int(row["Stock_On_Hand"]),
                str(row["Store_Name"]).lower(),
            ),
        )

    # STEP 5: Build the query result table.
    result_table = _format_sql_result_table(
        result,
        max_display_rows=50,
    )

    # STEP 6: Use deterministic analysis for store-level inventory.
    if _requires_store_level_inventory_sql(user_message):
        answer = _generate_store_inventory_summary(result)

        return (
            f"{answer}\n\n"
            "### Query Results\n\n"
            f"{result_table}\n\n"
            "### Generated SQL\n\n"
            f"```sql\n{result['sql']}\n```"
        )

    # STEP 7: Prepare a bounded sample for AI interpretation.
    analysis_rows = result["rows"][:100]

    analysis_payload = {
        "columns": result["columns"],
        "rows": analysis_rows,
        "row_count": result["row_count"],
        "truncated": result["truncated"],
        "analysis_sample_size": len(analysis_rows),
    }

    result_content = json.dumps(
        analysis_payload,
        default=str,
    )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        }
    ]

    messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": user_message,
    })

    messages.append({
        "role": "user",
        "content": (
            "A custom SQL query has been generated, validated and "
            "successfully executed against the read-only business database.\n\n"
            f"Verified SQL query:\n{result['sql']}\n\n"
            f"Verified query results:\n{result_content}\n\n"
            "Answer the original business question directly using "
            "only these verified results. "
            "Do not introduce any product, store, person, location, "
            "figure or business fact that does not appear in the "
            "verified query results. "
            "Do not invent missing values or causes. "
            "The result sample contains at most 100 rows. "
            "The query engine returns at most 500 rows. "
            "If the result is truncated, explicitly acknowledge it. "
            "If no rows are returned, explain that no matching records "
            "were found. "
            "Do not add recommendations unless requested. "
            "Distinguish verified findings from interpretations."
        ),
    })

    # STEP 8: Generate business explanation.
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_completion_tokens=600,
    )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():
        raise ValueError("The AI returned an empty SQL analysis.")

    return (
        f"{answer.strip()}\n\n"
        "### Query Results\n\n"
        f"{result_table}\n\n"
        "### Generated SQL\n\n"
        f"```sql\n{result['sql']}\n```"
    )


def run_chatbot(user_message, conversation_history=None):
    """
    Run the BizPulse AI Business Analyst chatbot.

    Workflow:
    1. Identify the user's question.
    2. Select an approved analytics function or SQL route.
    3. Apply deterministic routing fallbacks.
    4. Validate the selected route.
    5. Execute approved analytics or validated SQL.
    6. Generate an evidence-based explanation.
    """

    if not isinstance(user_message, str) or not user_message.strip():
        return "Please enter a valid question."

    user_message = user_message.strip()

    try:
        client = get_groq_client()
        tools = get_available_tools()

        allowed_tool_names = {
            tool["function"]["name"]
            for tool in tools
        }

        history = _prepare_conversation_history(
            conversation_history
        )

        # STEP 1: Select the processing route.
        selection = _select_tool(
            client,
            user_message,
            history,
            tools,
        )

        tool_name = selection.get("tool_name")
        arguments = selection.get("arguments", {})

        # STEP 2: Force SQL for product-specific store-level
        # inventory questions.
        if _requires_store_level_inventory_sql(user_message):
            tool_name = "sql_query"
            arguments = {}

        # STEP 3: Apply deterministic fallback for business questions.
        elif (
            _is_business_data_question(user_message)
            and (
                tool_name is None
                or (
                    tool_name != "sql_query"
                    and tool_name not in allowed_tool_names
                )
            )
        ):
            tool_name = "sql_query"
            arguments = {}

        # STEP 4: Validate arguments.
        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be a JSON object."
            )

        # STEP 5: Handle general conversation.
        if tool_name is None:
            if arguments != {}:
                raise ValueError(
                    "Arguments must be empty when no tool is selected."
                )

            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT,
                    },
                    *history,
                    {
                        "role": "user",
                        "content": user_message,
                    },
                ],
                max_completion_tokens=600,
            )

            answer = response.choices[0].message.content

            return (
                answer.strip()
                if answer and answer.strip()
                else "I couldn't generate a response."
            )

        # STEP 6: Handle custom SQL questions.
        if tool_name == "sql_query":
            return _generate_sql_analysis(
                client,
                user_message,
                history,
            )

        # STEP 7: Validate approved analytics functions.
        if (
            not isinstance(tool_name, str)
            or tool_name not in allowed_tool_names
        ):
            raise ValueError(
                f"Unapproved tool requested: {tool_name}"
            )

        # STEP 8: Execute approved analytics.
        result = execute_tool(
            tool_name,
            arguments,
        )

        # STEP 9: Generate business analysis.
        return _generate_analysis(
            client,
            user_message,
            history,
            tool_name,
            result,
        )

    except ValueError as error:
        print(f"BizPulse AI validation error: {error}")

        return (
            "I couldn't process that analytical request: "
            f"{error}"
        )

    except Exception as error:
        print(f"BizPulse AI chatbot error: {error}")

        return (
            "I'm unable to process your question right now. "
            "Please check the AI connection and try again."
        )