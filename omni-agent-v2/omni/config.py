"""Central configuration.

Reads API keys from environment variables (or a local .env file).
Everything is optional: if a key is missing, that provider is simply
marked unavailable and the agent tells you how to enable it.

NOTHING here is hardcoded with secrets. Never commit real keys.
"""

from __future__ import annotations

import os
from pathlib import Path
from dataclasses import dataclass


def _load_dotenv() -> None:
    """Tiny .env loader so we don't need an extra dependency.

    Looks for a `.env` file next to the project root and loads
    KEY=VALUE lines into os.environ (without overwriting existing).
    """
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv()


@dataclass(frozen=True)
class Config:
    # ---- Text / research / coding (OpenAI-compatible chat endpoint) ----
    # Default points at Groq's FREE, fast, OpenAI-compatible API.
    # Get a free key at https://console.groq.com  (no credit card).
    chat_api_key: str = os.environ.get("OMNI_CHAT_API_KEY", "")
    chat_base_url: str = os.environ.get(
        "OMNI_CHAT_BASE_URL", "https://api.groq.com/openai/v1"
    )
    chat_model: str = os.environ.get("OMNI_CHAT_MODEL", "llama-3.3-70b-versatile")

    # Optional: a local model server (Ollama) — 100% free, runs on your machine.
    # If set, the chat provider can prefer this. Default Ollama endpoint:
    ollama_base_url: str = os.environ.get("OMNI_OLLAMA_URL", "http://localhost:11434")
    ollama_model: str = os.environ.get("OMNI_OLLAMA_MODEL", "llama3.2")

    # ---- Web search (for "research") ----
    # Tavily has a free tier: https://tavily.com  -> set OMNI_TAVILY_KEY
    tavily_key: str = os.environ.get("OMNI_TAVILY_KEY", "")

    # ---- Image generation ----
    # Pollinations.ai is free & keyless. Replicate/fal need keys for quality.
    replicate_key: str = os.environ.get("OMNI_REPLICATE_KEY", "")

    # ---- Video generation ----
    # Replicate hosts text-to-video models (paid but cheap, has free credits).
    # Reuses replicate_key above.

    @property
    def chat_via_ollama(self) -> bool:
        return os.environ.get("OMNI_USE_OLLAMA", "0") == "1"


CONFIG = Config()
