"""Resume Tailoring Desk API.

GET  /healthz       liveness/readiness check (used by Cloud Run probes)
GET  /api/config    which LLM provider is active and whether an access code is needed
POST /api/generate  streams the model's answer for one prompt as NDJSON events
GET  /              the single-page frontend (frontend/index.html + runtime.js)
"""
from __future__ import annotations

import hmac
import json
import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .llm import Delta, LLMError, Provider, make_provider

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger("resume-desk")

MAX_PROMPT_CHARS = int(os.getenv("MAX_PROMPT_CHARS", "400000"))
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "20"))
ACCESS_CODE = os.getenv("ACCESS_CODE", "")
FRONTEND_DIR = Path(os.getenv("FRONTEND_DIR", Path(__file__).resolve().parents[2] / "frontend"))

app = FastAPI(title="Resume Tailoring Desk API", version="1.0.0")

_provider: Provider | None = None


def get_provider() -> Provider:
    """Create the provider on first use, so the app still starts (and /healthz answers) without a key."""
    global _provider
    if _provider is None:
        _provider = make_provider()
    return _provider


def set_provider(provider: Provider | None) -> None:
    """Swap the provider (used by tests)."""
    global _provider
    _provider = provider


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1)
    model_tier: Literal["quick", "default", "complex"] = "default"


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"code": code, "message": message})


# ---- simple per-client rate limit (per container instance) ----
_hits: dict[str, deque] = defaultdict(deque)


def client_ip(request: Request) -> str:
    # Cloud Run puts the caller's address first in X-Forwarded-For.
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def rate_limited(ip: str) -> bool:
    now = time.monotonic()
    hits = _hits[ip]
    while hits and now - hits[0] > 60:
        hits.popleft()
    if len(hits) >= RATE_LIMIT_PER_MIN:
        return True
    hits.append(now)
    return False


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/api/config")
def config():
    return {
        "provider": os.getenv("LLM_PROVIDER") or "auto",
        "access_code_required": bool(ACCESS_CODE),
        "max_prompt_chars": MAX_PROMPT_CHARS,
    }


@app.post("/api/generate")
async def generate(body: GenerateRequest, request: Request):
    if ACCESS_CODE and not hmac.compare_digest(request.headers.get("x-access-code", ""), ACCESS_CODE):
        return error(401, "not_granted", "An access code is needed to use the AI features.")
    ip = client_ip(request)
    if rate_limited(ip):
        return error(429, "rate_limited", "Too many requests right now. Wait a minute and try again.")
    if len(body.prompt) > MAX_PROMPT_CHARS:
        return error(413, "too_large", "This request is too large. Untick supporting files the AI doesn't need.")
    try:
        provider = get_provider()
    except Exception as e:  # bad configuration: missing API key or unknown LLM_PROVIDER
        log.error("provider setup failed: %s", e)
        return error(500, "server_error", "The AI service isn't set up on the server yet (missing API key).")

    async def events():
        started, chars, outcome = time.monotonic(), 0, "ok"
        try:
            async for ev in provider.stream(body.prompt, body.model_tier):
                if isinstance(ev, Delta):
                    chars += len(ev.text)
                    yield json.dumps({"type": "delta", "text": ev.text}) + "\n"
                else:
                    outcome = "truncated" if ev.truncated else "ok"
                    yield json.dumps({"type": "done", "truncated": ev.truncated, "model": ev.model}) + "\n"
        except LLMError as e:
            outcome = e.code
            yield json.dumps({"type": "error", "code": e.code, "message": e.message}) + "\n"
        except Exception:
            outcome = "crash"
            log.exception("generation failed")
            yield json.dumps({"type": "error", "code": "server_error", "message": "Something went wrong on the server. Try again."}) + "\n"
        finally:
            # One structured line per request: Cloud Logging indexes it, and it never includes the resume text.
            log.info(json.dumps({
                "event": "generate", "provider": provider.name, "tier": body.model_tier,
                "prompt_chars": len(body.prompt), "output_chars": chars, "outcome": outcome,
                "seconds": round(time.monotonic() - started, 1),
            }))

    return StreamingResponse(
        events(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


# The frontend is mounted last so the API routes above take priority.
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
else:
    log.warning("frontend folder not found at %s; serving the API only", FRONTEND_DIR)
