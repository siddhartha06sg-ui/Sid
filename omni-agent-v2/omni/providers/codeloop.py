"""Self-correcting code loop: generate -> run -> fix -> repeat.

The key to making FREE models produce code that actually RUNS.
Only auto-runs Python, in a separate process with a timeout.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

from . import chat


_CODE_BLOCK = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S | re.I)


def extract_python(text: str) -> str | None:
    blocks = _CODE_BLOCK.findall(text)
    if not blocks:
        return None
    return max(blocks, key=len).strip()


def run_python(code: str, timeout: int = 20) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "snippet.py"
        f.write_text(code, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, str(f)],
                capture_output=True, text=True, timeout=timeout, cwd=d,
            )
        except subprocess.TimeoutExpired:
            return False, f"TIMEOUT: ran longer than {timeout}s (possible infinite loop)."
        out = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode == 0, out.strip()


def generate_and_fix(
    prompt: str,
    history: list[dict] | None = None,
    max_attempts: int = 3,
    run: bool = True,
) -> str:
    answer = chat.complete(prompt, mode="code", history=history)
    if not run:
        return answer

    code = extract_python(answer)
    if not code:
        # Not Python (e.g. an HTML/JS website) - just return the answer.
        return answer

    transcript = answer
    for attempt in range(1, max_attempts + 1):
        ok, output = run_python(code)
        if ok:
            note = "\n\nI ran this code and it executed successfully"
            if output:
                note += ". Output:\n```\n" + output[:1500] + "\n```"
            else:
                note += " (no output / defined functions only)."
            return transcript + note

        if attempt == max_attempts:
            return (
                transcript
                + f"\n\nAfter {max_attempts} attempts the code still errors. "
                f"Last error:\n```\n{output[:1500]}\n```"
            )

        fix_prompt = (
            "The code you wrote produced this error when I ran it:\n\n"
            "```\n" + output[:1500] + "\n```\n\n"
            "Fix the bug and return the COMPLETE corrected program in a single "
            "fenced Python block. Keep all working functionality."
        )
        fixed = chat.complete(
            fix_prompt, mode="code",
            history=(history or []) + [{"role": "assistant", "content": transcript}],
        )
        new_code = extract_python(fixed)
        if not new_code:
            return fixed
        code = new_code
        transcript = fixed

    return transcript
