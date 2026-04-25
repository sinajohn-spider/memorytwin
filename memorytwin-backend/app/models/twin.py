"""
MemoryTwin Twin Model

SQLAlchemy ORM model for AI Memory Twins.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, JSON, String, func
from sqlalchemy.orm import relationship

from app.db.session import Base


class Twin(Base):
    """Twin database model representing an AI Memory Twin."""

    __tablename__ = "twins"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    owner_id = Column(String, ForeignKey("users.id"), index=True, nullable=False)
    name = Column(String, nullable=False)
    slug = Column(String, index=True, nullable=False)  # Unique per owner (enforced in application logic)
    biography = Column(String, nullable=False)
    tone = Column(String, nullable=False)
    speech_style = Column(String, nullable=False)
    values = Column(JSON, default=list, nullable=False)
    traits = Column(JSON, default=list, nullable=False)
    boundaries = Column(JSON, default=list, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    owner = relationship("User", back_populates="twins")
    memories = relationship("Memory", back_populates="twin", cascade="all, delete")

    def __repr__(self) -> str:
        """String representation of the twin."""
        return f"Twin(id={self.id}, name={self.name})"

    def to_dict(self) -> Dict[str, Any]:
        """Convert twin to dictionary for frontend use."""
        return {
            "id": self.id,
            "name": self.name,
            "biography": self.biography,
            "tone": self.tone,
            "speech_style": self.speech_style,
            "values": self.values or [],
            "traits": self.traits or [],
            "boundaries": self.boundaries or [],
        }


# Index for slug uniqueness per owner (application-enforced)
Index("ix_twins_owner_slug", Twin.owner_id, Twin.slug, unique=True)