"""
MemoryTwin Upload API

Handles ingestion of user memories through various input types.
"""

import json
import logging
import os
import shutil
from typing import Optional, List

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from pydantic import BaseModel
from uuid import uuid4

from app.memory.memory_builder import memory_builder

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["Upload"])


class TextMemoryRequest(BaseModel):
    """Request model for text memory upload."""
    twin_id: str
    content: str
    source_type: str = "text"
    metadata: Optional[str] = None


class UploadResponse(BaseModel):
    """Response model for upload operations."""
    success: bool
    memory_id: str
    twin_id: str
    message: str


@router.post("/text", response_model=UploadResponse)
async def upload_text_memory(request: TextMemoryRequest) -> UploadResponse:
    """Upload a text-based memory."""
    try:
        # Validate content
        content = request.content.strip()
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Content cannot be empty"
            )

        # Parse metadata safely
        metadata = None
        if request.metadata:
            try:
                metadata = json.loads(request.metadata)
            except json.JSONDecodeError:
                logger.warning("Invalid metadata JSON, ignoring")
                metadata = None

        # Build memory
        built_memory = await memory_builder.build_memory(
            twin_id=request.twin_id,
            content=content,
            source_type=request.source_type,
            metadata=metadata
        )

        logger.info(f"Uploaded text memory {built_memory.memory_id} for twin {request.twin_id}")

        return UploadResponse(
            success=True,
            memory_id=built_memory.memory_id,
            twin_id=request.twin_id,
            message="Memory uploaded successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload text memory: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process memory upload"
        )


@router.post("/bulk-text")
async def upload_bulk_text_memories(
    twin_id: str,
    contents: List[str],
    source_type: str = "text"
) -> dict:
    """Upload multiple text memories in bulk."""
    try:
        if not contents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Contents list cannot be empty"
            )

        # Build memories
        built_memories = await memory_builder.build_bulk_memories(
            twin_id=twin_id,
            contents=contents,
            source_type=source_type
        )

        logger.info(f"Uploaded {len(built_memories)} bulk memories for twin {twin_id}")

        return {
            "stored_count": len(built_memories),
            "total_requested": len(contents),
            "message": f"Successfully stored {len(built_memories)} memories"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload bulk memories: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process bulk upload"
        )


@router.post("/voice", response_model=UploadResponse)
async def upload_voice_memory(
    audio_file: UploadFile = File(...),
    twin_id: str = Form(...)
) -> UploadResponse:
    """Upload a voice memory (placeholder transcription)."""
    temp_path = None
    try:
        # Validate file
        if not audio_file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )

        # Save temporarily
        os.makedirs("./data/audio", exist_ok=True)
        file_id = str(uuid4())
        temp_path = f"./data/audio/{file_id}_{audio_file.filename}"

        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(audio_file.file, buffer)

        # Simulate transcription (placeholder)
        transcript = "VOICE_TRANSCRIPT_PLACEHOLDER"

        # Build memory
        built_memory = await memory_builder.build_memory(
            twin_id=twin_id,
            content=transcript,
            source_type="voice",
            metadata={"original_filename": audio_file.filename, "file_id": file_id}
        )

        logger.info(f"Uploaded voice memory {built_memory.memory_id} for twin {twin_id}")

        return UploadResponse(
            success=True,
            memory_id=built_memory.memory_id,
            twin_id=twin_id,
            message="Voice memory uploaded successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload voice memory: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process voice upload"
        )
    finally:
        # Cleanup temp file
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass


@router.get("/ping")
async def ping_upload():
    """Ping endpoint to check if upload route is active."""
    return {"message": "upload route active"}