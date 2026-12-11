"""LLM connection test. Chalao: python scripts/check_llm.py"""
import sys
from pathlib import Path

# add mvp folder to Python search path, so llm.py can be imported
sys.path.append(str(Path(__file__).resolve().parent.parent / "mvp"))

from llm import MODEL, client  # noqa: E402

print(f"Selected model: {MODEL}\n")

# 1. Check which Flash models are available on our key
try:
    names = [m.id.replace("models/", "") for m in client.models.list()]
    flash = sorted(n for n in names if "flash" in n)
    print("Tumhari key pe available Flash models:")
    for n in flash:
        print("  -", n)
    print()
except Exception as e:
    print(f"Model list nahi mili (koi baat nahi, aage badho): {e}\n")

# 2. Test request
try:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "Ek line mein Hinglish mein bolo ki setup ho gaya."}],
    )
    print("Gemini ka jawab:", response.choices[0].message.content)
    print("\nLLM connection sahi hai")
except Exception as e:
    print("Error:", e)
    print("\nCheck karo: (1) GEMINI_API_KEY secret, (2) .env mein LLM_MODEL ka naam upar wali list mein hai ya nahi")
    sys.exit(1)