"""
MemoryTwin Twin API

CRUD operations for Memory Twins.
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.twin import Twin
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/twin", tags=["Twin"])


class TwinCreateRequest(BaseModel):
    """Request model for creating a twin."""
    owner_id: str
    name: str
    biography: Optional[str] = None
    tone: Optional[str] = None
    speech_style: Optional[str] = None
    values: Optional[List[str]] = None
    traits: Optional[List[str]] = None


class TwinUpdateRequest(BaseModel):
    """Request model for updating a twin."""
    name: Optional[str] = None
    biography: Optional[str] = None
    tone: Optional[str] = None
    speech_style: Optional[str] = None
    values: Optional[List[str]] = None
    traits: Optional[List[str]] = None
    boundaries: Optional[List[str]] = None


class TwinResponse(BaseModel):
    """Response model for twin data."""
    id: str
    name: str
    biography: str
    tone: str
    speech_style: str
    values: List[str]
    traits: List[str]
    is_active: bool


def _generate_slug(name: str) -> str:
    """Generate a URL-safe slug from name."""
    return name.lower().replace(" ", "-").replace("_", "-")


@router.post("/create", response_model=TwinResponse)
async def create_twin(request: TwinCreateRequest, db: Session = Depends(get_db)):
    """Create a new Memory Twin."""
    try:
        # Validate owner exists
        owner = db.query(User).filter(User.id == request.owner_id).first()
        if not owner:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Owner not found"
            )

        # Generate slug
        slug = _generate_slug(request.name)

        # Create twin with defaults
        db_twin = Twin(
            owner_id=request.owner_id,
            name=request.name,
            slug=slug,
            biography=request.biography or "A Memory Twin preserving cherished experiences.",
            tone=request.tone or "warm and reflective",
            speech_style=request.speech_style or "conversational",
            values=request.values or [],
            traits=request.traits or [],
            boundaries=[]
        )

        db.add(db_twin)
        db.commit()
        db.refresh(db_twin)

        logger.info(f"Twin created: {db_twin.id} for owner {request.owner_id}")

        return TwinResponse(
            id=db_twin.id,
            name=db_twin.name,
            biography=db_twin.biography,
            tone=db_twin.tone,
            speech_style=db_twin.speech_style,
            values=db_twin.values,
            traits=db_twin.traits,
            is_active=db_twin.is_active
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create twin: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create twin"
        )


@router.get("/list/{owner_id}", response_model=List[TwinResponse])
async def list_twins(owner_id: str, db: Session = Depends(get_db)):
    """List all active twins for an owner."""
    try:
        twins = db.query(Twin).filter(
            Twin.owner_id == owner_id,
            Twin.is_active == True
        ).all()

        return [
            TwinResponse(
                id=twin.id,
                name=twin.name,
                biography=twin.biography,
                tone=twin.tone,
                speech_style=twin.speech_style,
                values=twin.values,
                traits=twin.traits,
                is_active=twin.is_active
            )
            for twin in twins
        ]

    except Exception as e:
        logger.error(f"Failed to list twins for owner {owner_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve twins"
        )


@router.get("/{twin_id}", response_model=TwinResponse)
async def get_twin(twin_id: str, db: Session = Depends(get_db)):
    """Get a specific twin by ID."""
    try:
        twin = db.query(Twin).filter(Twin.id == twin_id).first()
        if not twin:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Twin not found"
            )

        return TwinResponse(
            id=twin.id,
            name=twin.name,
            biography=twin.biography,
            tone=twin.tone,
            speech_style=twin.speech_style,
            values=twin.values,
            traits=twin.traits,
            is_active=twin.is_active
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get twin {twin_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve twin"
        )


@router.put("/{twin_id}", response_model=TwinResponse)
async def update_twin(twin_id: str, request: TwinUpdateRequest, db: Session = Depends(get_db)):
    """Update a twin's properties."""
    try:
        twin = db.query(Twin).filter(Twin.id == twin_id).first()
        if not twin:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Twin not found"
            )

        # Update provided fields
        update_fields = request.model_dump(exclude_unset=True)
        for field, value in update_fields.items():
            setattr(twin, field, value)

        db.commit()
        db.refresh(twin)

        logger.info(f"Twin updated: {twin_id}")

        return TwinResponse(
            id=twin.id,
            name=twin.name,
            biography=twin.biography,
            tone=twin.tone,
            speech_style=twin.speech_style,
            values=twin.values,
            traits=twin.traits,
            is_active=twin.is_active
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update twin {twin_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update twin"
        )


@router.delete("/{twin_id}")
async def delete_twin(twin_id: str, db: Session = Depends(get_db)):
    """Soft delete a twin by deactivating it."""
    try:
        twin = db.query(Twin).filter(Twin.id == twin_id).first()
        if not twin:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Twin not found"
            )

        twin.is_active = False
        db.commit()

        logger.info(f"Twin deactivated: {twin_id}")

        return {"message": "Twin deactivated successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete twin {twin_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete twin"
        )