"""
MemoryTwin Chat Service

Orchestrates the complete chat flow for Memory Twin interactions.
"""

import logging
import time
from dataclasses import dataclass
from typing import Optional, List, Dict, Any

from app.ai.llm import llm_service
from app.ai.persona_engine import persona_engine
from app.memory.retriever import memory_retriever

logger = logging.getLogger(__name__)

# In-memory session store
_session_store: Dict[str, List[Dict[str, str]]] = {}


@dataclass
class ChatServiceResult:
    """Result of a chat service interaction."""
    reply: str
    twin_id: str
    session_id: str
    sources: List[str]
    tokens_used: Optional[int]
    latency_ms: int
    memories_used: int


def _get_session_history(session_id: str) -> List[Dict[str, str]]:
    """Get or create session history."""
    return _session_store.setdefault(session_id, [])


def _append_session(session_id: str, role: str, content: str):
    """Append a message to session and trim history."""
    history = _get_session_history(session_id)
    history.append({"role": role, "content": content})
    _trim_history(history)


def _trim_history(history: List[Dict[str, str]], max_messages: int = 8):
    """Trim history to keep only the last max_messages."""
    if len(history) > max_messages:
        history[:] = history[-max_messages:]


def _history_to_context(history: List[Dict[str, str]]) -> Optional[str]:
    """Extract conversation context from history."""
    # Use the last assistant message as context
    for msg in reversed(history):
        if msg["role"] == "assistant":
            return msg["content"]
    return None


async def chat_with_twin(
    message: str,
    twin_id: str,
    session_id: str,
    user_id: Optional[str] = None,
    include_sources: bool = False
) -> ChatServiceResult:
    """Process a chat message with a Memory Twin."""
    start_time = time.time()

    # Validate input
    message = message.strip()
    if not message:
        raise ValueError("Message cannot be empty")

    logger.info(f"Processing chat for twin '{twin_id}' in session '{session_id}'")

    # Retrieve memories
    memories = []
    try:
        memories = await memory_retriever.retrieve_texts(
            query=message,
            twin_id=twin_id,
            top_k=5
        )
        if not memories:
            logger.warning(f"No memories retrieved for twin '{twin_id}'")
    except Exception as e:
        logger.error(f"Memory retrieval failed: {e}")

    # Get session history
    history = _get_session_history(session_id)
    conversation_context = _history_to_context(history)

    # Build system prompt
    system_prompt = persona_engine.build_system_prompt(
        twin_id=twin_id,
        retrieved_memories=memories,
        conversation_context=conversation_context
    )

    # Build messages for LLM
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": message})

    # Generate response
    reply = ""
    tokens_used = None

    if llm_service.available:
        try:
            result = await llm_service.generate_messages_response(
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
            reply = result.text
            tokens_used = result.tokens_used
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            reply = "I am quiet for a moment. My memories are gathering."
    else:
        logger.warning("LLM service not available, using fallback response")
        reply = "I am quiet for a moment. My memories are gathering."

    # Save to session
    _append_session(session_id, "user", message)
    _append_session(session_id, "assistant", reply)

    # Calculate latency
    latency_ms = int((time.time() - start_time) * 1000)

    # Prepare sources
    sources = memories if include_sources else []

    logger.info(f"Chat completed for twin '{twin_id}' in {latency_ms}ms")

    return ChatServiceResult(
        reply=reply,
        twin_id=twin_id,
        session_id=session_id,
        sources=sources,
        tokens_used=tokens_used,
        latency_ms=latency_ms,
        memories_used=len(memories)
    )