"""
Resume model â€” stores uploaded resumes, ATS scores, and rewrite results.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON, func
from sqlalchemy.orm import relationship
from app.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # File info
    filename = Column(String(255), nullable=False)
    s3_key = Column(String(500), nullable=True)  # S3 object key for uploaded PDF
    
    # Job description
    job_title = Column(String(255), nullable=True)
    job_description = Column(Text, nullable=False)
    
    # ATS Score results (stored as JSON)
    overall_score = Column(Float, nullable=True)
    score_breakdown = Column(JSON, nullable=True)
    # Example: {
    #   "keyword_match": 85,
    #   "skills_gap": 60,
    #   "experience_relevance": 75,
    #   "formatting_score": 90,
    #   "impact_language": 50
    # }
    
    missing_keywords = Column(JSON, nullable=True)  # ["kubernetes", "CI/CD"]
    suggestions = Column(JSON, nullable=True)        # ["Add quantified achievements..."]
    section_scores = Column(JSON, nullable=True)     # Per-section scores + feedback
    
    # Rewrite results (stored as JSON)
    rewrite_data = Column(JSON, nullable=True)
    # Example: {
    #   "summary": {"original": "...", "rewritten": "..."},
    #   "skills": {"original": [...], "rewritten": [...], "added": [...]},
    #   "experience": [{"original": "...", "rewritten": "..."}]
    # }
    
    # Generated PDF
    rewritten_s3_key = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="resumes")

    def __repr__(self):
        return f"<Resume(id={self.id}, filename={self.filename}, score={self.overall_score})>"

