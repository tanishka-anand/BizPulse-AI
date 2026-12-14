
import pandas as pd

try:
    from app.analytics import (
        get_business_kpis,
        get_top_products,
        get_category_performance,
        get_store_performance,
        get_monthly_performance,
        get_inventory_summary,
        get_inventory_status,
    )
except ModuleNotFoundError:
    from analytics import (
        get_business_kpis,
        get_top_products,
        get_category_performance,
        get_store_performance,
        get_monthly_performance,
        get_inventory_summary,
        get_inventory_status,
    )


# --------------------------------------------------
# APPROVED ANALYTICS TOOLS
# --------------------------------------------------

AVAILABLE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_business_kpis",
            "description": (
                "Get overall business KPIs including revenue, costs, "
                "gross profit, margin, units sold, average selling "
                "price and transactions."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_products",
            "description": (
                "Get products ranked by estimated revenue, including "
                "units sold and gross profit. Use this for questions "
                "about highest-revenue products, product performance "
                "or top products. Ranking is by revenue, not units sold."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of products to return. Maximum 20.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_category_performance",
            "description": (
                "Get category-level revenue, units sold, gross profit, "
                "gross profit margin and average selling price. Use "
                "this for questions comparing product categories, "
                "category profitability, margins or average selling prices."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_store_performance",
            "description": (
                "Get revenue, units sold and gross profit grouped by store. "
                "Use this for questions comparing store performance."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_performance",
            "description": (
                "Get monthly revenue, units sold and gross profit over time. "
                "Use this for monthly trends and time-based business analysis."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_inventory_summary",
            "description": (
                "Get inventory counts grouped by stock status, including "
                "percentages. Use this for overall inventory health questions."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_inventory_status",
            "description": (
                "Get product-level inventory details including store, "
                "product, category, stock quantity and stock status. "
                "Use this to investigate specific inventory records."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]


# --------------------------------------------------
# TOOL REGISTRY
# --------------------------------------------------

def get_available_tools():
    """Return the approved analytics tools available to the AI."""

    return AVAILABLE_TOOLS


# --------------------------------------------------
# RESULT CONVERSION
# --------------------------------------------------

def _convert_result(result):
    """Convert analytics results into JSON-compatible Python objects."""

    if isinstance(result, pd.DataFrame):
        return result.to_dict(orient="records")

    if isinstance(result, pd.Series):
        return result.to_dict()

    if hasattr(result, "item"):
        return result.item()

    return result


# --------------------------------------------------
# TOOL EXECUTION
# --------------------------------------------------

def execute_tool(tool_name, arguments=None):
    """
    Validate and execute one approved analytics function.

    Only explicitly approved analytics functions can be executed.
    Arbitrary SQL and Python execution are not permitted.
    """

    if arguments is None:
        arguments = {}

    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object.")

    approved_functions = {
        "get_business_kpis": get_business_kpis,
        "get_top_products": get_top_products,
        "get_category_performance": get_category_performance,
        "get_store_performance": get_store_performance,
        "get_monthly_performance": get_monthly_performance,
        "get_inventory_summary": get_inventory_summary,
        "get_inventory_status": get_inventory_status,
    }

    # Validate the requested tool.
    if tool_name not in approved_functions:
        raise ValueError(f"Unapproved analytics tool: {tool_name}")

    # Validate and execute product queries.
    if tool_name == "get_top_products":

        unexpected_arguments = set(arguments) - {"limit"}

        if unexpected_arguments:
            raise ValueError(
                f"Unexpected arguments: {unexpected_arguments}"
            )

        limit = arguments.get("limit", 10)

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("The product limit must be an integer.")

        if not 1 <= limit <= 20:
            raise ValueError(
                "The product limit must be between 1 and 20."
            )

        result = get_top_products(limit=limit)

    else:
        if arguments:
            raise ValueError(
                f"{tool_name} does not accept any arguments."
            )

        result = approved_functions[tool_name]()

    # Calculate category gross profit margin.
    if tool_name == "get_category_performance":

        records = _convert_result(result)

        for record in records:
            revenue = record.get("revenue") or 0
            gross_profit = record.get("gross_profit") or 0

            record["gross_profit_margin"] = (
                round((gross_profit / revenue) * 100, 2)
                if revenue
                else 0
            )

        return records

    # Calculate inventory summary percentages.
    if tool_name == "get_inventory_summary":

        records = _convert_result(result)

        total_combinations = sum(
            record.get("product_store_combinations", 0) or 0
            for record in records
        )

        for record in records:
            count = (
                record.get("product_store_combinations", 0) or 0
            )

            record["percentage"] = (
                round((count / total_combinations) * 100, 2)
                if total_combinations
                else 0
            )

        return {
            "total_product_store_combinations": total_combinations,
            "inventory_breakdown": records,
        }

    # Convert all remaining results.
    return _convert_result(result)
