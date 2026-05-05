"""Quick smoke test: verify Gemini API key works."""

import sys
from pathlib import Path
from dotenv import load_dotenv
import os

# Load .env from repo root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not api_key:
    print("ERROR: GEMINI_API_KEY not found in .env")
    sys.exit(1)

print(f"API key loaded: {api_key[:8]}...{api_key[-4:]}")
print(f"Model: {model_name}")

from google import genai

client = genai.Client(api_key=api_key)
response = client.models.generate_content(
    model=model_name,
    contents="Reply with exactly: GEMINI_OK",
)
print(f"Response: {response.text.strip()}")

if "GEMINI_OK" in response.text:
    print("\nSUCCESS: Gemini API is working.")
else:
    print("\nWARN: Got a response but it didn't match expected output.")
    print("The API connection works, model may have rephrased.")
