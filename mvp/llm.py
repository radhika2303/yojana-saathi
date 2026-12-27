"""Single place for all LLM configuration.

To switch provider or model, change .env only. No other code should change.
We use the openai library, but base_url points to Gemini,
so requests go to Google's Gemini API.
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
MODEL = os.getenv("LLM_MODEL", "gemini-3.6-flash")
FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "gemini-2.5-flash")
ROUTER_MODEL = os.getenv("LLM_ROUTER_MODEL", "gemini-2.5-flash-lite")  # the cheap, fast model

if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY not found. Check your Codespaces secret, "
        "or add it to a .env file when running locally."
    )

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)