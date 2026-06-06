"""
ApplyPro Backend Configuration
Uses pydantic-settings to load environment variables with validation.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./applypro.db"

    # JWT
    JWT_SECRET: str = "dev-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24 hours

    # HuggingFace
    HF_API_TOKEN: str = ""
    HF_BASE_URL: str = "https://api-inference.huggingface.co"
    HF_NER_MODEL: str = "dslim/bert-base-NER"
    HF_SIMILARITY_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    HF_CHAT_MODEL: str = "mistralai/Mistral-7B-Instruct-v0.3"

    # AWS S3
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET: str = "applypro-pdfs"
    AWS_REGION: str = "ap-south-1"

    # Application
    BACKEND_URL: str = "http://localhost:8000"
    FRONTEND_URL: str = "http://localhost:3000"
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"
    MAX_RESUME_SIZE_MB: int = 10
    PDF_ENGINE: str = "xhtml2pdf"  # "xhtml2pdf" or "weasyprint"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance — loaded once, reused across requests."""
    return Settings()
