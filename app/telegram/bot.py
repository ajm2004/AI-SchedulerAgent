"""
Telegram Bot class and initialization
"""

from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import NetworkError, TimedOut, RetryAfter
import logging
import asyncio
import time
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class TelegramBot:
    """Main Telegram Bot class"""
    
    def __init__(self):
        self.token = settings.telegram_bot_token
        self.application = None
        self.webhook_url = settings.telegram_webhook_url
    
    def create_application(self) -> Application:
        """Create and configure the Telegram application"""
        if self.application is None:
            self.application = Application.builder().token(self.token).build()
            self._setup_handlers()
        
        return self.application
    
    def _setup_handlers(self):
        """Set up bot command and message handlers"""
        from .handlers import (
            start_handler,
            help_handler,
            auth_handler,
            message_handler,
            button_callback_handler,
            error_handler
        )
        
        app = self.application
        
        # Command handlers
        app.add_handler(CommandHandler("start", start_handler))
        app.add_handler(CommandHandler("help", help_handler))
        app.add_handler(CommandHandler("auth", auth_handler))
        
        # Callback query handler for inline keyboard buttons
        app.add_handler(CallbackQueryHandler(button_callback_handler))
        
        # Message handler for all text messages
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
        
        # Error handler
        app.add_error_handler(error_handler)
        
        logger.info("Bot handlers configured")
    
    async def start_polling(self):
        """Start bot with polling and retry logic"""
        app = self.create_application()
        
        logger.info("Starting bot with polling...")
        await app.initialize()
        await app.start()
        
        # Start polling with proper error handling
        try:
            await app.updater.start_polling(
                poll_interval=1.0,
                timeout=30,
                bootstrap_retries=5,
                drop_pending_updates=True
            )
            
            # Keep the polling running (this will run indefinitely)
            # Use the correct method based on library version
            try:
                await app.idle()  # Newer versions
            except AttributeError:
                # Fallback: Create a simple infinite loop
                logger.info("Bot is running. Press Ctrl+C to stop.")
                try:
                    while True:
                        await asyncio.sleep(1)
                except KeyboardInterrupt:
                    logger.info("Received stop signal")
                    
        except (NetworkError, TimedOut) as e:
            logger.error(f"Network error during polling: {e}")
            logger.info("The bot will automatically restart with exponential backoff...")
            # Let the error propagate to the retry logic in main.py
            raise
        except Exception as e:
            logger.error(f"Unexpected error during polling: {e}")
            raise
    
    async def start_webhook(self, webhook_url: str, port: int = 8443):
        """Start bot with webhook"""
        app = self.create_application()
        
        logger.info(f"Starting bot with webhook: {webhook_url}")
        await app.initialize()
        await app.start()
        
        # Set webhook
        await app.bot.set_webhook(url=webhook_url)
        
        # Start webhook server
        await app.updater.start_webhook(
            listen="0.0.0.0",
            port=port,
            url_path="webhook",
            webhook_url=webhook_url
        )
        
        return app
    
    async def stop(self):
        """Stop the bot"""
        if self.application:
            if self.application.updater and self.application.updater.running:
                await self.application.updater.stop()
            await self.application.stop()
            await self.application.shutdown()
            logger.info("Bot stopped")


# Global bot instance
bot_instance = None


def get_bot() -> TelegramBot:
    """Get global bot instance"""
    global bot_instance
    if bot_instance is None:
        bot_instance = TelegramBot()
    return bot_instance
