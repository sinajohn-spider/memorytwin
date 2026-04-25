"""
MemoryTwin Chat API

This module defines the chat endpoints for interacting with Memory Twins.
"""

import logging
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, List

from app.services.chat_service import chat_with_twin

logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    """Request model for chat interactions."""
    message: str = Field(..., min_length=1, max_length=4000, description="User message")
    twin_id: str = Field(default="elias-mwangi", description="ID of the memory twin")
    session_id: Optional[str] = Field(default=None, description="Chat session ID")
    user_id: Optional[str] = Field(default=None, description="User ID")
    include_sources: bool = Field(default=False, description="Include source references")


class ChatResponse(BaseModel):
    """Response model for chat interactions."""
    reply: str = Field(..., description="AI response")
    twin_id: str = Field(..., description="ID of the memory twin")
    session_id: str = Field(..., description="Chat session ID")
    success: bool = Field(default=True, description="Success status")
    sources: List[str] = Field(default_factory=list, description="Source references")
    tokens_used: Optional[int] = Field(default=None, description="Tokens used in response")


router = APIRouter(
    prefix="",
    tags=["Chat"]
)


@router.post("/", response_model=ChatResponse)
async def chat_with_memory_twin(request: ChatRequest) -> ChatResponse:
    """Send a message to a Memory Twin and receive a response."""
    try:
        # Validate and prepare inputs
        message = request.message.strip()
        if not message:
            raise ValueError("Message cannot be empty after trimming whitespace")

        session_id = request.session_id or str(uuid4())

        # Call service layer
        result = await chat_with_twin(
            message=message,
            twin_id=request.twin_id,
            session_id=session_id,
            user_id=request.user_id,
            include_sources=request.include_sources
        )

        return ChatResponse(
            reply=result.get("reply", ""),
            twin_id=request.twin_id,
            session_id=session_id,
            sources=result.get("sources", []),
            tokens_used=result.get("tokens_used")
        )

    except ValueError as e:
        logger.warning(f"Validation error in chat: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RuntimeError as e:
        logger.error(f"Service runtime error in chat: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Service temporarily unavailable")
    except Exception as e:
        logger.error(f"Unexpected error in chat: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/ping")
async def ping_chat():
    """Ping endpoint to check if chat route is active."""
    return {"message": "chat route active"}