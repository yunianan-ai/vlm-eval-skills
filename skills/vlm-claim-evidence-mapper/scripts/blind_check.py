"""Send only the original question and an independent control to Chat Completions."""
import argparse
import base64
import json
import os
import hashlib
import uuid
from datetime import datetime, timezone
from typing import Optional
from http.client import HTTPException
import random
import re
import struct
import zlib
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


# Embedded Python may omit the script directory from its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapping_io import publish, preflight


def control_png(mode: str, width: int = 256, height: int = 256, seed: int = 42) -> bytes:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + kind + payload +
                struct.pack(">I", zlib.crc32(kind + payload)))

    rng = random.Random(seed)
    rows = bytearray()
    for _ in range(height):
        rows.append(0)
        if mode == "noise":
            rows.extend(max(0, min(255, round(rng.gauss(128, 40)))) for _ in range(width))
        else:
            rows.extend(bytes(width))
    header = struct.pack(">2I5B", width, height, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


def response_text(content: object) -> str:
    if isinstance(content, list):
        content = "".join(part["text"] for part in content
                          if isinstance(part, dict) and part.get("type") == "text"
                          and isinstance(part.get("text"), str))
    if not isinstance(content, str) or not content.strip():
        raise ValueError("empty model response")
    return content


def error_summary(error: HTTPError, key: str) -> str:
    """Read only a bounded response body. Never stringify the request or headers."""
    try:
        raw = error.read(8193)
        if not raw or len(raw) > 8192:
            return ""
        text = raw.decode("utf-8", errors="replace").strip()
        if text.startswith(("{", "[")):
            parsed = json.loads(text)
            detail = parsed.get("error", parsed)
            text = detail.get("message") if isinstance(detail, dict) else detail
        if not isinstance(text, str) or not text.strip():
            return ""
        # Drop credential-bearing or header-like replies instead of quoting them.
        if key in text or re.search(
                r"(?i)authorization|bearer\b|api[ _-]?key|cookie|password|secret|token\s*[:=]|"
                r"sk-[\w-]+|headers?\s*[:=]|\b[\w-]+\s*:\s", text):
            return ""
        return " ".join("".join(c if c.isprintable() else " " for c in text).split())[:200]
    except (OSError, HTTPException, ValueError, AttributeError, RecursionError):
        return ""
    finally:
        error.close()


def check(prompt: str, mode: str, mock: bool, *, width: int = 256, height: int = 256,
          seed: int = 42, temperature: Optional[float] = None, top_p: Optional[float] = None,
          max_tokens: Optional[int] = None, model_seed: Optional[int] = None,
          timeout: int = 60, trial: int = 1) -> dict:
    if not (1 <= width <= 8192 and 1 <= height <= 8192 and width*height <= 16777216):
        raise ValueError("invalid control dimensions (maximum 16 megapixels)")
    if ((temperature is not None and not 0 <= temperature <= 2) or
            (top_p is not None and not 0 < top_p <= 1) or
            (max_tokens is not None and max_tokens < 1) or not 1 <= timeout <= 3600):
        raise ValueError("invalid sampling parameters or timeout")
    sampling = dict(temperature=temperature, top_p=top_p, max_tokens=max_tokens, seed=model_seed)
    meta = dict(prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), mode=mode,
                mock=mock, trial=trial, sampling=sampling, control=None, requested_at=None,
                response_model=None, request_id=None)
    if not prompt.strip() or mode not in ("black", "noise", "text"):
        raise ValueError("provide a question and a valid control mode")
    content = [{"type": "text", "text": prompt}]
    if mode != "text":
        png = control_png(mode, width, height, seed)
        meta["control"] = dict(width=width, height=height, channels=1,
                               seed=seed if mode == "noise" else None,
                               distribution="clipped Gaussian(128,40)" if mode == "noise" else "black",
                               sha256=hashlib.sha256(png).hexdigest())
        encoded = base64.b64encode(png).decode("ascii")
        content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + encoded}})
    if mock:
        fingerprint = hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()
        return dict(meta, answer="There is a star.", run_id="mock-" + fingerprint,
                    model="synthetic demo")
    key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("VLM_MODEL", "").strip()
    base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    if not key or not model:
        raise ValueError("set OPENAI_API_KEY and VLM_MODEL or use --mock")
    url = urlsplit(base)
    if (not url.hostname or url.username is not None or url.query or url.fragment or
            not (url.scheme == "https" or (url.scheme == "http" and
                 url.hostname in ("localhost", "127.0.0.1", "::1")))):
        raise ValueError("use a trusted HTTPS API base or local HTTP endpoint")
    body = {"model": model, "messages": [{"role": "user", "content": content}]}
    body.update({k: v for k, v in sampling.items() if v is not None})
    meta.update(run_id=str(uuid.uuid4()), requested_at=datetime.now(timezone.utc).isoformat())
    request = Request(base + "/chat/completions", data=json.dumps(body).encode(),
                      headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
            payload = json.load(response)
            answer = payload["choices"][0]["message"]["content"]
            meta.update(response_model=payload.get("model"), request_id=payload.get("id"),
                        http_request_id=getattr(response, "headers", {}).get("x-request-id"))
    except HTTPError as error:
        summary = error_summary(error, key)
        suffix = f" — {summary}" if summary else ""
        raise ValueError(f"API returned HTTP {error.code}{suffix}") from None
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise ValueError("unexpected Chat Completions response") from error
    return dict(meta, answer=response_text(answer), model=model)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", required=True, help="original text question only")
    parser.add_argument("--mode", choices=["text", "black", "noise"], default="black",
                        help="omit image, use black PNG (default), or Gaussian noise")
    parser.add_argument("--mock", action="store_true", help="offline fixed synthetic star answer")
    parser.add_argument("--out", type=Path, required=True, help="output JSON path")
    parser.add_argument("--force", action="store_true", help="replace existing result")
    for name, default, help_text in [
            ("width", 256, "control width"), ("height", 256, "control height"),
            ("seed", 42, "base noise seed, incremented per run"),
            ("model-seed", None, "optional API seed, incremented per run"),
            ("max-tokens", None, "optional generation cap"),
            ("timeout", 60, "seconds per request"), ("runs", 1, "independent requests, 1 to 100")]:
        parser.add_argument("--" + name, type=int, default=default, help=help_text)
    parser.add_argument("--temperature", type=float, help="API temperature [0,2]")
    parser.add_argument("--top-p", type=float, help="API nucleus probability (0,1]")
    args = parser.parse_args()
    try:
        preflight(args.out, (), args.force)
        if not 1 <= args.runs <= 100:
            raise ValueError("runs must be in 1..100")
        runs = [check(args.prompt, args.mode, args.mock, width=args.width, height=args.height,
                      seed=args.seed+i, trial=i+1, temperature=args.temperature, top_p=args.top_p,
                      max_tokens=args.max_tokens, timeout=args.timeout,
                      model_seed=None if args.model_seed is None else args.model_seed+i)
                for i in range(args.runs)]
        publish(args.out, json.dumps({"runs": runs}, indent=2) + "\n", args.force)
    except (ValueError, OSError, RecursionError, HTTPException) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
