
import json

try:
    from app.llm import get_groq_client, MODEL_NAME
    from app.query_engine import get_available_tools, execute_tool
except ModuleNotFoundError:
    from llm import get_groq_client, MODEL_NAME
    from query_engine import get_available_tools, execute_tool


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
- Hypotheses: possible explanations that require further investigation.
- Recommendations: proposed actions based on the available evidence.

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
- That a product is popular simply because it has inventory problems.

When relevant information is missing, explain which additional
data would be required to validate the hypothesis.

4. BUSINESS RECOMMENDATIONS
- Make recommendations relevant to the actual findings.
- Prioritise recommendations using measurable evidence.
- Explain the data supporting each recommendation.
- Label recommendations requiring further investigation.
- Do not recommend expensive or disruptive actions without
  sufficient supporting evidence.
- Do not present possible business benefits as guaranteed outcomes.
- Where evidence is insufficient, recommend investigation before
  taking operational action.

5. BUSINESS AND FINANCIAL DEFINITIONS

Use the following definitions:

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
- Critical Stock: 1–5 units.
- Low Stock: 6–15 units.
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
- Do not claim that the most affected products are necessarily
  the highest-selling products.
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
- Do not calculate growth rates from incomplete or incomparable
  periods without clearly explaining the limitation.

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

Avoid repeating the same information across sections.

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

Your objective is not merely to describe data.
Your objective is to help users make better business decisions
through accurate, transparent and evidence-based analysis.
"""


TOOL_SELECTION_PROMPT = """
You are the tool-selection component of BizPulse AI.

Your only task is to select the most appropriate approved analytics
function for the user's business question.

Available functions:

{tool_catalog}

SELECTION GUIDELINES

- Overall business performance or company KPIs:
  get_business_kpis

- Highest-revenue products, top products or product performance:
  get_top_products

- Product category comparisons, profitability, margins or average
  selling prices:
  get_category_performance

- Store comparisons or store performance:
  get_store_performance

- Monthly trends or performance over time:
  get_monthly_performance

- Overall inventory health or stock-status distribution:
  get_inventory_summary

- Product-level stock details or specific inventory records:
  get_inventory_status

For get_top_products, arguments may contain:
{{"limit": 10}}

For all other functions, arguments must be an empty object.

Return ONLY a valid JSON object in this format:

{{
    "tool_name": "approved_function_name",
    "arguments": {{}}
}}

If the user asks a general question that does not require business
data, return:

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
    """Build a readable tool catalogue from approved definitions."""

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
    """
    Ask the AI to select an approved analytics function using JSON mode.

    This avoids native function calling, which returned malformed
    function-call syntax with the current model.
    """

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


def _prepare_tool_result(tool_name, result):
    """
    Prepare complete inventory analytics for the language model.

    Aggregate all inventory records in Python instead of sending
    an incomplete sample to the AI.
    """

    if tool_name == "get_inventory_status" and isinstance(result, list):

        from collections import Counter

        total_records = len(result)

        # Count inventory combinations by stock status.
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

        # Focus on critical and out-of-stock combinations.
        risk_records = [
            record
            for record in result
            if record["stock_status"] in [
                "Critical Stock",
                "Out of Stock",
            ]
        ]

        # Count inventory risks by store and product.
        store_risks = Counter(
            record["Store_Name"] for record in risk_records
        )

        product_risks = Counter(
            record["Product_Name"] for record in risk_records
        )

        # Prepare the ten most affected stores and products.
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
    """Generate the final business analysis using verified results."""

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


def run_chatbot(user_message, conversation_history=None):
    """
    Run the BizPulse AI Business Analyst chatbot.

    Workflow:
    1. Identify the user's business question.
    2. Select an approved analytics function using JSON.
    3. Validate the selected function and its arguments.
    4. Execute the approved analytics function.
    5. Generate an analysis using verified results.
    """

    if not isinstance(user_message, str) or not user_message.strip():
        return "Please enter a valid question."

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

        # STEP 1: Select the appropriate analytics function.
        selection = _select_tool(
            client,
            user_message.strip(),
            history,
            tools,
        )

        tool_name = selection.get("tool_name")
        arguments = selection.get("arguments", {})

        # STEP 2: Handle questions that do not require business data.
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
                        "content": user_message.strip(),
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

        # STEP 3: Validate the selected function.
        if tool_name not in allowed_tool_names:
            raise ValueError(
                f"Unapproved tool requested: {tool_name}"
            )

        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be a JSON object."
            )

        # STEP 4: Execute the approved analytics function.
        result = execute_tool(
            tool_name,
            arguments,
        )

        # STEP 5: Analyse the verified results.
        return _generate_analysis(
            client,
            user_message.strip(),
            history,
            tool_name,
            result,
        )

    except Exception as error:

        print(f"BizPulse AI chatbot error: {error}")

        return (
            "I'm unable to process your question right now. "
            "Please check the AI connection and try again."
        )
