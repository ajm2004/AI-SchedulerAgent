"""
Main entry point for the AI Scheduler Agent
"""

import asyncio
import argparse
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.config import settings
from app.telegram.bot import get_bot
import uvicorn
import logging

logger = logging.getLogger(__name__)


async def run_bot_only():
    """Run only the Telegram bot (polling mode) with error handling and retry logic"""
    from telegram.error import NetworkError, TimedOut, RetryAfter
    
    logger.info("Starting Telegram bot in polling mode...")
    bot = get_bot()
    
    max_retries = 10
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            logger.info(f"Bot startup attempt {retry_count + 1}/{max_retries}")
            await bot.start_polling()
            break  # If we get here, bot stopped normally
            
        except (NetworkError, TimedOut) as e:
            retry_count += 1
            retry_delay = min(60, 2 ** retry_count)  # Exponential backoff, max 60 seconds
            
            logger.warning(f"Network error (attempt {retry_count}/{max_retries}): {e}")
            
            if retry_count < max_retries:
                logger.info(f"Retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
                continue
            else:
                logger.error("Max retries exceeded. Stopping bot.")
                raise
                
        except RetryAfter as e:
            logger.warning(f"Rate limited. Waiting {e.retry_after} seconds...")
            await asyncio.sleep(e.retry_after)
            continue
            
        except KeyboardInterrupt:
            logger.info("Received interrupt signal. Shutting down...")
            break
            
        except Exception as e:
            retry_count += 1
            logger.error(f"Bot failed with error (attempt {retry_count}/{max_retries}): {e}")
            
            if retry_count < max_retries:
                retry_delay = min(120, 10 * retry_count)  # Longer delay for unexpected errors
                logger.info(f"Retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
                continue
            else:
                logger.error("Max retries exceeded. Stopping bot.")
                raise
    
    # Cleanup
    logger.info("Stopping bot...")
    try:
        await bot.stop()
    except Exception as e:
        logger.warning(f"Error during bot shutdown: {e}")


def run_api_only():
    """Run only the FastAPI server"""
    logger.info("Starting FastAPI server...")
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )


def run_both():
    """Run both FastAPI server and bot (webhook mode)"""
    logger.info("Starting FastAPI server with webhook...")
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Scheduler Agent")
    parser.add_argument(
        "--mode",
        choices=["bot", "api", "both"],
        default="both",
        help="Run mode: bot (polling), api (server only), or both (webhook)"
    )
    
    args = parser.parse_args()
    
    if args.mode == "bot":
        asyncio.run(run_bot_only())
    elif args.mode == "api":
        run_api_only()
    else:
        run_both()
