"""LLM providers. Each provider streams text for one prompt and reports how it ended.

The default provider is Claude (Anthropic API). `llm_openai.py` holds an optional
OpenAI provider for teams that only have the course's OpenAI key.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import AsyncIterator, Literal, Protocol, Union

import anthropic

Tier = Literal["quick", "default", "complex"]


@dataclass
class Delta:
    text: str


@dataclass
class Done:
    truncated: bool
    model: str


Event = Union[Delta, Done]


class LLMError(Exception):
    """An error the frontend can show. `code` matches what the page understands."""

    def __init__(self, code: str, message: str, status: int = 502):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class Provider(Protocol):
    name: str

    def stream(self, prompt: str, tier: Tier) -> AsyncIterator[Event]: ...


class AnthropicProvider:
    """Claude Opus 5.5 for every request; the page's speed setting picks the effort level."""

    name = "anthropic"
    EFFORT = {"quick": "low", "default": "medium", "complex": "high"}

    def __init__(self) -> None:
        if not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
        self.max_tokens = int(os.getenv("MAX_OUTPUT_TOKENS", "64000"))
        self.client = anthropic.AsyncAnthropic()  # reads ANTHROPIC_API_KEY

    async def stream(self, prompt: str, tier: Tier) -> AsyncIterator[Event]:
        try:
            async with self.client.beta.messages.stream(
                model=self.model,
                max_tokens=self.max_tokens,
                output_config={"effort": self.EFFORT[tier]},
                # If a safety classifier declines, the API retries on a fallback model in the same call.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                messages=[{"role": "user", "content": prompt}],
            ) as stream:
                async for text in stream.text_stream:
                    yield Delta(text)
                final = await stream.get_final_message()
        except anthropic.AuthenticationError:
            raise LLMError("server_error", "The server's Anthropic API key is missing or invalid.", 500)
        except anthropic.PermissionDeniedError:
            raise LLMError("server_error", "The server's Anthropic API key can't use this model.", 500)
        except anthropic.RateLimitError:
            raise LLMError("rate_limited", "The AI service is busy. Wait a minute and try again.", 429)
        except anthropic.BadRequestError as e:
            raise LLMError("server_error", f"The AI service rejected the request: {e.message}", 400)
        except anthropic.APIStatusError as e:
            raise LLMError("server_error", f"The AI service returned an error ({e.status_code}). Try again.")
        except anthropic.APIConnectionError:
            raise LLMError("network", "The server couldn't reach the AI service. Try again.")

        if final.stop_reason == "refusal":
            raise LLMError("refused", "The AI declined this request. Check the job description and try again.", 422)
        yield Done(truncated=final.stop_reason == "max_tokens", model=final.model)


def make_provider() -> Provider:
    """LLM_PROVIDER picks the provider; otherwise use whichever API key is set (Claude first)."""
    choice = os.getenv("LLM_PROVIDER", "").strip().lower()
    if not choice:
        choice = "openai" if os.getenv("OPENAI_API_KEY") and not os.getenv("ANTHROPIC_API_KEY") else "anthropic"
    if choice == "openai":
        from .llm_openai import OpenAIProvider

        return OpenAIProvider()
    if choice == "anthropic":
        return AnthropicProvider()
    raise ValueError(f"Unknown LLM_PROVIDER {choice!r}: use 'anthropic' or 'openai'.")
