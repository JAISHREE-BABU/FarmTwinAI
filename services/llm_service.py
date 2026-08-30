"""LLM abstraction layer.

              LLM SERVICE
                   |
          +--------+--------+
          v                 v
       API MODEL        MOCK/LOCAL
          |                 |
          +--------+--------+
                   v
               AI OUTPUT

If OPENAI_API_KEY (or another OpenAI-compatible free-tier key) is not set,
`generate()` returns a deterministic, rule-based text response instead of
calling any network API. Nothing here is coupled to one provider - swap
LLM_BASE_URL/LLM_MODEL in .env for any OpenAI-compatible free endpoint
(OpenAI, Groq, OpenRouter free models, etc.).
"""
from __future__ import annotations

import requests

import config


class LLMService:
    def __init__(self) -> None:
        self.available = config.HAS_LLM_KEY

    def generate(self, system_prompt: str, user_prompt: str, mock_fallback: str) -> str:
        """Return an LLM completion, or `mock_fallback` if no key is
        configured or the live call fails for any reason."""
        if not self.available:
            return mock_fallback
        try:
            resp = requests.post(
                f"{config.LLM_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
                json={
                    "model": config.LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 400,
                },
                timeout=config.HTTP_TIMEOUT_SECONDS,
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            return content.strip() or mock_fallback
        except Exception:
            return mock_fallback


_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
