"""
Google OAuth and authentication service
"""

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from urllib.parse import urlencode
import secrets
import json
from datetime import datetime, timezone

from app.config import get_google_oauth_config, settings
from app.models import User, UserToken
import logging

logger = logging.getLogger(__name__)


class AuthService:
    """Service for handling Google OAuth authentication"""
    
    def __init__(self, db: Session):
        self.db = db
        self.oauth_config = get_google_oauth_config()
    
    def get_authorization_url(self, user_id: int) -> str:
        """Generate Google OAuth authorization URL"""
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.oauth_config["client_id"],
                    "client_secret": self.oauth_config["client_secret"],
                    "auth_uri": self.oauth_config["auth_uri"],
                    "token_uri": self.oauth_config["token_uri"],
                    "redirect_uris": [self.oauth_config["redirect_uri"]]
                }
            },
            scopes=self.oauth_config["scopes"]
        )
        flow.redirect_uri = self.oauth_config["redirect_uri"]
        
        # Generate state with user ID
        state = self._generate_state(user_id)
        
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            state=state,
            prompt='consent'  # Force consent to get refresh token
        )
        
        return auth_url
    
    def exchange_code_for_tokens(self, code: str, state: str) -> Optional[Dict[str, Any]]:
        """Exchange authorization code for access tokens"""
        try:
            # Verify state and extract user ID
            user_id = self._verify_state(state)
            if not user_id:
                logger.error("Invalid state parameter")
                return None
            
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": self.oauth_config["client_id"],
                        "client_secret": self.oauth_config["client_secret"],
                        "auth_uri": self.oauth_config["auth_uri"],
                        "token_uri": self.oauth_config["token_uri"],
                        "redirect_uris": [self.oauth_config["redirect_uri"]]
                    }
                },
                scopes=self.oauth_config["scopes"],
                state=state
            )
            flow.redirect_uri = self.oauth_config["redirect_uri"]
            
            # Exchange code for tokens
            flow.fetch_token(code=code)
            credentials = flow.credentials
            
            # Store tokens in database
            self._store_user_tokens(user_id, credentials)
            
            return {
                "user_id": user_id,
                "access_token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "expires_at": credentials.expiry
            }
            
        except Exception as e:
            logger.error(f"Error exchanging code for tokens: {e}")
            return None
    
    def get_user_credentials(self, user: User) -> Optional[Credentials]:
        """Get valid credentials for a user"""
        token = self.db.query(UserToken).filter(UserToken.user_id == user.id).first()
        
        if not token:
            return None
        
        credentials = Credentials(
            token=token.access_token,
            refresh_token=token.refresh_token,
            token_uri=self.oauth_config["token_uri"],
            client_id=self.oauth_config["client_id"],
            client_secret=self.oauth_config["client_secret"],
            scopes=self.oauth_config["scopes"]
        )
        
        # Check if token needs refresh
        if credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
                # Update stored tokens
                self._update_user_tokens(token, credentials)
                logger.info(f"Refreshed tokens for user {user.id}")
            except Exception as e:
                logger.error(f"Error refreshing tokens for user {user.id}: {e}")
                return None
        
        return credentials
    
    def revoke_user_tokens(self, user: User) -> bool:
        """Revoke and delete user tokens"""
        try:
            token = self.db.query(UserToken).filter(UserToken.user_id == user.id).first()
            if token:
                self.db.delete(token)
                self.db.commit()
                logger.info(f"Revoked tokens for user {user.id}")
            return True
        except Exception as e:
            logger.error(f"Error revoking tokens for user {user.id}: {e}")
            return False
    
    def is_user_authenticated(self, user: User) -> bool:
        """Check if user has valid authentication"""
        credentials = self.get_user_credentials(user)
        return credentials is not None and credentials.valid
    
    def _generate_state(self, user_id: int) -> str:
        """Generate secure state parameter with user ID"""
        random_state = secrets.token_urlsafe(32)
        state_data = {
            "user_id": user_id,
            "random": random_state
        }
        return f"{user_id}:{random_state}"
    
    def _verify_state(self, state: str) -> Optional[int]:
        """Verify state parameter and extract user ID"""
        try:
            parts = state.split(":", 1)
            if len(parts) != 2:
                return None
            
            user_id = int(parts[0])
            return user_id
        except (ValueError, IndexError):
            return None
    
    def _store_user_tokens(self, user_id: int, credentials: Credentials):
        """Store user tokens in database"""
        # Delete existing tokens
        existing_token = self.db.query(UserToken).filter(UserToken.user_id == user_id).first()
        if existing_token:
            self.db.delete(existing_token)
        
        # Create new token record
        token = UserToken(
            user_id=user_id,
            access_token=credentials.token,
            refresh_token=credentials.refresh_token,
            token_type="Bearer",
            expires_at=credentials.expiry,
            scope=" ".join(credentials.scopes) if credentials.scopes else None
        )
        
        self.db.add(token)
        self.db.commit()
        logger.info(f"Stored tokens for user {user_id}")
    
    def _update_user_tokens(self, token: UserToken, credentials: Credentials):
        """Update stored tokens with refreshed credentials"""
        token.access_token = credentials.token
        if credentials.refresh_token:
            token.refresh_token = credentials.refresh_token
        token.expires_at = credentials.expiry
        
        self.db.commit()
