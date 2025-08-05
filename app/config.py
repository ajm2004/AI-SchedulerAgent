"""
Configuration management for the AI Scheduler Agent
"""

import os
from typing import Optional
from pydantic import validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    secret_key: str
    
    # Telegram Bot
    telegram_bot_token: str
    telegram_webhook_url: Optional[str] = None
    
    # Google APIs
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str = "http://localhost:8000/auth/callback"
    
    # Gemini API
    gemini_api_key: str
    
    # Database
    database_url: str = "sqlite:///./scheduler.db"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # OAuth
    oauth_state_secret: str
    
    @validator("secret_key")
    def validate_secret_key(cls, v):
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_database_url() -> str:
    """Get the database URL for SQLAlchemy"""
    return settings.database_url


def get_google_oauth_config() -> dict:
    """Get Google OAuth configuration"""
    return {
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": settings.google_redirect_uri,
        "scopes": ["https://www.googleapis.com/auth/calendar"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
