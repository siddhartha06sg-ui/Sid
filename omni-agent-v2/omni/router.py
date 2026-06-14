"""Intent router — fast, zero-cost keyword classifier.

Decides which capability handles a user request.
Slash commands always win; otherwise regex heuristics.
"""

from __future__ import annotations

import re
from enum import Enum


class Intent(str, Enum):
    IMAGE    = "image"
    VIDEO    = "video"
    CODE     = "code"
    RESEARCH = "research"
    CHAT     = "chat"


# ── explicit slash commands ──────────────────────────────────────────────────
_SLASH: dict[str, Intent] = {
    "/image":    Intent.IMAGE,
    "/img":      Intent.IMAGE,
    "/picture":  Intent.IMAGE,
    "/video":    Intent.VIDEO,
    "/vid":      Intent.VIDEO,
    "/animate":  Intent.VIDEO,
    "/code":     Intent.CODE,
    "/script":   Intent.CODE,
    "/research": Intent.RESEARCH,
    "/search":   Intent.RESEARCH,
    "/find":     Intent.RESEARCH,
    "/chat":     Intent.CHAT,
    "/talk":     Intent.CHAT,
}

# ── regex heuristics ─────────────────────────────────────────────────────────
_VIDEO = re.compile(
    r"\b(make\s+(a\s+)?video|generate\s+(a\s+)?video|create\s+(a\s+)?video|"
    r"animate|video\s+of|short\s+clip|text.to.video|timelapse|animation\s+of)\b",
    re.I,
)

_IMAGE = re.compile(
    r"\b(draw|paint|sketch|generate\s+(an?\s+)?image|"
    r"picture\s+of|photo\s+of|illustration|logo|icon|"
    r"render\s+(an?|a)\b|make\s+(an?\s+)?(image|picture|photo|art|painting))\b",
    re.I,
)

_CODE = re.compile(
    r"\b(write|create|implement|build|make|develop|design|generate|code)\b"
    r"[^.?!]*\b"
    r"(code|function|method|script|program|class|api|app|application|"
    r"endpoint|algorithm|regex|query|component|module|cli|"
    r"website|web\s*site|web\s*app|web\s*page|webpage|site|page|landing\s*page|"
    r"html|css|javascript|frontend|front.end|backend|back.end|server|"
    r"database|game|bot|scraper|dashboard|form|button|ui|interface)\b"
    r"|\b(debug|refactor|stack.?trace|unit\s*test|fix\s+this\s+(code|bug)|"
    r"fix\s+my|compile\s+error|syntax\s+error|error\s+in\s+my|not\s+working)\b"
    r"|```|\bdef\s|\bimport\s|\bnpm\s|\bpip\s+install\b|\bclass\s+\w+[:(]",
    re.I,
)

_RESEARCH = re.compile(
    r"\b(latest|today|current|news|recent|2024|2025|2026|who\s+won|"
    r"what\s+happened|look\s+up|search\s+for|find\s+out|according\s+to|"
    r"tell\s+me\s+about\s+the\s+latest|any\s+news|right\s+now)\b",
    re.I,
)


def classify(text: str) -> tuple[Intent, str]:
    """Return (intent, cleaned_prompt).

    Slash commands win unconditionally.
    Tie-breaking order: video > image > code > research > chat.
    """
    stripped = text.strip()
    lower = stripped.lower()

    # slash commands — longest match first
    for cmd in sorted(_SLASH, key=len, reverse=True):
        if lower.startswith(cmd) and (
            len(lower) == len(cmd) or lower[len(cmd)] in (" ", "\t", "\n")
        ):
            return _SLASH[cmd], stripped[len(cmd):].strip()

    if _VIDEO.search(stripped):
        return Intent.VIDEO, stripped
    if _IMAGE.search(stripped):
        return Intent.IMAGE, stripped
    if _CODE.search(stripped):
        return Intent.CODE, stripped
    if _RESEARCH.search(stripped):
        return Intent.RESEARCH, stripped
    return Intent.CHAT, stripped
