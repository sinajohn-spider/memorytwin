"""
MemoryTwin Memory Retriever

Retrieves relevant memories using semantic search and embeddings.
"""

import asyncio
import logging
import math
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from uuid import uuid4

from app.ai.llm import llm_service
from app.core.config import settings

logger = logging.getLogger(__name__)

# Try to import vector store, fallback to in-memory
try:
    from app.memory.vector_store import VectorStore
    VECTOR_STORE_AVAILABLE = True
except ImportError:
    VECTOR_STORE_AVAILABLE = False
    logger.warning("Vector store not available, using in-memory fallback")


@dataclass
class MemoryHit:
    """A retrieved memory with metadata."""
    memory_id: str
    twin_id: str
    content: str
    score: float
    source_type: Optional[str] = None
    timestamp: Optional[str] = None
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class MemoryRetriever:
    """Retriever for semantic memory search."""

    def __init__(self):
        self._fallback_memories: List[Dict[str, Any]] = []
        self._vector_store = VectorStore() if VECTOR_STORE_AVAILABLE else None

    @property
    def available(self) -> bool:
        """Check if the retriever backend is available."""
        return VECTOR_STORE_AVAILABLE or llm_service.available

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        if len(vec1) != len(vec2):
            return 0.0
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        return dot_product / (norm1 * norm2) if norm1 and norm2 else 0.0

    def _normalize_text(self, text: str) -> str:
        """Normalize text for processing."""
        return text.strip()

    async def retrieve(
        self,
        query: str,
        twin_id: str,
        top_k: int = 5,
        min_score: float = 0.0
    ) -> List[MemoryHit]:
        """Retrieve relevant memories for a query."""
        query = self._normalize_text(query)
        if not query:
            raise ValueError("Query cannot be empty")

        logger.info(f"Retrieving memories for twin '{twin_id}' with query: {query[:50]}...")

        # Generate query embedding
        try:
            query_result = await llm_service.create_embedding(query)
            query_embedding = query_result.vector
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            return []

        hits = []

        if self._vector_store:
            # Use vector store
            try:
                results = await self._vector_store.search(
                    query_embedding=query_embedding,
                    twin_id=twin_id,
                    top_k=top_k
                )
                for result in results:
                    if result['score'] >= min_score:
                        hits.append(MemoryHit(
                            memory_id=result['memory_id'],
                            twin_id=twin_id,
                            content=result['content'],
                            score=result['score'],
                            source_type=result.get('source_type'),
                            timestamp=result.get('timestamp'),
                            metadata=result.get('metadata', {})
                        ))
            except Exception as e:
                logger.error(f"Vector store search failed: {e}")
                return []
        else:
            # Fallback in-memory search
            twin_memories = [m for m in self._fallback_memories if m['twin_id'] == twin_id]
            for memory in twin_memories:
                score = self._cosine_similarity(query_embedding, memory['embedding'])
                if score >= min_score:
                    hits.append(MemoryHit(
                        memory_id=memory['memory_id'],
                        twin_id=twin_id,
                        content=memory['content'],
                        score=score,
                        metadata=memory.get('metadata', {})
                    ))

            hits.sort(key=lambda x: x.score, reverse=True)
            hits = hits[:top_k]

        if not hits:
            logger.warning(f"No memories found for twin '{twin_id}' with query")

        return hits

    async def retrieve_texts(
        self,
        query: str,
        twin_id: str,
        top_k: int = 5
    ) -> List[str]:
        """Retrieve memory texts only."""
        hits = await self.retrieve(query, twin_id, top_k)
        return [hit.content for hit in hits]

    async def add_memory(
        self,
        twin_id: str,
        content: str,
        metadata: Optional[Dict] = None
    ) -> MemoryHit:
        """Add a memory to the fallback store."""
        if self._vector_store:
            # Use vector store
            memory_id = await self._vector_store.add_memory(
                twin_id=twin_id,
                content=content,
                metadata=metadata or {}
            )
            return MemoryHit(
                memory_id=memory_id,
                twin_id=twin_id,
                content=content,
                score=1.0,  # Placeholder
                metadata=metadata or {}
            )

        # Fallback in-memory
        content = self._normalize_text(content)
        if not content:
            raise ValueError("Memory content cannot be empty")

        try:
            embedding_result = await llm_service.create_embedding(content)
            embedding = embedding_result.vector
        except Exception as e:
            logger.error(f"Failed to generate embedding for memory: {e}")
            raise

        memory_id = str(uuid4())
        memory = {
            "memory_id": memory_id,
            "twin_id": twin_id,
            "content": content,
            "embedding": embedding,
            "metadata": metadata or {}
        }
        self._fallback_memories.append(memory)

        return MemoryHit(
            memory_id=memory_id,
            twin_id=twin_id,
            content=content,
            score=1.0,
            metadata=metadata or {}
        )

    def clear_fallback_memories(self) -> int:
        """Clear all fallback memories and return count."""
        count = len(self._fallback_memories)
        self._fallback_memories.clear()
        logger.info(f"Cleared {count} fallback memories")
        return count


# Singleton instance
memory_retriever = MemoryRetriever()