
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.sql_generator import generate_sql


VALID_SQL = """
SELECT Product_Name
FROM products
LIMIT 5
"""


def mock_groq_response(content):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content)
            )
        ]
    )


@patch("app.sql_generator.get_groq_client")
def test_empty_question_does_not_call_groq(mock_client):
    with pytest.raises(ValueError, match="business question"):
        generate_sql("")

    mock_client.assert_not_called()


@patch("app.sql_generator.get_groq_client")
def test_whitespace_question_is_rejected(mock_client):
    with pytest.raises(ValueError, match="business question"):
        generate_sql("   ")

    mock_client.assert_not_called()


@patch("app.sql_generator.get_groq_client")
def test_question_over_1000_characters_is_rejected(mock_client):
    with pytest.raises(ValueError, match="too long"):
        generate_sql("A" * 1001)

    mock_client.assert_not_called()


@patch("app.sql_generator.validate_sql")
@patch("app.sql_generator.get_groq_client")
def test_valid_sql_is_generated_and_validated(
    mock_client,
    mock_validate
):
    mock_client.return_value.chat.completions.create.return_value = (
        mock_groq_response(VALID_SQL)
    )
    mock_validate.return_value = VALID_SQL.strip()

    result = generate_sql("Show me five products.")

    assert result == VALID_SQL.strip()
    mock_validate.assert_called_once_with(VALID_SQL.strip())


@patch("app.sql_generator.validate_sql")
@patch("app.sql_generator.get_groq_client")
def test_markdown_code_fence_is_removed(
    mock_client,
    mock_validate
):
    fenced_sql = f"```sql\n{VALID_SQL}\n```"

    mock_client.return_value.chat.completions.create.return_value = (
        mock_groq_response(fenced_sql)
    )
    mock_validate.return_value = VALID_SQL.strip()

    result = generate_sql("Show me five products.")

    assert result == VALID_SQL.strip()
    mock_validate.assert_called_once_with(VALID_SQL.strip())


@patch("app.sql_generator.validate_sql")
@patch("app.sql_generator.get_groq_client")
def test_explanatory_response_is_rejected(
    mock_client,
    mock_validate
):
    mock_client.return_value.chat.completions.create.return_value = (
        mock_groq_response(
            "I cannot generate that query because the table is unavailable."
        )
    )

    with pytest.raises(ValueError, match="cannot be answered"):
        generate_sql("Show customer lifetime value.")

    mock_validate.assert_not_called()


@patch("app.sql_generator.validate_sql")
@patch("app.sql_generator.get_groq_client")
def test_empty_ai_response_is_rejected(
    mock_client,
    mock_validate
):
    mock_client.return_value.chat.completions.create.return_value = (
        mock_groq_response("")
    )

    with pytest.raises(ValueError, match="did not generate"):
        generate_sql("Show me five products.")

    mock_validate.assert_not_called()


@patch("app.sql_generator.validate_sql")
@patch("app.sql_generator.get_groq_client")
def test_invalid_generated_sql_is_rejected(
    mock_client,
    mock_validate
):
    invalid_sql = "SELECT * FROM customers"

    mock_client.return_value.chat.completions.create.return_value = (
        mock_groq_response(invalid_sql)
    )
    mock_validate.side_effect = ValueError("Unknown table: customers")

    with pytest.raises(ValueError, match="Unknown table"):
        generate_sql("Show customer lifetime value.")

    mock_validate.assert_called_once_with(invalid_sql)
