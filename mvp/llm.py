"""LLM setting file -

If you want to change provider / model then change only .env.
We are using openai library but base url belongs to gemini so all requests will go to Gemini API

"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
MODEL = os.getenv("LLM_MODEL", "gemini-3.6-flash")

if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY not found. Check Codespaces secret, "
        "or add in .env file on local machine"
    )

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)