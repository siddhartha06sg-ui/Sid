#!/usr/bin/env python3
"""Probe: shows EXACTLY which model is being used and tests a real coding task.

Run:  python probe.py
This tells us whether the upgrade actually took effect on YOUR machine.
"""
import os, json, urllib.request, urllib.error
from pathlib import Path

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

root = Path(__file__).resolve().parent

# read key from .env
key = ""
for line in (root / ".env").read_text(encoding="utf-8", errors="replace").splitlines():
    s = line.strip()
    if s.startswith("OMNI_CHAT_API_KEY="):
        key = s.split("=", 1)[1].strip().strip('"').strip("'")

print("=" * 60)
print("  OMNI-AGENT MODEL PROBE")
print("=" * 60)

# What does the CURRENT chat.py say the code model is?
try:
    import sys
    sys.path.insert(0, str(root))
    from omni.providers import chat
    print("\nYour chat.py reports these models:")
    print("   chat ->", chat._model_for("chat"))
    print("   code ->", chat._model_for("code"))
    print("   research ->", chat._model_for("research"))
    code_model = chat._model_for("code")
except Exception as e:
    print("\nCould not import omni.providers.chat:", repr(e))
    print("Falling back to test default coding model.")
    code_model = "moonshotai/kimi-k2-instruct"


def ask(model, system, user, max_tokens=2000, temperature=0.2):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": temperature, "max_tokens": max_tokens,
    }).encode()
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions", data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {key}")
    req.add_header("User-Agent", UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
    return data["choices"][0]["message"]["content"], data.get("model", model)


TASK = ("Write a Python function `merge_intervals(intervals)` that merges "
        "overlapping intervals. Include type hints, a docstring, edge-case "
        "handling, and 3 example assert-based tests.")

CODE_SYS = (
    "You are a world-class senior software engineer. Write COMPLETE, runnable, "
    "production-quality code with no stubs or TODOs. Include all imports, error "
    "handling, and tests. Give a short plan, then the full code in one fenced "
    "block, then a 'How to run' section."
)

print(f"\n[Test] Asking the CODE model ({code_model}) a real task...\n")
try:
    out, used = ask(code_model, CODE_SYS, TASK)
    print(f"--- Model that actually answered: {used} ---\n")
    print(out)
except urllib.error.HTTPError as e:
    print(f"HTTP {e.code}:", e.read().decode("utf-8", "replace")[:400])
    print("\n(If 400/404: that model name is wrong for your account — tell the assistant.)")
except Exception as e:
    print("Error:", repr(e))
