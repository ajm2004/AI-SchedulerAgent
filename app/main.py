"""
Main FastAPI application
"""

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
import logging
import asyncio
from contextlib import asynccontextmanager

from app.config import settings
from app.database import init_database, create_tables
from app.api import auth_router, webhook_router, health_router
from app.telegram.bot import get_bot

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting AI Scheduler Agent...")
    
    # Initialize database
    init_database()
    create_tables()
    logger.info("Database initialized")
    
    # Initialize bot
    bot = get_bot()
    bot.create_application()
    logger.info("Telegram bot initialized")
    
    # Store polling task reference
    polling_task = None
    
    # If no webhook URL is set, start polling in background
    if not settings.telegram_webhook_url:
        logger.info("No webhook URL set, starting polling mode")
        polling_task = asyncio.create_task(bot.start_polling())
    
    try:
        yield
    finally:
        # Shutdown
        logger.info("Shutting down AI Scheduler Agent...")
        
        # Cancel polling task if it exists
        if polling_task and not polling_task.done():
            polling_task.cancel()
            try:
                await polling_task
            except asyncio.CancelledError:
                logger.info("Polling task cancelled")
        
        await bot.stop()


# Create FastAPI app
app = FastAPI(
    title="AI Scheduler Agent",
    description="AI-powered Telegram bot for Google Calendar management",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(webhook_router)
app.include_router(health_router)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "AI Scheduler Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
