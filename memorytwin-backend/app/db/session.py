"""
MemoryTwin Database Session Management

SQLAlchemy session and engine configuration for PostgreSQL.
"""

import logging
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

# Validate database URL
if not settings.DATABASE_URL:
    raise RuntimeError("DATABASE_URL not configured in settings")

# Create SQLAlchemy engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG,
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Declarative base for ORM models
Base = DeclarativeBase()


def get_db() -> Generator[Session, None, None]:
    """Dependency for FastAPI to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables (development/testing only)."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized")


# Log successful connection
try:
    with engine.connect() as conn:
        logger.info("Database connection established successfully")
except Exception as e:
    logger.error(f"Failed to connect to database: {e}")
    raise