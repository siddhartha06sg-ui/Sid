"""The Agent: orchestrates routing + providers + conversation memory."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .router import Intent, classify
from .providers import chat, research, image, video, codeloop, webgen


@dataclass
class AgentResponse:
    intent: Intent
    text: str = ""
    file_path: Optional[str] = None  # relative path for image/video/html outputs


@dataclass
class Agent:
    history: list[dict] = field(default_factory=list)
    max_history: int = 20          # keep more context (was 12)
    auto_run_code: bool = True     # /code requests: run + auto-fix Python
    open_browser: bool = False     # auto-open sites in browser (CLI sets True)
    in_website_mode: bool = False  # sticky: follow-ups keep editing the site

    # ── memory ──────────────────────────────────────────────────────────────

    def _remember(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content})
        # Trim oldest pairs first (always keep system context intact)
        while len(self.history) > self.max_history:
            self.history.pop(0)

    def clear_history(self) -> None:
        self.history.clear()
        self.in_website_mode = False

    # ── capabilities ────────────────────────────────────────────────────────

    def capabilities(self) -> dict[str, tuple[bool, str]]:
        return {
            "chat/code": chat.available(),
            "research":  research.available(),
            "image":     image.available(),
            "video":     video.available(),
        }

    # ── intent handlers ─────────────────────────────────────────────────────

    def _handle_image(self, prompt: str) -> AgentResponse:
        path = image.generate(prompt)
        ok = bool(path) and not path.startswith("[")
        if ok:
            return AgentResponse(Intent.IMAGE,
                                 text=f"Image generated successfully.",
                                 file_path=path)
        return AgentResponse(Intent.IMAGE, text=path)

    def _handle_video(self, prompt: str) -> AgentResponse:
        path = video.generate(prompt)
        ok = bool(path) and not path.startswith("[")
        if ok:
            return AgentResponse(Intent.VIDEO,
                                 text=f"Video generated successfully.",
                                 file_path=path)
        return AgentResponse(Intent.VIDEO, text=path)

    def _handle_research(self, user_input: str, prompt: str) -> AgentResponse:
        text = research.answer(prompt)
        self._remember("user", user_input)
        self._remember("assistant", text)
        return AgentResponse(Intent.RESEARCH, text=text)

    def _handle_website(self, user_input: str, prompt: str) -> AgentResponse:
        """Generate / edit a single-file website and maintain sticky mode."""
        answer, path = webgen.generate(
            prompt, history=self.history, open_browser=self.open_browser
        )
        self.in_website_mode = True
        self._remember("user", user_input)
        self._remember("assistant", answer)

        if path:
            msg = answer + f"\n\n✅ Website saved to: `{path}`"
        else:
            msg = (
                answer
                + "\n\n⚠️ Couldn't extract a complete HTML file from the reply. "
                "Try asking: 'redo it as a single HTML file'."
            )
        return AgentResponse(Intent.CODE, text=msg, file_path=path)

    def _handle_code(self, user_input: str, prompt: str) -> AgentResponse:
        """Non-website code: self-correcting Python loop."""
        self.in_website_mode = False
        text = codeloop.generate_and_fix(
            prompt, history=self.history, run=self.auto_run_code
        )
        self._remember("user", user_input)
        self._remember("assistant", text)
        return AgentResponse(Intent.CODE, text=text)

    def _handle_chat(self, user_input: str, prompt: str) -> AgentResponse:
        text = chat.complete(prompt, mode="chat", history=self.history)
        self._remember("user", user_input)
        self._remember("assistant", text)
        return AgentResponse(Intent.CHAT, text=text)

    # ── main entry point ────────────────────────────────────────────────────

    def handle(self, user_input: str) -> AgentResponse:
        if not user_input.strip():
            return AgentResponse(Intent.CHAT, text="Please enter a message.")

        intent, prompt = classify(user_input)

        # Sticky website mode: short edits ("redo it darker") keep editing.
        if (
            self.in_website_mode
            and intent in (Intent.CODE, Intent.CHAT)
            and not webgen.looks_like_website(prompt)
            and webgen.looks_like_followup(prompt)
        ):
            return self._handle_website(user_input, user_input.strip())

        if intent is Intent.IMAGE:
            return self._handle_image(prompt)

        if intent is Intent.VIDEO:
            return self._handle_video(prompt)

        if intent is Intent.RESEARCH:
            return self._handle_research(user_input, prompt)

        if intent is Intent.CODE:
            if webgen.looks_like_website(prompt):
                return self._handle_website(user_input, prompt)
            return self._handle_code(user_input, prompt)

        # Default: chat
        self.in_website_mode = False
        return self._handle_chat(user_input, prompt)
