from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from typing import List, Dict
import json
import asyncio
from app.database.base import get_db
from app.database.repositories import ClinicianRepository, PostRepository
from app.services.clinician_service import ClinicianRecommendationService
from app.services.post_service import PostRecommendationService
from app.models.schemas import ClinicianRecommendationRequest, PostRecommendationRequest, User, UserType

router = APIRouter()


class ConnectionManager:
    """Manage WebSocket connections"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.user_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str = None):
        """Accept new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        if user_id:
            self.user_connections[user_id] = websocket
    
    def disconnect(self, websocket: WebSocket, user_id: str = None):
        """Remove WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if user_id and user_id in self.user_connections:
            del self.user_connections[user_id]
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to specific connection"""
        await websocket.send_json(message)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connections"""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


@router.websocket("/ws/recommendations/{user_id}")
async def websocket_recommendations(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for real-time recommendations"""
    await manager.connect(websocket, user_id)
    
    try:
        while True:
            # Wait for client request
            data = await websocket.receive_json()
            
            recommendation_type = data.get("type")  # "clinician" or "post"
            query = data.get("query", "")
            
            if recommendation_type == "clinician":
                # Get clinician recommendations
                db = next(get_db())
                clinician_repo = ClinicianRepository(db)
                service = ClinicianRecommendationService()
                
                clinicians = clinician_repo.get_all(is_active=True)
                request = ClinicianRecommendationRequest(query=query, limit=10)
                recommendations = await service.get_recommendations(request, clinicians)
                
                await manager.send_personal_message({
                    "type": "clinician_recommendations",
                    "data": recommendations.dict()
                }, websocket)
            
            elif recommendation_type == "post":
                # Get post recommendations
                db = next(get_db())
                post_repo = PostRepository(db)
                service = PostRecommendationService()
                
                # Get user from database
                from app.database.repositories import UserRepository
                user_repo = UserRepository(db)
                import uuid
                user_db = user_repo.get_by_id(uuid.UUID(user_id))
                
                if user_db:
                    posts = post_repo.get_all(is_published=True)
                    request = PostRecommendationRequest(
                        user=User(
                            user_id=str(user_db.user_id),
                            type=UserType(user_db.user_type),
                            preferences=user_db.preferences or [],
                            state=user_db.state
                        ),
                        limit=20
                    )
                    recommendations = await service.get_recommendations(request, posts)
                    
                    await manager.send_personal_message({
                        "type": "post_recommendations",
                        "data": recommendations.dict()
                    }, websocket)
            
            # Small delay to prevent spam
            await asyncio.sleep(0.1)
    
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)


@router.websocket("/ws/notifications")
async def websocket_notifications(websocket: WebSocket):
    """WebSocket endpoint for notifications"""
    await manager.connect(websocket)
    
    try:
        while True:
            # Keep connection alive and send notifications
            await asyncio.sleep(30)
            await manager.send_personal_message({
                "type": "ping",
                "timestamp": asyncio.get_event_loop().time()
            }, websocket)
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)

