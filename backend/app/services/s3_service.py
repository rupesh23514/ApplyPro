"""
S3 Service â€” Upload and download PDFs from AWS S3.
Falls back to local storage if AWS credentials are not configured.
"""
import io
import os
import uuid
import logging
from typing import Optional
from pathlib import Path
from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# Local fallback directory
LOCAL_STORAGE_DIR = Path(__file__).parent.parent.parent / "uploads"
LOCAL_STORAGE_DIR.mkdir(exist_ok=True)


def _has_aws_credentials() -> bool:
    """Check if AWS credentials are configured."""
    return bool(settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY)


async def upload_pdf(pdf_bytes: bytes, filename: str) -> str:
    """
    Upload a PDF to S3 or local storage.
    
    Args:
        pdf_bytes: PDF file content
        filename: Original filename
    
    Returns:
        S3 key or local file path
    """
    # Generate unique key
    file_id = str(uuid.uuid4())
    safe_name = filename.replace(" ", "_")
    key = f"resumes/{file_id}/{safe_name}"

    if _has_aws_credentials():
        try:
            import boto3
            s3 = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
            s3.put_object(
                Bucket=settings.AWS_S3_BUCKET,
                Key=key,
                Body=pdf_bytes,
                ContentType="application/pdf",
            )
            print(f"[OK] Uploaded to S3: {key}")
            return key
        except Exception as e:
            print(f"[WARN] S3 upload failed, using local storage: {e}")

    # Fallback to local storage
    local_path = LOCAL_STORAGE_DIR / file_id
    local_path.mkdir(exist_ok=True)
    file_path = local_path / safe_name
    file_path.write_bytes(pdf_bytes)
    print(f"[OK] Saved locally: {file_path}")
    return str(file_path)


async def get_download_url(key: str, expires_in: int = 3600) -> Optional[str]:
    """
    Get a pre-signed download URL for an S3 object, or local file path.
    
    Args:
        key: S3 key or local file path
        expires_in: URL expiration in seconds (S3 only)
    
    Returns:
        Pre-signed URL or local file path
    """
    if _has_aws_credentials() and key.startswith("resumes/"):
        try:
            import boto3
            s3 = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
            url = s3.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": settings.AWS_S3_BUCKET,
                    "Key": key,
                },
                ExpiresIn=expires_in,
            )
            return url
        except Exception as e:
            print(f"[WARN] S3 presigned URL failed: {e}")

    # Local file â€” return path
    return key


async def download_pdf(key: str) -> Optional[bytes]:
    """
    Download a PDF from S3 or local storage.
    
    Args:
        key: S3 key or local file path
    
    Returns:
        PDF file bytes or None
    """
    if _has_aws_credentials() and key.startswith("resumes/"):
        try:
            import boto3
            s3 = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
            response = s3.get_object(
                Bucket=settings.AWS_S3_BUCKET,
                Key=key,
            )
            return response["Body"].read()
        except Exception as e:
            print(f"[WARN] S3 download failed: {e}")

    # Try local file
    try:
        local_path = Path(key)
        if local_path.exists():
            return local_path.read_bytes()
    except Exception:
        pass

    return None

