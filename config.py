import os

from pathlib import Path
from dotenv import load_dotenv
from crewai import LLM

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini/gemini-3.5-flash-lite"
)


def get_llm():

    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is missing from .env"
        )

    return LLM(
        model=GEMINI_MODEL,
        api_key=GEMINI_API_KEY,
        max_tokens=4096,
        timeout=120
    )