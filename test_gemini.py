import os

from pathlib import Path
from dotenv import load_dotenv
from google import genai

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found.")

client = genai.Client(api_key=api_key)

model_name = os.getenv(
    "GEMINI_MODEL",
    "gemini/gemini-3.5-flash-lite"
).removeprefix("gemini/")

print("Testing model:", model_name)

try:

    response = client.models.generate_content(
        model=model_name,
        contents=(
            "Explain artificial intelligence "
            "in three simple sentences."
        )
    )

    print("\nGemini API connected successfully!\n")
    print(response.text)

except Exception as error:

    print("\nGemini API connection failed.")
    print(error)