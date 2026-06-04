"""
ApplyPro â€” FastAPI Application Entry Point
Configures CORS, registers routers, and handles startup/shutdown.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import create_tables
from app.routers import auth
from app.routers import score
from app.routers import rewrite
from app.routers import report

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup: create tables (dev only â€” use Alembic in production)
    print("[START] ApplyPro backend starting...")
    await create_tables()
    print("[OK] Database tables ready")
    yield
    # Shutdown
    print("[STOP] ApplyPro backend shutting down...")


app = FastAPI(
    title="ApplyPro API",
    description="AI-Powered ATS Resume Scorer & Rewriter",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS -- allow frontend origins (dev + prod)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/api")
app.include_router(score.router, prefix="/api")
app.include_router(rewrite.router, prefix="/api")
app.include_router(report.router, prefix="/api")


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "service": "ApplyPro API",
        "version": "1.0.0",
    }


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint â€” API info."""
    return {
        "message": "Welcome to ApplyPro API",
        "docs": "/docs",
        "health": "/health",
    }

