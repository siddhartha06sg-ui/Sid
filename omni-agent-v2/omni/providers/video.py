"""Video generation (Kling-style text-to-video).

HONEST NOTE: There is no high-quality, unlimited, truly-free text-to-video
API. This module wires up Replicate, which hosts open text-to-video models
(e.g. Zeroscope / LTX-Video). New Replicate accounts get some free credits,
and these models are very cheap per run — so it's "basically free to try."

If you have no key, this provider explains exactly how to enable it instead
of failing silently.
"""

from __future__ import annotations

import time
from pathlib import Path

from ..config import CONFIG
from ..http import post_json, get_json, get_bytes, HttpError

# A small, cheap open text-to-video model on Replicate.
_MODEL_VERSION = (
    # lightricks/ltx-video — update this hash if Replicate changes versions.
    "ltx-video"
)


def available() -> tuple[bool, str]:
    if CONFIG.replicate_key:
        return True, "Replicate text-to-video (cheap; free trial credits)"
    return False, (
        "Video needs a Replicate key (has free trial credits).\n"
        "  1. Sign up at https://replicate.com\n"
        "  2. Get a token at https://replicate.com/account/api-tokens\n"
        "  3. Set OMNI_REPLICATE_KEY=...\n"
        "Truly-free unlimited video generation does not currently exist."
    )


def generate(prompt: str, out_dir: str = "outputs") -> str:
    ok, msg = available()
    if not ok:
        return "[video unavailable]\n" + msg

    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out = Path(out_dir) / f"video_{int(time.time())}.mp4"
    headers = {"Authorization": f"Token {CONFIG.replicate_key}"}

    try:
        create = post_json(
            "https://api.replicate.com/v1/models/lightricks/ltx-video/predictions",
            {"input": {"prompt": prompt}},
            headers=headers,
        )
        get_url = create["urls"]["get"]
        for _ in range(150):  # video takes longer
            status = get_json(get_url, headers=headers)
            if status["status"] == "succeeded":
                output = status["output"]
                vid_url = output[0] if isinstance(output, list) else output
                out.write_bytes(get_bytes(vid_url, timeout=300))
                return str(out)
            if status["status"] in ("failed", "canceled"):
                return f"[video error] {status.get('error')}"
            time.sleep(3)
        return "[video error] timed out"
    except HttpError as e:
        return f"[video error] {e}"
    except Exception as e:  # noqa: BLE001
        return f"[video error] {e!r}"
