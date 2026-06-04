"""
Report router — PDF report generation and resume history.
"""
import re
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response, HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.database import get_db
from app.models.user import User
from app.models.resume import Resume
from app.middleware.auth import get_current_user
from app.services.pdf_generator import generate_resume_pdf, generate_resume_html
from app.services.s3_service import upload_pdf, get_download_url
from app.schemas.resume import ResumeResponse, ResumeListResponse
import io
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/report", tags=["Reports"])


def _sanitize_filename(filename: str) -> str:
    """Sanitize filename for Content-Disposition header."""
    # Remove any path separators and non-ASCII chars
    safe = re.sub(r'[^\w\s\-.]', '', filename)
    safe = safe.strip()
    return safe or "resume"


@router.get("/", response_model=ResumeListResponse)
async def list_resumes(
    page: int = 1,
    per_page: int = 10,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get paginated list of all user's resume scoring history."""
    # Count total
    from sqlalchemy import func
    count_result = await db.execute(
        select(func.count(Resume.id)).where(Resume.user_id == current_user.id)
    )
    total = count_result.scalar()

    # Fetch page
    offset = (page - 1) * per_page
    result = await db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(desc(Resume.created_at))
        .offset(offset)
        .limit(per_page)
    )
    resumes = result.scalars().all()

    return ResumeListResponse(
        resumes=[ResumeResponse.model_validate(r) for r in resumes],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{resume_id}")
async def get_report(
    resume_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a resume report with score and rewrite data."""
    result = await db.execute(
        select(Resume).where(
            Resume.id == resume_id,
            Resume.user_id == current_user.id,
        )
    )
    resume = result.scalar_one_or_none()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    return ResumeResponse.model_validate(resume)


@router.get("/{resume_id}/preview")
async def preview_report_html(
    resume_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Preview the rendered resume HTML in the browser.
    Useful for debugging PDF layout issues.
    """
    result = await db.execute(
        select(Resume).where(
            Resume.id == resume_id,
            Resume.user_id == current_user.id,
        )
    )
    resume = result.scalar_one_or_none()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    if not resume.rewrite_data:
        raise HTTPException(
            status_code=400,
            detail="No rewrite data available. Run /rewrite first.",
        )

    try:
        html_content = generate_resume_html(resume.rewrite_data)
    except Exception as e:
        logger.error("HTML preview generation failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate HTML preview.",
        )

    return HTMLResponse(content=html_content)


@router.get("/{resume_id}/pdf")
async def download_report_pdf(
    resume_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and download a PDF of the rewritten resume."""
    result = await db.execute(
        select(Resume).where(
            Resume.id == resume_id,
            Resume.user_id == current_user.id,
        )
    )
    resume = result.scalar_one_or_none()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    if not resume.rewrite_data:
        raise HTTPException(
            status_code=400,
            detail="No rewrite data available. Run /rewrite first.",
        )

    # Generate PDF
    try:
        pdf_bytes = generate_resume_pdf(resume.rewrite_data)
    except Exception as e:
        logger.error("PDF generation failed for resume %d: %s", resume_id, e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate PDF. Please try again.",
        )

    # Upload to S3 (or local)
    try:
        s3_key = await upload_pdf(pdf_bytes, f"{resume.filename}_optimized.pdf")
        resume.rewritten_s3_key = s3_key
        await db.flush()
    except Exception as e:
        logger.warning("S3 upload failed (PDF still returned): %s", e)

    # Sanitize filename for Content-Disposition header
    safe_filename = _sanitize_filename(resume.filename)

    # Return PDF as download with proper headers
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_filename}_optimized.pdf"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )
