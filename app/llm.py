
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# Locate the project root and load its .env file.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Initial AI model for BizPulse AI.
MODEL_NAME = "qwen/qwen3.8-27b"

def get_groq_client():
    """Create and return an authenticated Groq client."""

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Check the project-root .env file."
        )

    return Groq(api_key=api_key)


def get_ai_response(messages):
    """Send conversation messages to Groq and return the AI response."""

    client = get_groq_client()

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_completion_tokens=512,
    )

    return response.choices[0].message.content
