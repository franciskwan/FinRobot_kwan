from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from openai import OpenAI


@dataclass(slots=True)
class LLMResult:
    content: str
    used_model: str
    attempts: list[str]


class LiteLLMChatClient:
    def __init__(self, base_url: str, api_key: str, timeout_seconds: int = 120):
        self._client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout_seconds)

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        primary_model: str,
        fallback_models: Sequence[str] | None = None,
        temperature: float = 0.2,
    ) -> LLMResult:
        attempts: list[str] = []
        model_candidates = [primary_model, *(fallback_models or [])]
        deduped_models = list(dict.fromkeys(model_candidates))
        last_exc: Exception | None = None

        for model in deduped_models:
            attempts.append(model)
            try:
                response = self._client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature,
                )
                message = response.choices[0].message.content if response.choices else None
                if not message:
                    raise RuntimeError(f"LLM returned empty content for model `{model}`.")
                return LLMResult(content=message, used_model=model, attempts=attempts)
            except Exception as exc:  # noqa: BLE001
                last_exc = exc

        raise RuntimeError(
            f"All model candidates failed: {', '.join(deduped_models)}. "
            f"Last error: {last_exc}"
        )
