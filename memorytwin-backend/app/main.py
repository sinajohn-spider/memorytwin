"""
MemoryTwin API - Main Entry Point

This module initializes the FastAPI application for MemoryTwin,
an AI system for preserving and interacting with human memory.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.memory import router as memory_router
from app.api.upload import router as upload_router
from app.api.twin import router as twin_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown events."""
    # Startup
    logger.info("MemoryTwin API is starting up...")
    # TODO: Optionally preload AI clients here in the future

    yield

    # Shutdown
    logger.info("MemoryTwin API is shutting down gracefully...")


# Create FastAPI application
app = FastAPI(
    title="MemoryTwin API",
    description="AI system for preserving and interacting with human memory",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers with prefixes
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(chat_router, prefix="/api/chat", tags=["Chat"])
app.include_router(memory_router, prefix="/api/memory", tags=["Memory"])
app.include_router(upload_router, prefix="/api/upload", tags=["Upload"])
app.include_router(twin_router, prefix="/api/twin", tags=["Twin"])


@app.get("/")
async def root():
    """Root endpoint returning API information."""
    return {
        "message": "MemoryTwin backend is alive",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
    return {"ready": True}

