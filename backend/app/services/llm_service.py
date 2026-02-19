"""Extensible LLM service: abstract interface + Groq (default)."""
from abc import ABC, abstractmethod
from typing import Optional, Protocol

from app.config import Settings


class LLMServiceProtocol(Protocol):
    """Protocol for LLM completion."""

    async def complete(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        ...


class BaseLLMService(ABC):
    """Abstract base for LLM implementations."""

    @abstractmethod
    async def complete(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        pass


class GroqLLMService(BaseLLMService):
    """Groq implementation using OpenAI-compatible API."""

    def __init__(self, api_key: str, model: str):
        self._api_key = api_key
        self._model = model

    async def complete(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise RuntimeError("openai package required for Groq. Install: pip install openai")

        client = AsyncOpenAI(
            api_key=self._api_key,
            base_url="https://api.groq.com/openai/v1",
        )
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await client.chat.completions.create(
            model=self._model,
            messages=messages,
            max_tokens=1024,
            temperature=0.3,
        )
        return (response.choices[0].message.content or "").strip()


class OpenAILLMService(BaseLLMService):
    """OpenAI implementation (extensibility)."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self._api_key = api_key
        self._model = model

    async def complete(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self._api_key)
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await client.chat.completions.create(
            model=self._model,
            messages=messages,
            max_tokens=1024,
            temperature=0.3,
        )
        return (response.choices[0].message.content or "").strip()


def get_llm_service() -> BaseLLMService:
    """Factory: return LLM implementation based on LLM_PROVIDER."""
    s = Settings()
    provider = (s.llm_provider or "groq").lower().strip()
    if provider == "groq":
        if not s.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
        return GroqLLMService(api_key=s.groq_api_key, model=s.groq_model)
    if provider == "openai":
        if not s.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        return OpenAILLMService(api_key=s.openai_api_key)
    raise ValueError(f"Unknown LLM_PROVIDER: {provider}. Use groq or openai.")
