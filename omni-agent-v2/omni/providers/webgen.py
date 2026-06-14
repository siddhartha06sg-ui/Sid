"""Website generation mode.

Detects "build a website / landing page / shop / dashboard" requests and
steers the model toward ONE self-contained, beautiful HTML file
(HTML + CSS + JS inline) that opens directly in a browser. Then it saves
the file to outputs/ and opens it automatically.

Why this beats a React+Node scaffold for these requests:
  - includes real, modern CSS design (not an empty page)
  - runs instantly: no npm, no database, no build step
  - saved as a .html you just double-click to see
"""

from __future__ import annotations

import re
import time
import webbrowser
from pathlib import Path

from ..config import CONFIG
from ..http import post_json, HttpError
from .chat import _model_for


_WEBSITE_RE = re.compile(
    r"\b(website|web ?site|web ?page|webpage|landing page|portfolio|"
    r"home ?page|web ?app|site for|page for|"
    r"ecommerce|e-commerce|shop|store|blog|dashboard)\b",
    re.I,
)
_HTML_BLOCK = re.compile(r"```(?:html|xml)?\s*\n(.*?)```", re.S | re.I)

# Phrases that mean "keep editing the thing we're working on".
_FOLLOWUP_RE = re.compile(
    r"\b(redo|again|instead|different|change|make it|update|tweak|adjust|"
    r"darker|lighter|brighter|colou?r|theme|style|font|bigger|smaller|"
    r"add|remove|more|less|fancier|cleaner|modern|minimal|neon|retro|"
    r"improve|fix|better|rework|revamp|restyle)\b",
    re.I,
)

WEB_SYSTEM = (
    "You are a world-class front-end designer and developer who builds "
    "stunning, modern, single-file websites. The user wants a website.\n\n"
    "CRITICAL RULES:\n"
    "1. Output ONE complete, self-contained HTML file: HTML + all CSS in a "
    "<style> tag + all JS in a <script> tag. No build tools, no npm, no "
    "frameworks that need installing. It must work by simply opening the "
    "file in a browser.\n"
    "2. Make it BEAUTIFUL and on-trend: bold modern typography, a cohesive "
    "color palette, gradients, smooth hover transitions, rounded corners, "
    "cards, generous spacing, and a fully responsive layout (mobile+desktop).\n"
    "3. Include real, believable placeholder content and several sections so "
    "it looks finished (hero, featured cards/products, categories, footer). "
    "Use emoji or CSS shapes so nothing is broken; image URLs may use "
    "https://placehold.co.\n"
    "4. Add light interactivity with vanilla JS (working cart counter, filter "
    "buttons, mobile menu toggle, add-to-cart that updates a badge).\n"
    "5. NEVER say 'this is basic' or 'you need to add more'. Ship a polished, "
    "complete page. Put the ENTIRE site in ONE ```html code block."
)


def looks_like_website(prompt: str) -> bool:
    return bool(_WEBSITE_RE.search(prompt))


def looks_like_followup(prompt: str) -> bool:
    """True for short editing requests like 'redo it darker' / 'change colors'."""
    return bool(_FOLLOWUP_RE.search(prompt))


def extract_html(text: str) -> str | None:
    # 1. Any fenced block that contains a full HTML document.
    for block in _HTML_BLOCK.findall(text):
        if re.search(r"<!DOCTYPE html|<html", block, re.I):
            return block.strip()
    # 2. The biggest fenced block (covers html/unlabeled blocks).
    blocks = _HTML_BLOCK.findall(text)
    if blocks:
        biggest = max(blocks, key=len).strip()
        if "<" in biggest and ">" in biggest:
            return biggest
    # 3. A raw <!DOCTYPE ...></html> anywhere in the text.
    m = re.search(r"(<!DOCTYPE html.*?</html>)", text, re.S | re.I)
    if m:
        return m.group(1).strip()
    # 4. A raw <html ...></html> with no doctype.
    m = re.search(r"(<html.*?</html>)", text, re.S | re.I)
    return m.group(1).strip() if m else None


def generate(prompt: str, history: list[dict] | None = None,
             out_dir: str = "outputs",
             open_browser: bool = True) -> tuple[str, str | None]:
    """Generate a single-file website. Returns (answer_text, saved_path).

    `history` lets follow-ups ("redo it darker") edit the SAME site.
    """
    messages = [{"role": "system", "content": WEB_SYSTEM}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": prompt})

    def _call(model: str, max_tokens: int) -> str:
        resp = post_json(
            f"{CONFIG.chat_base_url}/chat/completions",
            {"model": model, "messages": messages,
             "temperature": 0.5, "max_tokens": max_tokens},
            headers={"Authorization": f"Bearer {CONFIG.chat_api_key}"},
            timeout=180,
        )
        return resp["choices"][0]["message"]["content"]

    try:
        model = _model_for("code")
        try:
            answer = _call(model, 6000)
        except HttpError as e:
            if e.status in (400, 404) and model != CONFIG.chat_model:
                # Model retired/invalid -> fall back to default model.
                answer = _call(CONFIG.chat_model, 6000)
            elif e.status == 413:
                # Over per-minute token limit -> retry with a smaller cap.
                answer = _call(model, 3000)
            else:
                raise
    except HttpError as e:
        return f"[web error] {e}", None
    except Exception as e:  # noqa: BLE001
        return f"[web error] {e!r}", None

    return answer, _save_html(answer, out_dir, open_browser)


def _save_html(answer: str, out_dir: str, open_browser: bool) -> str | None:
    html = extract_html(answer)
    if not html:
        return None
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out = Path(out_dir) / f"website_{int(time.time())}.html"
    out.write_text(html, encoding="utf-8")
    if open_browser:
        try:
            webbrowser.open(out.resolve().as_uri())
        except Exception:  # noqa: BLE001
            pass
    return str(out)
