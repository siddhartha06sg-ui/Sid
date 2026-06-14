"""Image generation.

DEFAULT: Pollinations.ai — FREE and KEYLESS. You just build a URL and
download the PNG. Great for getting started with zero signup.

OPTIONAL (better quality): Replicate (Stable Diffusion / Flux). Needs
OMNI_REPLICATE_KEY. Replicate gives some free credits to new accounts.
"""

from __future__ import annotations

import time
import urllib.parse
from pathlib import Path

from ..config import CONFIG
from ..http import get_bytes, post_json, get_json, HttpError


def available() -> tuple[bool, str]:
    if CONFIG.replicate_key:
        return True, "Replicate (Flux/SD) + free Pollinations fallback"
    return True, "Pollinations.ai (free, keyless). Set OMNI_REPLICATE_KEY for higher quality."


def _gen_pollinations(prompt: str, out: Path, width: int, height: int) -> Path:
    encoded = urllib.parse.quote(prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&nologo=true"
    )
    out.write_bytes(get_bytes(url, timeout=180))
    return out


def _gen_replicate(prompt: str, out: Path) -> Path:
    # Uses Flux Schnell (fast, cheap). Replicate uses a predict/poll pattern.
    headers = {"Authorization": f"Token {CONFIG.replicate_key}"}
    create = post_json(
        "https://api.replicate.com/v1/models/black-forest-labs/flux-schnell/predictions",
        {"input": {"prompt": prompt}},
        headers=headers,
    )
    get_url = create["urls"]["get"]
    for _ in range(60):
        status = get_json(get_url, headers=headers)
        if status["status"] == "succeeded":
            output = status["output"]
            img_url = output[0] if isinstance(output, list) else output
            out.write_bytes(get_bytes(img_url))
            return out
        if status["status"] in ("failed", "canceled"):
            raise RuntimeError(f"Replicate failed: {status.get('error')}")
        time.sleep(2)
    raise TimeoutError("Replicate timed out")


def generate(prompt: str, out_dir: str = "outputs", width: int = 1024, height: int = 1024) -> str:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in prompt[:40] if c.isalnum() or c in " -_").strip().replace(" ", "_")
    out = Path(out_dir) / f"img_{safe or 'image'}_{int(time.time())}.png"

    try:
        if CONFIG.replicate_key:
            try:
                return str(_gen_replicate(prompt, out))
            except (HttpError, RuntimeError, TimeoutError):
                pass  # fall through to free option
        return str(_gen_pollinations(prompt, out, width, height))
    except Exception as e:  # noqa: BLE001
        return f"[image error] {e!r}"
