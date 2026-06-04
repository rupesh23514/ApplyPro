"""
Rewrite router â€” Resume rewriting endpoint.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import User
from app.models.resume import Resume
from app.middleware.auth import get_current_user
from app.services.resume_parser import parse_resume
from app.services.resume_rewriter import rewrite_resume
from app.services.ats_scorer import score_resume

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rewrite", tags=["Resume Rewriter"])


@router.post("")
async def rewrite_resume_endpoint(
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    job_description: str = Form(..., description="Job description text"),
    job_title: str = Form(None, description="Job title (optional)"),
    resume_id: int = Form(None, description="Existing resume ID to rewrite (optional)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Rewrite a resume optimized for a specific job description.
    
    Returns before/after diff for each section.
    Optionally uses existing ATS score results for better rewriting.
    """
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")

    allowed = (".pdf", ".docx", ".doc", ".txt")
    if not file.filename.lower().endswith(allowed):
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {', '.join(allowed)}")

    file_bytes = await file.read()
    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Max 10MB.")

    resume_text = parse_resume(file_bytes, file.filename)
    if not resume_text or len(resume_text.strip()) < 50:
        raise HTTPException(status_code=422, detail="Could not extract text from resume.")

    # Get existing score result if available
    score_result = None
    if resume_id:
        result = await db.execute(
            select(Resume).where(
                Resume.id == resume_id,
                Resume.user_id == current_user.id,
            )
        )
        existing = result.scalar_one_or_none()
        if existing and existing.score_breakdown:
            score_result = {
                "missing_keywords": existing.missing_keywords or [],
                "breakdown": existing.score_breakdown,
            }

    # If no existing score, do a quick score first
    if not score_result:
        try:
            score_result = await score_resume(resume_text, job_description)
        except Exception as e:
            logger.error("Scoring failed: %s", e)
            raise HTTPException(
                status_code=503,
                detail="AI service is temporarily unavailable. Please check your internet connection and try again.",
            )

    # Rewrite the resume
    try:
        rewrite_data = await rewrite_resume(resume_text, job_description, score_result)
    except Exception as e:
        logger.error("Rewrite failed: %s", e)
        raise HTTPException(
            status_code=503,
            detail="AI rewrite service is temporarily unavailable. Please check your internet connection and try again.",
        )

    # Save or update database record
    if resume_id:
        result = await db.execute(
            select(Resume).where(
                Resume.id == resume_id,
                Resume.user_id == current_user.id,
            )
        )
        resume_record = result.scalar_one_or_none()
        if resume_record:
            resume_record.rewrite_data = rewrite_data
        else:
            resume_record = Resume(
                user_id=current_user.id,
                filename=file.filename,
                job_title=job_title,
                job_description=job_description,
                rewrite_data=rewrite_data,
                overall_score=score_result.get("overall_score"),
                score_breakdown=score_result.get("breakdown"),
                missing_keywords=score_result.get("missing_keywords"),
                suggestions=score_result.get("suggestions"),
            )
            db.add(resume_record)
    else:
        resume_record = Resume(
            user_id=current_user.id,
            filename=file.filename,
            job_title=job_title,
            job_description=job_description,
            rewrite_data=rewrite_data,
            overall_score=score_result.get("overall_score"),
            score_breakdown=score_result.get("breakdown"),
            missing_keywords=score_result.get("missing_keywords"),
            suggestions=score_result.get("suggestions"),
        )
        db.add(resume_record)

    await db.flush()
    await db.refresh(resume_record)

    return {
        "resume_id": resume_record.id,
        "rewrite_data": rewrite_data,
        "changes_made": rewrite_data.get("changes_made", []),
        "score_used": {
            "overall_score": score_result.get("overall_score"),
            "missing_keywords": score_result.get("missing_keywords", []),
        },
    }

