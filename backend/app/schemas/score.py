"""
Score schemas â€” structured ATS scoring results.
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Optional


class ScoreBreakdown(BaseModel):
    """5-category ATS score breakdown."""
    keyword_match: float = Field(..., ge=0, le=100, description="JD keywords found in resume")
    skills_gap: float = Field(..., ge=0, le=100, description="Skills coverage score")
    experience_relevance: float = Field(..., ge=0, le=100, description="Experience match to JD")
    formatting_score: float = Field(..., ge=0, le=100, description="ATS-friendly formatting")
    impact_language: float = Field(..., ge=0, le=100, description="Action verbs & quantified results")


class SectionScore(BaseModel):
    """Per-section score with feedback."""
    score: float = Field(..., ge=0, le=100)
    feedback: str


class ScoreRequest(BaseModel):
    """ATS scoring request â€” JD text (file uploaded separately)."""
    job_title: Optional[str] = None
    job_description: str = Field(..., min_length=10)


class ScoreResponse(BaseModel):
    """Full ATS scoring result."""
    resume_id: int
    overall_score: float = Field(..., ge=0, le=100)
    breakdown: ScoreBreakdown
    missing_keywords: List[str]
    suggestions: List[str]
    section_scores: Dict[str, SectionScore]


class JobMatchItem(BaseModel):
    """Single job match result for ranking feature."""
    job_title: str
    job_description_preview: str
    match_score: float = Field(..., ge=0, le=100)


class JobMatchResponse(BaseModel):
    """Multi-JD match ranking response."""
    resume_id: int
    matches: List[JobMatchItem]

