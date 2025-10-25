# main.py
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import logging
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, get_db
from app.models import models
from app.api.v1 import auth, receipts, validation

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create database tables
models.Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up OCR Receipt Backend System")
    yield
    # Shutdown
    logger.info("Shutting down OCR Receipt Backend System")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="OCR Backend System for Retail Receipts - Mexican Market",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix=f"{settings.API_V1_PREFIX}/auth", tags=["Authentication"])
app.include_router(receipts.router, prefix=f"{settings.API_V1_PREFIX}/receipts", tags=["Receipts"])
app.include_router(validation.router, prefix=f"{settings.API_V1_PREFIX}/validation", tags=["Validation"])

@app.get("/")
async def root():
    return {
        "message": "OCR Receipt Backend System",
        "version": settings.VERSION,
        "status": "operational"
    }

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    try:
        # Test database connection
        db.execute("SELECT 1")
        return {
            "status": "healthy",
            "database": "connected",
            "version": settings.VERSION
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(e)
            }
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )