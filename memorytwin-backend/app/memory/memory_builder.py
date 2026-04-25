"""
MemoryTwin Memory Builder

Transforms raw inputs into stored semantic memories with embeddings.
"""

import logging
import re
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from uuid import uuid4

from app.ai.llm import llm_service
from app.memory.vector_store import vector_store
from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class BuiltMemory:
    """A successfully built and stored memory."""
    memory_id: str
    twin_id: str
    content: str
    embedding: List[float]
    metadata: Dict[str, Any]
    timestamp: str


class MemoryBuilder:
    """Builder for creating and storing semantic memories."""

    def normalize_text(self, content: str) -> str:
        """Normalize text content for processing."""
        # Strip whitespace
        content = content.strip()
        # Collapse multiple spaces
        content = re.sub(r'\s+', ' ', content)
        # Limit excessive newlines
        content = re.sub(r'\n{3,}', '\n\n', content)
        return content

    def extract_memory_summary(self, content: str) -> str:
        """Extract a lightweight summary for metadata."""
        if len(content) <= 300:
            return content
        return content[:297] + "..."

    async def build_memory(
        self,
        twin_id: str,
        content: str,
        source_type: str = "text",
        metadata: Optional[Dict[str, Any]] = None
    ) -> BuiltMemory:
        """Build and store a single memory."""
        # Validate input
        original_content = content
        content = self.normalize_text(content)
        if not content:
            raise ValueError("Memory content cannot be empty after normalization")

        if len(content) > 10000:
            logger.warning(f"Content length {len(content)} exceeds soft limit, truncating")
            content = content[:10000]

        # Generate embedding
        try:
            embedding_result = await llm_service.create_embedding(content)
            embedding = embedding_result.vector
        except Exception as e:
            logger.error(f"Failed to generate embedding for memory: {e}")
            raise RuntimeError(f"Embedding generation failed: {e}")

        # Create identifiers
        memory_id = str(uuid4())
        timestamp = datetime.now(timezone.utc).isoformat()

        # Build metadata
        full_metadata = {
            "twin_id": twin_id,
            "source_type": source_type,
            "timestamp": timestamp,
            "summary": self.extract_memory_summary(content)
        }
        if metadata:
            full_metadata.update(metadata)

        # Store in vector database
        try:
            stored_id = vector_store.upsert(
                memory_id=memory_id,
                twin_id=twin_id,
                content=content,
                embedding=embedding,
                metadata=full_metadata
            )
            logger.info(f"Built and stored memory {stored_id} for twin {twin_id}")
        except Exception as e:
            logger.error(f"Failed to store memory in vector DB: {e}")
            raise RuntimeError(f"Vector storage failed: {e}")

        return BuiltMemory(
            memory_id=stored_id,
            twin_id=twin_id,
            content=content,
            embedding=embedding,
            metadata=full_metadata,
            timestamp=timestamp
        )

    async def build_bulk_memories(
        self,
        twin_id: str,
        contents: List[str],
        source_type: str = "text"
    ) -> List[BuiltMemory]:
        """Build and store multiple memories, handling failures gracefully."""
        results = []
        for i, content in enumerate(contents):
            try:
                memory = await self.build_memory(
                    twin_id=twin_id,
                    content=content,
                    source_type=source_type
                )
                results.append(memory)
            except Exception as e:
                logger.warning(f"Failed to build memory {i} for twin {twin_id}: {e}")
                # Continue processing others

        logger.info(f"Built {len(results)}/{len(contents)} memories for twin {twin_id}")
        return results