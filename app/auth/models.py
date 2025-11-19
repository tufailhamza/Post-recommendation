from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class Token(BaseModel):
    """Token response model"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    """Token data model"""
    user_id: Optional[str] = None


class UserInDB(BaseModel):
    """User in database model"""
    user_id: str
    email: EmailStr
    username: str
    user_type: str
    is_active: bool
    hashed_password: str


class UserLogin(BaseModel):
    """User login request model"""
    email: EmailStr
    password: str


class UserRegister(BaseModel):
    """User registration request model"""
    email: EmailStr
    username: str
    password: str
    user_type: str  # caretaker or clinician
    preferences: Optional[list] = []
    state: Optional[str] = None

