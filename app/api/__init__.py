"""
API routes for the AI Scheduler Agent
"""

from .auth_routes import router as auth_router
from .webhook_routes import router as webhook_router
from .health_routes import router as health_router

__all__ = ["auth_router", "webhook_router", "health_router"]
