"""
Authentication routes for Google OAuth
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
import logging

from app.database import get_db
from app.services import UserService, AuthService
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.get("/login/{user_id}")
async def login(user_id: int, db: Session = Depends(get_db)):
    """Initiate Google OAuth login flow"""
    try:
        # Get user
        user_service = UserService(db)
        user = user_service.get_user_by_telegram_id(user_id)
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Generate auth URL
        auth_service = AuthService(db)
        auth_url = auth_service.get_authorization_url(user.id)
        
        # Redirect to Google OAuth
        return RedirectResponse(url=auth_url)
        
    except Exception as e:
        logger.error(f"Error in login endpoint: {e}")
        raise HTTPException(status_code=500, detail="Authentication error")


@router.get("/callback")
async def oauth_callback(
    request: Request,
    code: str = None,
    state: str = None,
    error: str = None,
    db: Session = Depends(get_db)
):
    """Handle Google OAuth callback"""
    try:
        if error:
            logger.error(f"OAuth error: {error}")
            return HTMLResponse(content=f"""
                <html>
                <head><title>Authentication Error</title></head>
                <body>
                    <h1>Authentication Error</h1>
                    <p>There was an error during authentication: {error}</p>
                    <p>Please go back to the Telegram bot and try again.</p>
                </body>
                </html>
            """, status_code=400)
        
        if not code or not state:
            raise HTTPException(status_code=400, detail="Missing authorization code or state")
        
        # Exchange code for tokens
        auth_service = AuthService(db)
        result = auth_service.exchange_code_for_tokens(code, state)
        
        if not result:
            raise HTTPException(status_code=400, detail="Failed to exchange authorization code")
        
        # Success page
        return HTMLResponse(content="""
            <html>
            <head>
                <title>Authentication Successful</title>
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <style>
                    body { font-family: Arial, sans-serif; text-align: center; padding: 50px; background-color: #f5f5f5; }
                    .container { max-width: 500px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                    .success { color: #28a745; font-size: 48px; margin-bottom: 20px; }
                    h1 { color: #333; margin-bottom: 20px; }
                    p { color: #666; line-height: 1.6; }
                    .button { display: inline-block; background: #007bff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 20px; }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="success">✅</div>
                    <h1>Authentication Successful!</h1>
                    <p>Great! You've successfully connected your Google Calendar account.</p>
                    <p>You can now go back to the Telegram bot and start managing your calendar with natural language commands.</p>
                    <p><strong>You can close this window and return to Telegram.</strong></p>
                </div>
            </body>
            </html>
        """)
        
    except Exception as e:
        logger.error(f"Error in OAuth callback: {e}")
        return HTMLResponse(content=f"""
            <html>
            <head><title>Authentication Error</title></head>
            <body>
                <h1>Authentication Error</h1>
                <p>There was an error processing your authentication: {str(e)}</p>
                <p>Please go back to the Telegram bot and try again.</p>
            </body>
            </html>
        """, status_code=500)


@router.post("/revoke/{user_id}")
async def revoke_auth(user_id: int, db: Session = Depends(get_db)):
    """Revoke user authentication"""
    try:
        user_service = UserService(db)
        user = user_service.get_user_by_telegram_id(user_id)
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        auth_service = AuthService(db)
        success = auth_service.revoke_user_tokens(user)
        
        if success:
            return {"message": "Authentication revoked successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to revoke authentication")
            
    except Exception as e:
        logger.error(f"Error revoking auth for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Error revoking authentication")


@router.get("/status/{user_id}")
async def auth_status(user_id: int, db: Session = Depends(get_db)):
    """Check user authentication status"""
    try:
        user_service = UserService(db)
        user = user_service.get_user_by_telegram_id(user_id)
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        auth_service = AuthService(db)
        is_authenticated = auth_service.is_user_authenticated(user)
        
        return {
            "user_id": user_id,
            "is_authenticated": is_authenticated,
            "message": "Authenticated" if is_authenticated else "Not authenticated"
        }
        
    except Exception as e:
        logger.error(f"Error checking auth status for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Error checking authentication status")
