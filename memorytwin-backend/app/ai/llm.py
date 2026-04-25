"""
MemoryTwin LLM Service

Centralized interface for LLM and embedding operations using OpenAI.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional, List, Dict, Any

from openai import AsyncOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ChatResult:
    """Result of a chat completion."""
    text: str
    model: str
    tokens_used: Optional[int] = None
    finish_reason: Optional[str] = None


@dataclass
class EmbeddingResult:
    """Result of an embedding creation."""
    vector: List[float]
    model: str


class LLMService:
    """Service for interacting with LLM and embedding providers."""

    def __init__(self):
        self._client: Optional[AsyncOpenAI] = None
        if settings.OPENAI_API_KEY:
            self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        else:
            logger.warning("OpenAI API key not configured. LLM operations will fail at runtime.")

    @property
    def available(self) -> bool:
        """Check if the LLM service is available."""
        return self._client is not None

    async def _retry_with_backoff(self, func, *args, **kwargs):
        """Retry a function with exponential backoff."""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                wait_time = 2 ** attempt
                logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {wait_time}s...")
                await asyncio.sleep(wait_time)

    async def generate_chat_response(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.7,
        max_tokens: int = 500,
        model: Optional[str] = None
    ) -> ChatResult:
        """Generate a chat response from system and user messages."""
        if not self.available:
            raise RuntimeError("LLM service not available: OpenAI API key not configured")

        messages = [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": user_message.strip()}
        ]

        return await self.generate_messages_response(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            model=model
        )

    async def generate_messages_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 500,
        model: Optional[str] = None
    ) -> ChatResult:
        """Generate a chat response from a list of messages."""
        if not self.available:
            raise RuntimeError("LLM service not available: OpenAI API key not configured")

        model_name = model or settings.OPENAI_MODEL

        async def _call():
            response = await self._client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            choice = response.choices[0]
            return ChatResult(
                text=choice.message.content,
                model=response.model,
                tokens_used=response.usage.total_tokens if response.usage else None,
                finish_reason=choice.finish_reason
            )

        logger.info(f"Generating chat response with model {model_name}")
        try:
            result = await self._retry_with_backoff(_call)
            logger.info("Chat response generated successfully")
            return result
        except Exception as e:
            logger.error(f"Failed to generate chat response: {e}")
            raise

    async def create_embedding(
        self,
        text: str,
        model: Optional[str] = None
    ) -> EmbeddingResult:
        """Create an embedding for the given text."""
        if not self.available:
            raise RuntimeError("LLM service not available: OpenAI API key not configured")

        text = text.strip()
        if not text:
            raise ValueError("Text cannot be empty for embedding")

        model_name = model or settings.EMBEDDING_MODEL

        async def _call():
            response = await self._client.embeddings.create(
                input=text,
                model=model_name
            )
            return EmbeddingResult(
                vector=response.data[0].embedding,
                model=response.model
            )

        logger.info(f"Creating embedding with model {model_name}")
        try:
            result = await self._retry_with_backoff(_call)
            logger.info("Embedding created successfully")
            return result
        except Exception as e:
            logger.error(f"Failed to create embedding: {e}")
            raise


# Singleton instance
llm_service = LLMService()