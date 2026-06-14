#!/usr/bin/env python3
"""Diagnostic: tells you EXACTLY why chat isn't working, in plain English."""

from pathlib import Path
import json
import urllib.request
import urllib.error

print("=" * 55)
print("   OMNI-AGENT DIAGNOSTIC")
print("=" * 55)

root = Path(__file__).resolve().parent

# 1) Does a real .env file exist (not .env.txt, not .env.example)?
env = root / ".env"
print("\n[1] Looking for the .env file...")
files = sorted(p.name for p in root.iterdir() if p.name.lower().startswith(".env"))
print("    Files starting with .env in this folder:", files or "(none!)")
if not env.exists():
    print("    PROBLEM: There is no file named exactly '.env'.")
    if (root / ".env.txt").exists():
        print("    FIX: You have '.env.txt'. Rename it to just '.env'")
    print("    (Turn on View > File name extensions to check the real name.)")
    raise SystemExit

# 2) Read the key from .env
key = ""
for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
    s = line.strip()
    if s.startswith("OMNI_CHAT_API_KEY="):
        key = s.split("=", 1)[1].strip().strip('"').strip("'")

print("\n[2] Reading OMNI_CHAT_API_KEY from .env...")
if not key:
    print("    PROBLEM: The line OMNI_CHAT_API_KEY= has nothing after the '='.")
    print("    FIX: paste your gsk_... key right after the equals sign.")
    raise SystemExit

print(f"    Key found. Starts with: {key[:7]}...  Length: {len(key)} chars")
if not key.startswith("gsk_"):
    print("    WARNING: Groq keys normally start with 'gsk_'. Double-check it.")
if " " in key:
    print("    PROBLEM: Your key contains a SPACE. Remove all spaces.")

# 3) Actually call Groq with the key
print("\n[3] Testing the key against Groq's server (live)...")
req = urllib.request.Request(
    "https://api.groq.com/openai/v1/chat/completions",
    data=json.dumps({
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": "say OK"}],
    }).encode(),
    method="POST",
)
req.add_header("Content-Type", "application/json")
req.add_header("Authorization", f"Bearer {key}")
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    reply = data["choices"][0]["message"]["content"]
    print("    SUCCESS! Groq replied:", repr(reply))
    print("\n*** Everything works! Close this and run START.bat. ***")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", "replace")
    print(f"    Server said: HTTP {e.code}")
    print("    Details:", body[:300])
    print("\n    WHAT THIS MEANS:")
    if e.code in (401, 403):
        print("    -> Your key is being REJECTED. It's wrong, revoked, or has a typo.")
        print("    -> FIX: make a NEW key at https://console.groq.com/keys")
        print("            and paste the whole thing into .env again.")
    elif e.code == 429:
        print("    -> Rate limited / out of free quota. Wait a bit and retry.")
    elif e.code == 404:
        print("    -> The model name may have changed. Tell the assistant this.")
    else:
        print("    -> Copy this whole window to the assistant.")
except Exception as e:  # noqa: BLE001
    print("    Could not reach Groq:", repr(e))
    print("    -> Check your internet connection / firewall.")
