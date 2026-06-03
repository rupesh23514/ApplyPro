"""
Report router â€” PDF report generation and resume history.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.database import get_db
from app.models.user import User
from app.models.resume import Resume
from app.middleware.auth import get_current_user
from app.services.pdf_generator import generate_resume_pdf
from app.services.s3_service import upload_pdf, get_download_url
from app.schemas.resume import ResumeResponse, ResumeListResponse
import io

router = APIRouter(prefix="/report", tags=["Reports"])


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
        print(f"[ERROR] PDF generation failed: {e}")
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
        print(f"[WARN] S3 upload failed (PDF still returned): {e}")

    # Return PDF as download
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{resume.filename}_optimized.pdf"',
        },
    )

