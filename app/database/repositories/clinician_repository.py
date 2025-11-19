from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from app.database.models import Clinician
from datetime import datetime, timedelta
import uuid


class ClinicianRepository:
    """Repository for clinician database operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, clinician_data: dict) -> Clinician:
        """Create a new clinician"""
        clinician = Clinician(**clinician_data)
        self.db.add(clinician)
        self.db.commit()
        self.db.refresh(clinician)
        return clinician
    
    def get_by_id(self, clinician_id: uuid.UUID) -> Optional[Clinician]:
        """Get clinician by ID"""
        return self.db.query(Clinician).filter(Clinician.clinician_id == clinician_id).first()
    
    def get_by_user_id(self, user_id: uuid.UUID) -> Optional[Clinician]:
        """Get clinician by user ID"""
        return self.db.query(Clinician).filter(Clinician.user_id == user_id).first()
    
    def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        expertise_filter: Optional[List[str]] = None,
        min_rating: Optional[float] = None
    ) -> List[Clinician]:
        """Get all clinicians with filters"""
        query = self.db.query(Clinician)
        
        if is_active is not None:
            query = query.filter(Clinician.is_active == is_active)
        
        if expertise_filter:
            query = query.filter(
                Clinician.areas_of_expertise.overlap(expertise_filter)
            )
        
        if min_rating is not None:
            query = query.filter(Clinician.rating >= min_rating)
        
        return query.offset(skip).limit(limit).all()
    
    def get_active_recent(self, days: int = 30) -> List[Clinician]:
        """Get clinicians who logged in recently"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        return self.db.query(Clinician).filter(
            and_(
                Clinician.is_active == True,
                Clinician.last_login_timestamp >= cutoff_date
            )
        ).all()
    
    def search_by_expertise(self, expertise_keywords: List[str]) -> List[Clinician]:
        """Search clinicians by expertise keywords"""
        conditions = []
        for keyword in expertise_keywords:
            conditions.append(
                func.array_to_string(Clinician.areas_of_expertise, ' ').ilike(f'%{keyword}%')
            )
        
        return self.db.query(Clinician).filter(
            and_(
                Clinician.is_active == True,
                or_(*conditions)
            )
        ).all()
    
    def update(self, clinician_id: uuid.UUID, update_data: dict) -> Optional[Clinician]:
        """Update clinician"""
        clinician = self.get_by_id(clinician_id)
        if clinician:
            for key, value in update_data.items():
                setattr(clinician, key, value)
            clinician.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(clinician)
        return clinician
    
    def delete(self, clinician_id: uuid.UUID) -> bool:
        """Delete clinician"""
        clinician = self.get_by_id(clinician_id)
        if clinician:
            self.db.delete(clinician)
            self.db.commit()
            return True
        return False
    
    def increment_recommendations(self, clinician_id: uuid.UUID) -> None:
        """Increment recommendation count"""
        clinician = self.get_by_id(clinician_id)
        if clinician:
            clinician.total_recommendations += 1
            self.db.commit()
    
    def increment_clicks(self, clinician_id: uuid.UUID) -> None:
        """Increment click count"""
        clinician = self.get_by_id(clinician_id)
        if clinician:
            clinician.total_clicks += 1
            self.db.commit()
    
    def update_rating(self, clinician_id: uuid.UUID, new_rating: float) -> None:
        """Update clinician rating"""
        clinician = self.get_by_id(clinician_id)
        if clinician:
            # Simple moving average
            if clinician.rating == 0:
                clinician.rating = new_rating
            else:
                clinician.rating = (clinician.rating * 0.9) + (new_rating * 0.1)
            self.db.commit()

