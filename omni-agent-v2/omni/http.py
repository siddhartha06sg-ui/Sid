"""Minimal HTTP helpers — stdlib only (works on Python 3.14+).

Groq sits behind Cloudflare which blocks requests without browser-style
User-Agent headers. We send one on every request to avoid 403s.
"""

from __future__ import annotations

import json
import time
import urllib.request
import urllib.error
from typing import Any


_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0 Safari/537.36 OmniAgent/1.0"
)


def _base_headers() -> dict[str, str]:
    return {"User-Agent": _UA, "Accept": "*/*"}


class HttpError(Exception):
    """Raised for non-2xx HTTP responses."""

    def __init__(self, status: int, body: str) -> None:
        super().__init__(f"HTTP {status}: {body[:500]}")
        self.status = status
        self.body = body


def _open(req: urllib.request.Request, timeout: int) -> Any:
    """Wrap urlopen with retry on transient 429/503."""
    for attempt in range(3):
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise HttpError(e.code, e.read().decode("utf-8", "replace")) from e


def post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in _base_headers().items():
        req.add_header(k, v)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with _open(req, timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_json(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    req = urllib.request.Request(url, method="GET")
    for k, v in _base_headers().items():
        req.add_header(k, v)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with _open(req, timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_bytes(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 180,
) -> bytes:
    req = urllib.request.Request(url, method="GET")
    for k, v in _base_headers().items():
        req.add_header(k, v)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise HttpError(e.code, e.read().decode("utf-8", "replace")) from e
