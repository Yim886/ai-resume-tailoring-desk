"""OpenAI provider, for the course's OpenAI key (LLM_PROVIDER=openai).

Models are set with OPENAI_MODEL (Balanced and Most capable) and OPENAI_MODEL_QUICK (Fast).
"""
from __future__ import annotations

import os
from typing import AsyncIterator

import openai

from .llm import Delta, Done, Event, LLMError, Tier


class OpenAIProvider:
    name = "openai"

    def __init__(self) -> None:
        default = os.getenv("OPENAI_MODEL", "gpt-5.5")
        self.models = {
            "quick": os.getenv("OPENAI_MODEL_QUICK", "gpt-5.4-mini"),
            "default": default,
            "complex": os.getenv("OPENAI_MODEL_COMPLEX", default),
        }
        # Reasoning models count their thinking tokens against this limit too.
        self.max_tokens = int(os.getenv("OPENAI_MAX_OUTPUT_TOKENS", "32000"))
        self.json_mode = os.getenv("OPENAI_JSON_MODE", "true").lower() != "false"
        self.client = openai.AsyncOpenAI()  # reads OPENAI_API_KEY

    async def stream(self, prompt: str, tier: Tier) -> AsyncIterator[Event]:
        model = self.models[tier]
        finish = None
        try:
            chunks = await self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_completion_tokens=self.max_tokens,
                # Every request from the page asks for one JSON object; JSON mode makes the reply parse reliably.
                response_format={"type": "json_object"} if self.json_mode else {"type": "text"},
                stream=True,
            )
            async for chunk in chunks:
                if not chunk.choices:
                    continue
                choice = chunk.choices[0]
                if choice.delta and choice.delta.content:
                    yield Delta(choice.delta.content)
                if choice.finish_reason:
                    finish = choice.finish_reason
        except openai.AuthenticationError:
            raise LLMError("server_error", "The server's OpenAI API key is missing or invalid.", 500)
        except openai.NotFoundError:
            raise LLMError("server_error", f"The model {model!r} isn't available with this OpenAI key. Set OPENAI_MODEL to one it can use.", 500)
        except openai.PermissionDeniedError:
            raise LLMError("server_error", f"This OpenAI key isn't allowed to use {model!r}. Set OPENAI_MODEL to one it can use.", 500)
        except openai.RateLimitError:
            raise LLMError("rate_limited", "The AI service is busy or out of quota. Wait a minute and try again.", 429)
        except openai.BadRequestError as e:
            raise LLMError("server_error", f"The AI service rejected the request: {e.message}", 400)
        except openai.APIStatusError as e:
            raise LLMError("server_error", f"The AI service returned an error ({e.status_code}). Try again.")
        except openai.APIConnectionError:
            raise LLMError("network", "The server couldn't reach the AI service. Try again.")

        if finish == "content_filter":
            raise LLMError("refused", "The AI declined this request. Check the job description and try again.", 422)
        yield Done(truncated=finish == "length", model=model)
