"""Thin model-gateway abstraction so the service is testable without network."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .config import Settings


class UpstreamError(RuntimeError):
    """Model gateway failure (mapped to HTTP 502; details are not shown to clients)."""


@dataclass(frozen=True)
class ChatResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = ""


class LLMClient(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...
    def chat(self, system: str, user: str, model: str | None = None) -> ChatResult: ...


class OpenAICompatibleLLM:
    """UNC AI Gateway (Azure OpenAI) through the OpenAI SDK."""

    def __init__(self, settings: Settings) -> None:
        from openai import OpenAI  # imported lazily so tests need no key
        if not settings.api_key:
            raise UpstreamError("UNC_AI_API_KEY is not configured")
        self._client = OpenAI(api_key=settings.api_key, base_url=settings.base_url,
                              timeout=30.0, max_retries=2)
        self._embed_model = settings.embed_model
        self._chat_model = settings.chat_model

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            resp = self._client.embeddings.create(model=self._embed_model, input=texts)
        except Exception as exc:  # noqa: BLE001 - normalize SDK errors
            raise UpstreamError(type(exc).__name__) from exc
        return [item.embedding for item in resp.data]

    def chat(self, system: str, user: str, model: str | None = None) -> ChatResult:
        used = model or self._chat_model
        try:
            resp = self._client.chat.completions.create(
                model=used, temperature=0,
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": user}])
        except Exception as exc:  # noqa: BLE001
            raise UpstreamError(type(exc).__name__) from exc
        usage = resp.usage
        return ChatResult(resp.choices[0].message.content or "",
                          getattr(usage, "prompt_tokens", 0) or 0,
                          getattr(usage, "completion_tokens", 0) or 0, used)
