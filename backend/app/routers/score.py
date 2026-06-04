"""
Score router — ATS resume scoring endpoint.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.resume import Resume
from app.middleware.auth import get_current_user
from app.services.resume_parser import parse_resume
from app.services.ats_scorer import score_resume
from app.schemas.score import ScoreResponse, ScoreBreakdown, SectionScore

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/score", tags=["ATS Scoring"])


@router.post("", response_model=ScoreResponse)
async def score_resume_endpoint(
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    job_description: str = Form(..., description="Job description text"),
    job_title: str = Form(None, description="Job title (optional)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Score a resume against a job description.
    
    Upload a PDF/DOCX resume and provide a job description to get:
    - Overall ATS score (0-100)
    - 5-category breakdown
    - Missing keywords
    - Actionable suggestions
    """
    # Validate file type
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file uploaded",
        )

    allowed_extensions = (".pdf", ".docx", ".doc", ".txt")
    if not file.filename.lower().endswith(allowed_extensions):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}",
        )

    # Read and parse file
    file_bytes = await file.read()
    if len(file_bytes) > 10 * 1024 * 1024:  # 10MB limit
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File too large. Maximum size is 10MB.",
        )

    resume_text = parse_resume(file_bytes, file.filename)
    if not resume_text or len(resume_text.strip()) < 50:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract sufficient text from the resume. Please try a different file.",
        )

    # Score the resume
    try:
        score_result = await score_resume(resume_text, job_description)
    except Exception as e:
        logger.error("Scoring failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI scoring service is temporarily unavailable. Please check your internet connection and try again.",
        )

    # Save to database
    resume_record = Resume(
        user_id=current_user.id,
        filename=file.filename,
        job_title=job_title,
        job_description=job_description,
        overall_score=score_result["overall_score"],
        score_breakdown=score_result["breakdown"],
        missing_keywords=score_result["missing_keywords"],
        suggestions=score_result["suggestions"],
        section_scores=score_result["section_scores"],
    )
    db.add(resume_record)
    await db.flush()
    await db.refresh(resume_record)

    # Build response
    return ScoreResponse(
        resume_id=resume_record.id,
        overall_score=score_result["overall_score"],
        breakdown=ScoreBreakdown(**score_result["breakdown"]),
        missing_keywords=score_result["missing_keywords"],
        suggestions=score_result["suggestions"],
        section_scores={
            k: SectionScore(**v) for k, v in score_result["section_scores"].items()
        },
    )

