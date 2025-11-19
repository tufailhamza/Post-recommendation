import time
from typing import List
from app.models.schemas import (
    ClinicianProfile,
    ClinicianRecommendationRequest,
    ClinicianRecommendationResponse,
    RankedClinician
)
from app.utils.scoring import get_scoring_service
from app.utils.embeddings import get_embedding_service


class ClinicianRecommendationService:
    """Service for generating clinician recommendations"""
    
    def __init__(self):
        self.scoring_service = get_scoring_service()
        self.embedding_service = get_embedding_service()
    
    async def get_recommendations(
        self,
        request: ClinicianRecommendationRequest,
        clinicians: List[ClinicianProfile]
    ) -> ClinicianRecommendationResponse:
        """
        Get ranked clinician recommendations based on query
        
        Args:
            request: Recommendation request with query
            clinicians: List of all available clinicians
            
        Returns:
            Ranked list of clinicians with scores
        """
        start_time = time.time()
        
        # Pre-compute query embedding once
        query_embedding = await self.embedding_service.get_embedding(request.query)
        
        # Calculate scores for all clinicians
        ranked_clinicians = []
        for clinician in clinicians:
            score_components = await self.scoring_service.calculate_clinician_score(
                clinician=clinician,
                user_query=request.query,
                query_embedding=query_embedding
            )
            
            ranked_clinician = RankedClinician(
                clinician=clinician,
                **score_components
            )
            ranked_clinicians.append(ranked_clinician)
        
        # Sort by score (descending)
        ranked_clinicians.sort(key=lambda x: x.score, reverse=True)
        
        # Apply limit
        recommendations = ranked_clinicians[:request.limit]
        
        processing_time = (time.time() - start_time) * 1000  # Convert to ms
        
        return ClinicianRecommendationResponse(
            query=request.query,
            recommendations=recommendations,
            total_clinicians=len(clinicians),
            processing_time_ms=processing_time
        )

