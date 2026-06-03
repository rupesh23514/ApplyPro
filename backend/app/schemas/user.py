"""
User schemas â€” request/response models for authentication.
"""
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    """Registration request body."""
    email: str = Field(..., min_length=5, max_length=255, examples=["user@example.com"])
    full_name: str = Field(..., min_length=2, max_length=255, examples=["John Doe"])
    password: str = Field(..., min_length=8, max_length=128, examples=["strongpassword123"])


class UserLogin(BaseModel):
    """Login request body."""
    email: str = Field(..., examples=["user@example.com"])
    password: str = Field(..., examples=["strongpassword123"])


class UserResponse(BaseModel):
    """User data returned in responses."""
    id: int
    email: str
    full_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """JWT token response after login/register."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

