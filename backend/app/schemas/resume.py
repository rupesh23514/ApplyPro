"""
Resume schemas â€” request/response models for resume operations.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any


class ResumeCreate(BaseModel):
    """Resume upload metadata."""
    job_title: Optional[str] = Field(None, max_length=255)
    job_description: str = Field(..., min_length=10)


class ResumeResponse(BaseModel):
    """Single resume with all associated data."""
    id: int
    filename: str
    job_title: Optional[str]
    job_description: str
    overall_score: Optional[float]
    score_breakdown: Optional[Dict[str, Any]]
    missing_keywords: Optional[List[str]]
    suggestions: Optional[List[str]]
    section_scores: Optional[Dict[str, Any]]
    rewrite_data: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ResumeListResponse(BaseModel):
    """Paginated list of resumes for dashboard."""
    resumes: List[ResumeResponse]
    total: int
    page: int
    per_page: int

