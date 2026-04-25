"""
MemoryTwin Vector Store

Persistent vector storage for semantic memory retrieval using ChromaDB.
"""

import logging
import os
import uuid
from dataclasses import dataclass
from typing import Optional, List, Dict, Any

from app.core.config import settings

logger = logging.getLogger(__name__)

# Optional ChromaDB imports
try:
    import chromadb
    from chromadb import PersistentClient
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB not available. Vector store will be unavailable.")


@dataclass
class VectorRecord:
    """A vector record from the store."""
    memory_id: str
    twin_id: str
    content: str
    metadata: Dict[str, Any]
    score: Optional[float] = None


class VectorStore:
    """Vector storage abstraction for memory retrieval."""

    def __init__(self):
        self._client: Optional[PersistentClient] = None
        self._collection = None

        if not CHROMADB_AVAILABLE:
            logger.error("ChromaDB not installed. Vector store unavailable.")
            return

        try:
            os.makedirs(settings.CHROMA_PATH, exist_ok=True)
            self._client = PersistentClient(path=settings.CHROMA_PATH)
            self._collection = self._client.get_or_create_collection(
                name="memorytwin_memories",
                metadata={"description": "MemoryTwin semantic memory storage"}
            )
            logger.info(f"Vector store initialized with ChromaDB at {settings.CHROMA_PATH}")
        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            self._client = None
            self._collection = None

    @property
    def available(self) -> bool:
        """Check if the vector store is available."""
        return self._collection is not None

    def upsert(
        self,
        memory_id: Optional[str],
        twin_id: str,
        content: str,
        embedding: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Upsert a memory vector."""
        if not self.available:
            raise RuntimeError("Vector store not available")

        if not memory_id:
            memory_id = str(uuid.uuid4())

        # Prepare metadata
        full_metadata = {"twin_id": twin_id, "content": content}
        if metadata:
            # Sanitize metadata size (limit to reasonable size)
            sanitized = {}
            for k, v in metadata.items():
                if isinstance(v, (str, int, float, bool)):
                    sanitized[k] = v
                elif isinstance(v, (list, dict)):
                    sanitized[k] = str(v)[:500]  # Truncate large values
            full_metadata.update(sanitized)

        try:
            self._collection.upsert(
                ids=[memory_id],
                embeddings=[embedding],
                documents=[content],
                metadatas=[full_metadata]
            )
            logger.info(f"Upserted memory {memory_id} for twin {twin_id}")
            return memory_id
        except Exception as e:
            logger.error(f"Failed to upsert memory {memory_id}: {e}")
            raise RuntimeError(f"Upsert failed: {e}")

    def query(
        self,
        embedding: List[float],
        twin_id: str,
        top_k: int = 5
    ) -> List[VectorRecord]:
        """Query similar vectors."""
        if not self.available:
            raise RuntimeError("Vector store not available")

        try:
            results = self._collection.query(
                query_embeddings=[embedding],
                n_results=top_k,
                where={"twin_id": twin_id}
            )

            records = []
            ids = results.get("ids", [[]])[0]
            documents = results.get("documents", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]

            for i, memory_id in enumerate(ids):
                metadata = metadatas[i] if i < len(metadatas) else {}
                score = 1.0 - distances[i] if i < len(distances) else None  # Convert distance to similarity
                records.append(VectorRecord(
                    memory_id=memory_id,
                    twin_id=twin_id,
                    content=documents[i] if i < len(documents) else "",
                    metadata=metadata,
                    score=score
                ))

            logger.info(f"Queried {len(records)} memories for twin {twin_id}")
            return records
        except Exception as e:
            logger.error(f"Failed to query vectors for twin {twin_id}: {e}")
            raise RuntimeError(f"Query failed: {e}")

    def delete(self, memory_id: str) -> bool:
        """Delete a memory by ID."""
        if not self.available:
            raise RuntimeError("Vector store not available")

        try:
            self._collection.delete(ids=[memory_id])
            logger.info(f"Deleted memory {memory_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete memory {memory_id}: {e}")
            return False

    def delete_by_twin(self, twin_id: str) -> int:
        """Delete all memories for a twin."""
        if not self.available:
            raise RuntimeError("Vector store not available")

        try:
            self._collection.delete(where={"twin_id": twin_id})
            # Note: ChromaDB doesn't return count for delete, so estimate
            logger.info(f"Deleted memories for twin {twin_id}")
            return 0  # Placeholder, as ChromaDB doesn't provide count
        except Exception as e:
            logger.error(f"Failed to delete memories for twin {twin_id}: {e}")
            return 0

    def count(self, twin_id: Optional[str] = None) -> int:
        """Count memories, optionally filtered by twin."""
        if not self.available:
            return 0

        try:
            if twin_id:
                # ChromaDB doesn't support count with where directly, so query
                results = self._collection.get(where={"twin_id": twin_id})
                return len(results.get("ids", []))
            else:
                return self._collection.count()
        except Exception as e:
            logger.error(f"Failed to count memories: {e}")
            return 0

    def reset_collection(self) -> bool:
        """Reset the entire collection (admin helper)."""
        if not self.available:
            raise RuntimeError("Vector store not available")

        try:
            self._collection.delete()  # Delete all
            logger.warning("Reset entire memory collection")
            return True
        except Exception as e:
            logger.error(f"Failed to reset collection: {e}")
            return False


# Singleton instance
vector_store = VectorStore()