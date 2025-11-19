from fastapi import APIRouter, HTTPException, Depends
from typing import List
from app.models.schemas import (
    ClinicianProfile,
    ClinicianRecommendationRequest,
    ClinicianRecommendationResponse
)
from app.services.clinician_service import ClinicianRecommendationService

router = APIRouter(prefix="/api/v1/clinicians", tags=["Clinician Recommendations"])


# In-memory storage (replace with database in production)
_clinicians_db: List[ClinicianProfile] = []


def get_clinician_service() -> ClinicianRecommendationService:
    """Dependency injection for clinician service"""
    return ClinicianRecommendationService()


@router.post("/recommendations", response_model=ClinicianRecommendationResponse)
async def get_clinician_recommendations(
    request: ClinicianRecommendationRequest,
    service: ClinicianRecommendationService = Depends(get_clinician_service)
):
    """
    Get ranked clinician recommendations based on a parent/caretaker query.
    
    Uses OpenAI embeddings for semantic matching of:
    - Clinician expertise areas
    - Post tags from clinician's content
    
    Also considers:
    - Login recency
    - Average response time
    """
    if not _clinicians_db:
        raise HTTPException(
            status_code=404,
            detail="No clinicians available. Please add clinicians first."
        )
    
    return await service.get_recommendations(request, _clinicians_db)


@router.post("/", response_model=ClinicianProfile)
async def create_clinician(clinician: ClinicianProfile):
    """Add a new clinician to the system"""
    _clinicians_db.append(clinician)
    return clinician


@router.get("/", response_model=List[ClinicianProfile])
async def list_clinicians():
    """List all clinicians"""
    return _clinicians_db


@router.get("/{clinician_id}", response_model=ClinicianProfile)
async def get_clinician(clinician_id: str):
    """Get a specific clinician by ID"""
    for clinician in _clinicians_db:
        if clinician.clinician_id == clinician_id:
            return clinician
    raise HTTPException(status_code=404, detail="Clinician not found")


@router.delete("/{clinician_id}")
async def delete_clinician(clinician_id: str):
    """Delete a clinician"""
    global _clinicians_db
    _clinicians_db = [c for c in _clinicians_db if c.clinician_id != clinician_id]
    return {"message": "Clinician deleted"}

