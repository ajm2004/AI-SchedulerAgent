"""
Webhook routes for Telegram bot
"""

from fastapi import APIRouter, Request, HTTPException
import json
import logging
from telegram import Update

from app.telegram.bot import get_bot

logger = logging.getLogger(__name__)

router = APIRouter(tags=["webhook"])


@router.post("/webhook")
async def webhook(request: Request):
    """Handle Telegram webhook"""
    try:
        # Get the bot instance
        bot = get_bot()
        
        # Parse the request body
        body = await request.body()
        json_data = json.loads(body.decode('utf-8'))
        
        # Create Telegram Update object
        update = Update.de_json(json_data, bot.application.bot)
        
        if update:
            # Process the update
            await bot.application.process_update(update)
            return {"status": "ok"}
        else:
            logger.warning("Received invalid update")
            return {"status": "invalid update"}
            
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        logger.error(f"Error processing webhook: {e}")
        raise HTTPException(status_code=500, detail="Webhook processing error")


@router.get("/webhook")
async def webhook_info():
    """Get webhook information"""
    try:
        bot = get_bot()
        app = bot.create_application()
        
        webhook_info = await app.bot.get_webhook_info()
        
        return {
            "url": webhook_info.url,
            "has_custom_certificate": webhook_info.has_custom_certificate,
            "pending_update_count": webhook_info.pending_update_count,
            "last_error_date": webhook_info.last_error_date,
            "last_error_message": webhook_info.last_error_message,
            "max_connections": webhook_info.max_connections,
            "allowed_updates": webhook_info.allowed_updates
        }
        
    except Exception as e:
        logger.error(f"Error getting webhook info: {e}")
        raise HTTPException(status_code=500, detail="Error getting webhook info")


@router.post("/set-webhook")
async def set_webhook(webhook_url: str):
    """Set webhook URL"""
    try:
        bot = get_bot()
        app = bot.create_application()
        
        await app.bot.set_webhook(url=webhook_url)
        
        return {
            "status": "success",
            "message": f"Webhook set to {webhook_url}"
        }
        
    except Exception as e:
        logger.error(f"Error setting webhook: {e}")
        raise HTTPException(status_code=500, detail="Error setting webhook")


@router.delete("/webhook")
async def delete_webhook():
    """Delete webhook"""
    try:
        bot = get_bot()
        app = bot.create_application()
        
        await app.bot.delete_webhook()
        
        return {
            "status": "success",
            "message": "Webhook deleted"
        }
        
    except Exception as e:
        logger.error(f"Error deleting webhook: {e}")
        raise HTTPException(status_code=500, detail="Error deleting webhook")
