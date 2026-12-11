"""Check that the LLM connection works.

Usage: python scripts/check_llm.py
"""
import sys
from pathlib import Path

# Add the mvp folder to the import path so llm.py can be imported
sys.path.append(str(Path(__file__).resolve().parent.parent / "mvp"))

from llm import MODEL, client  # noqa: E402

print(f"Selected model: {MODEL}\n")

# 1. Which Flash models are available for this key?
try:
    names = [m.id.replace("models/", "") for m in client.models.list()]
    flash = sorted(n for n in names if "flash" in n)
    print("Flash models available for your key:")
    for name in flash:
        print("  -", name)
    print()
except Exception as e:
    print(f"Could not list models (safe to ignore): {e}\n")

# 2. Send one small test request
try:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "Reply in one short line: setup complete."}],
    )
    print("Model reply:", response.choices[0].message.content)
    print("\nLLM connection OK")
except Exception as e:
    print("Error:", e)
    print("\nCheck: (1) the GEMINI_API_KEY secret, "
          "(2) that LLM_MODEL in .env matches a name from the list above")
    sys.exit(1)