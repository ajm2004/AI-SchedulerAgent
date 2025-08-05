"""
Health check and monitoring routes
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.database import get_db
from app.config import settings
from app import __version__

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": __version__
    }


@router.get("/health/detailed")
async def detailed_health_check(db: Session = Depends(get_db)):
    """Detailed health check including database connectivity"""
    try:
        # Test database connection
        db.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"
    
    # Check environment variables
    env_status = "healthy"
    missing_vars = []
    
    required_vars = [
        "TELEGRAM_BOT_TOKEN",
        "GOOGLE_CLIENT_ID", 
        "GOOGLE_CLIENT_SECRET",
        "GEMINI_API_KEY",
        "SECRET_KEY"
    ]
    
    for var in required_vars:
        if not getattr(settings, var.lower(), None):
            missing_vars.append(var)
            env_status = "unhealthy"
    
    health_data = {
        "status": "healthy" if db_status == "healthy" and env_status == "healthy" else "unhealthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": __version__,
        "components": {
            "database": {
                "status": db_status
            },
            "environment": {
                "status": env_status,
                "missing_variables": missing_vars
            }
        }
    }
    
    if health_data["status"] == "unhealthy":
        raise HTTPException(status_code=503, detail=health_data)
    
    return health_data


@router.get("/info")
async def app_info():
    """Get application information"""
    return {
        "name": "AI Scheduler Agent",
        "version": __version__,
        "description": "AI-powered Telegram bot for Google Calendar management",
        "author": "AI Scheduler Team",
        "endpoints": {
            "health": "/health",
            "webhook": "/webhook",
            "auth": "/auth",
            "docs": "/docs"
        }
    }
