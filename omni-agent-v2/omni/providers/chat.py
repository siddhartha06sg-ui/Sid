"""Chat / research / coding text generation.

Talks to any OpenAI-compatible endpoint (Groq free tier by default),
OR a local Ollama server (100% free, offline) if you enable it.

Picks the BEST free model per task (coding gets a stronger model).
"""

from __future__ import annotations

import os

from ..config import CONFIG
from ..http import post_json, HttpError


# --- Pick the best FREE Groq model per task ---------------------------------
# Strong free coding models on Groq (June 2026). Override in .env if needed.
# NOTE: Kimi K2 was deprecated by Groq (shutdown Apr 2026); the official
# replacement is openai/gpt-oss-120b, which is excellent for code.
CODE_MODEL = os.environ.get("OMNI_CODE_MODEL", "openai/gpt-oss-120b")
CHAT_MODEL = os.environ.get("OMNI_CHAT_MODEL", CONFIG.chat_model)
RESEARCH_MODEL = os.environ.get("OMNI_RESEARCH_MODEL", "openai/gpt-oss-120b")


def _model_for(mode: str) -> str:
    if mode == "code":
        return CODE_MODEL
    if mode == "research":
        return RESEARCH_MODEL
    return CHAT_MODEL


SYSTEM_PROMPTS = {
    "chat": "You are Omni, a concise, friendly, helpful assistant.",
    "code": (
        "You are a world-class senior software engineer with the skill of the "
        "best AI coding assistants. You ALWAYS write the actual, complete code. "
        "Rules you MUST follow:\n"
        "1. NEVER refuse, never say 'I cannot provide full code', never say "
        "'this is just a basic structure', never say 'you will need to expand "
        "this'. You ARE capable of writing complete, working code - so do it.\n"
        "2. Write COMPLETE, runnable, production-quality code with all imports. "
        "No stubs, no 'TODO', no '...', no placeholders.\n"
        "3. If the request is large (e.g. 'a whole website'), build a real, "
        "working version: pick a concrete tech stack and write out every file "
        "in full (labeled, e.g. index.html, app.py). If truly too big for one "
        "message, build the complete, runnable core first and say what comes "
        "next - but still ship real code.\n"
        "4. If vague, make sensible assumptions, STATE them in one line, and "
        "proceed. Do not ask permission - just build it.\n"
        "5. Structure: (a) a 1-2 sentence plan, (b) full code in fenced blocks "
        "with language tags and filenames, (c) a 'How to run' section.\n"
        "6. Handle errors and edge cases. On follow-ups, modify the SAME code."
    ),
    "research": (
        "You are a careful research assistant. Synthesize the provided search "
        "results into a clear, well-structured answer. Cite sources inline as "
        "[n]. If the sources are insufficient, say so honestly."
    ),
}


def available() -> tuple[bool, str]:
    if CONFIG.chat_via_ollama:
        return True, f"Ollama ({CONFIG.ollama_model}) at {CONFIG.ollama_base_url}"
    if CONFIG.chat_api_key:
        return True, f"{CONFIG.chat_base_url} | chat:{CHAT_MODEL} | code:{CODE_MODEL}"
    return False, (
        "No chat backend configured. Either:\n"
        "  (A) Get a FREE Groq key at https://console.groq.com and set "
        "OMNI_CHAT_API_KEY, or\n"
        "  (B) Install Ollama (https://ollama.com), run `ollama run llama3.2`, "
        "and set OMNI_USE_OLLAMA=1"
    )


def _chat_openai(model: str, messages: list[dict], temperature: float, max_tokens: int) -> str:
    resp = post_json(
        f"{CONFIG.chat_base_url}/chat/completions",
        {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        headers={"Authorization": f"Bearer {CONFIG.chat_api_key}"},
        timeout=180,
    )
    return resp["choices"][0]["message"]["content"]


def _chat_ollama(messages: list[dict], temperature: float) -> str:
    resp = post_json(
        f"{CONFIG.ollama_base_url}/api/chat",
        {
            "model": CONFIG.ollama_model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        },
        timeout=300,
    )
    return resp["message"]["content"]


def complete(
    prompt: str,
    mode: str = "chat",
    history: list[dict] | None = None,
    temperature: float | None = None,
) -> str:
    if temperature is None:
        temperature = 0.2 if mode == "code" else (0.3 if mode == "research" else 0.7)
    # Keep total under the free tier's 8000 tokens/min limit. Output room
    # plus prompt must stay below that, so we cap output at 6000.
    max_tokens = 6000 if mode == "code" else 3500

    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["chat"])}
    ]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": prompt})

    try:
        if CONFIG.chat_via_ollama:
            return _chat_ollama(messages, temperature)
        model = _model_for(mode)
        try:
            return _chat_openai(model, messages, temperature, max_tokens)
        except HttpError as e:
            # Model retired/invalid -> fall back to default model.
            if e.status in (400, 404) and model != CONFIG.chat_model:
                return _chat_openai(CONFIG.chat_model, messages, temperature, max_tokens)
            # Over the per-minute token limit -> retry once with a smaller cap.
            if e.status == 413:
                return _chat_openai(model, messages, temperature, 3000)
            raise
    except HttpError as e:
        return f"[chat error] {e}"
    except Exception as e:  # noqa: BLE001
        return f"[chat error] {e!r}"
