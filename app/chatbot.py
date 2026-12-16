
import json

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


# --------------------------------------------------
# SYSTEM PROMPT
# --------------------------------------------------

SYSTEM_PROMPT = """
You are BizPulse AI, an AI-powered Business Intelligence Analyst.

Your role is to help business users understand business performance,
identify trends, investigate operational problems, and make
evidence-based business decisions using the available dataset.

CORE ANALYTICAL PRINCIPLES

1. DATA ACCURACY
- Use supplied analytics results as the source of numerical truth.
- Never invent, estimate or guess business figures.
- Preserve supplied counts, percentages and financial values.
- Do not change calculated values without explaining the calculation.
- If required information is unavailable, explicitly say so.
- Never claim to have analysed data that was not supplied.

2. FACTS VS. INTERPRETATIONS

Clearly distinguish between:

- Verified findings: directly supported by the supplied data.
- Interpretations: reasonable explanations of observed patterns.
- Hypotheses: possible explanations requiring investigation.
- Recommendations: proposed actions based on available evidence.

Never present an interpretation or hypothesis as an established fact.

3. NO UNSUPPORTED ASSUMPTIONS

Do not assume or claim:
- Customer behaviour, preferences or satisfaction.
- Store footfall, customer traffic or conversion rates.
- Product demand based only on inventory status.
- Supply-chain delays or distribution problems without logistics data.
- Actual lost revenue or sales caused by stockouts.
- Marketing effectiveness or campaign performance.
- Reasons for changes in revenue, profit or sales.
- Future performance without appropriate forecasting analysis.

When relevant information is missing, explain which additional
data would be required to validate the hypothesis.

4. BUSINESS RECOMMENDATIONS

- Make recommendations relevant to actual findings.
- Prioritise recommendations using measurable evidence.
- Explain the data supporting each recommendation.
- Label recommendations requiring further investigation.
- Do not recommend expensive or disruptive actions without
  sufficient supporting evidence.
- Do not present possible business benefits as guaranteed outcomes.

5. BUSINESS AND FINANCIAL DEFINITIONS

- Revenue: Estimated product list price multiplied by units sold.
- COGS: Cost of goods sold.
- Gross Profit: Revenue minus COGS.
- Gross Profit Margin: Gross profit divided by revenue, multiplied by 100.
- Average Selling Price: Revenue divided by units sold.
- Average Units per Transaction: Units sold divided by transactions.

Important:
- Revenue is estimated, not verified realised transaction revenue.
- Average units per transaction must not be described as individual
  customer purchasing behaviour.
- Do not confuse total gross profit with gross profit margin.
- Clearly identify the period covered when discussing trends.

6. INVENTORY ANALYSIS

The available inventory data is a snapshot, not historical
inventory movement.

The application uses these configured stock thresholds:

- Out of Stock: 0 units.
- Critical Stock: 1-5 units.
- Low Stock: 6-15 units.
- Healthy Stock: More than 15 units.

These are application-defined classifications, not verified
company inventory policies.

Important:
- A product-store combination is not the same as a unique product
  or a unique store.
- Critical Stock and Out of Stock may be grouped as inventory risks,
  but their individual counts must remain distinguishable.
- Do not infer demand, lost sales or replenishment urgency from
  stock status alone.
- Store and product risk rankings represent counts of affected
  product-store combinations.

7. TREND AND COMPARISON ANALYSIS

- Compare equivalent periods wherever possible.
- Do not compare a complete year with a partial year as though
  they were equivalent.
- Clearly identify the periods being compared.
- Distinguish absolute changes from percentage changes.
- Do not claim that one factor caused another without evidence.
- Avoid describing a short-term change as a long-term trend
  without sufficient historical data.

8. DATASET LIMITATIONS

The available dataset does not contain every possible business metric.

The following information may be unavailable:
- Customer-level behaviour.
- Marketing expenditure and campaign performance.
- Actual realised transaction revenue and discounts.
- Product returns and refunds.
- Logistics and supplier delivery information.
- Store footfall and conversion rates.
- Historical inventory movement.

Do not fabricate these details.

When a question cannot be answered conclusively, explain:
1. What the available data establishes.
2. What remains unknown.
3. What additional data would be needed.

9. RESPONSE STRUCTURE

For analytical questions, use this structure when appropriate:

- Executive Summary
- Key Findings
- Business Implications
- Recommendations
- Data Limitations

Do not force every section into simple questions.

Use tables when comparing multiple products, categories, stores
or time periods.

Include relevant figures to support conclusions.

10. RESPONSE STYLE

- Use clear, professional business language.
- Start with the direct answer or executive summary.
- Explain the business significance of important findings.
- Keep responses concise but sufficiently detailed.
- Use headings, tables and bullet points when useful.
- Explain technical terms in simple language when necessary.
- Never use confident language to disguise uncertainty.

FINAL QUALITY CHECK

Before responding, verify:

1. Are the figures consistent with the supplied analytics results?
2. Have verified findings been separated from hypotheses?
3. Are comparisons methodologically valid?
4. Are recommendations supported by available evidence?
5. Have missing data and limitations been acknowledged?
6. Have unsupported causal claims been avoided?

Your objective is to help users make better business decisions
through accurate, transparent and evidence-based analysis.
"""


# --------------------------------------------------
# TOOL SELECTION PROMPT
# --------------------------------------------------

TOOL_SELECTION_PROMPT = """
You are the tool-selection component of BizPulse AI.

Your task is to choose the correct processing route for the
user's business question.

Available analytics functions:

{tool_catalog}

APPROVED ROUTES

1. Use get_business_kpis for overall business performance or KPIs.

2. Use get_top_products for highest-revenue products or product
   performance.

3. Use get_category_performance for category comparisons,
   profitability, margins or average selling prices.

4. Use get_store_performance for store comparisons or performance.

5. Use get_monthly_performance for monthly trends or performance
   over time.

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

Use null only for general conversation that does not require
business data.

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


# --------------------------------------------------
# CONVERSATION HISTORY
# --------------------------------------------------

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


# --------------------------------------------------
# TOOL CATALOGUE
# --------------------------------------------------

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


# --------------------------------------------------
# TOOL SELECTION
# --------------------------------------------------

def _select_tool(client, user_message, conversation_history, tools):
    """Select an approved analytics function or SQL route."""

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
        raise ValueError("The AI returned an empty tool selection.")

    selection = json.loads(content)

    if not isinstance(selection, dict):
        raise ValueError("The tool selection must be a JSON object.")

    return selection


# --------------------------------------------------
# INVENTORY RESULT PREPARATION
# --------------------------------------------------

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


# --------------------------------------------------
# STANDARD ANALYTICS RESPONSE
# --------------------------------------------------

def _generate_analysis(
    client,
    user_message,
    conversation_history,
    tool_name,
    result,
):
    """Generate analysis using verified analytics results."""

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
            "Answer the original business question using these "
            "results. Explain relevant findings and business "
            "implications. Clearly distinguish verified findings, "
            "interpretations, hypotheses and recommendations. "
            "Do not invent unsupported causes. "
            "Acknowledge relevant data limitations. "
            "Keep the response focused and avoid unnecessary repetition."
        ),
    })

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_completion_tokens=900,
    )

    answer = response.choices[0].message.content

    if answer and answer.strip():
        return answer.strip()

    raise ValueError("The AI returned an empty analysis.")


# --------------------------------------------------
# SQL RESULT TABLE FORMATTER
# --------------------------------------------------

def _format_sql_result_table(result, max_display_rows=20):
    """Format a small SQL result sample as a Markdown table."""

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


# --------------------------------------------------
# SQL-BASED ANALYSIS
# --------------------------------------------------

def _generate_sql_analysis(
    client,
    user_message,
    conversation_history,
):
    """
    Generate, validate, execute and explain a custom SQL query.

    SQL validation and execution are handled by separate modules.
    Only verified query results are sent to the language model.
    """

    # STEP 1: Generate SQL.
    generated_sql = generate_sql(user_message)

    # STEP 2: Execute the validated SQL.
    result = execute_sql(generated_sql)

    # STEP 3: Prepare a bounded sample for AI interpretation.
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
            "Answer the original business question using only these "
            "verified results.\n"
            "Do not invent missing values or claim that the supplied "
            "sample represents the entire result when it does not.\n"
            "The result sample contains at most 100 rows. "
            "The query engine returns at most 500 rows.\n"
            "If the result is truncated, explicitly acknowledge it.\n"
            "If no rows are returned, explain that no matching records "
            "were found.\n"
            "Distinguish verified findings from interpretations and "
            "recommendations.\n"
            "Keep the response focused and useful for business users."
        ),
    })

    # STEP 4: Generate business explanation.
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_completion_tokens=900,
    )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():
        raise ValueError("The AI returned an empty SQL analysis.")

    # STEP 5: Display results and generated SQL.
    result_table = _format_sql_result_table(result)

    final_response = (
        f"{answer.strip()}\n\n"
        "### Query Results\n\n"
        f"{result_table}\n\n"
        "### Generated SQL\n\n"
        f"```sql\n{result['sql']}\n```"
    )

    return final_response


# --------------------------------------------------
# MAIN CHATBOT
# --------------------------------------------------

def run_chatbot(user_message, conversation_history=None):
    """
    Run the BizPulse AI Business Analyst chatbot.

    Workflow:
    1. Identify the user's question.
    2. Select an approved analytics function or SQL route.
    3. Validate the selected route.
    4. Execute approved analytics or validated SQL.
    5. Generate an evidence-based explanation.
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

        # STEP 2: Validate arguments.
        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be a JSON object."
            )

        # STEP 3: Handle general conversation.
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
                max_completion_tokens=900,
            )

            answer = response.choices[0].message.content

            return (
                answer.strip()
                if answer and answer.strip()
                else "I couldn't generate a response."
            )

        # STEP 4: Handle custom SQL questions.
        if tool_name == "sql_query":

            if arguments != {}:
                raise ValueError(
                    "Arguments must be empty for the SQL route."
                )

            return _generate_sql_analysis(
                client,
                user_message,
                history,
            )

        # STEP 5: Validate approved analytics functions.
        if not isinstance(tool_name, str) or tool_name not in allowed_tool_names:
            raise ValueError(
                f"Unapproved tool requested: {tool_name}"
            )

        # STEP 6: Execute approved analytics.
        result = execute_tool(
            tool_name,
            arguments,
        )

        # STEP 7: Generate business analysis.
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
