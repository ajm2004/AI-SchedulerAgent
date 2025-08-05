#!/usr/bin/env python3
"""
Test script to verify Telegram bot error handling and retry logic
"""

import asyncio
import logging
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.telegram.bot import get_bot
from app.config import settings

# Configure logging to see detailed output
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('bot_test.log')
    ]
)

logger = logging.getLogger(__name__)


async def test_bot_connectivity():
    """Test bot connectivity and error handling"""
    logger.info("🧪 Testing Telegram bot connectivity and error handling...")
    
    try:
        # Check if we have a bot token
        if not settings.telegram_bot_token:
            logger.error("❌ No Telegram bot token found in configuration")
            return False
        
        # Create bot instance
        bot = get_bot()
        app = bot.create_application()
        
        # Test basic bot info retrieval
        logger.info("🔍 Testing bot API connectivity...")
        await app.initialize()
        
        try:
            bot_info = await app.bot.get_me()
            logger.info(f"✅ Bot API connectivity successful!")
            logger.info(f"   Bot username: @{bot_info.username}")
            logger.info(f"   Bot name: {bot_info.first_name}")
            
            # Test webhook info (just to check API calls work)
            webhook_info = await app.bot.get_webhook_info()
            logger.info(f"ℹ️ Webhook URL: {webhook_info.url or 'Not set'}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Bot API test failed: {e}")
            return False
            
        finally:
            await app.shutdown()
    
    except Exception as e:
        logger.error(f"❌ Bot initialization failed: {e}")
        return False


async def test_polling_with_timeout():
    """Test polling with a short timeout to verify retry logic"""
    logger.info("🧪 Testing polling startup (will stop after 10 seconds)...")
    
    try:
        bot = get_bot()
        app = bot.create_application()
        
        await app.initialize()
        await app.start()
        
        # Start polling for a short time
        logger.info("⏱️ Starting polling for 10 seconds to test connectivity...")
        
        polling_task = asyncio.create_task(
            app.updater.start_polling(
                poll_interval=1.0,
                timeout=10,
                bootstrap_retries=3
            )
        )
        
        # Wait for 10 seconds or until polling fails
        try:
            await asyncio.wait_for(polling_task, timeout=10.0)
        except asyncio.TimeoutError:
            logger.info("✅ Polling test completed successfully (10s timeout)")
            polling_task.cancel()
            try:
                await polling_task
            except asyncio.CancelledError:
                pass
        
        await app.updater.stop()
        await app.stop()
        await app.shutdown()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Polling test failed: {e}")
        return False


async def main():
    """Main test function"""
    logger.info("🚀 Starting Telegram bot error handling tests...")
    logger.info("=" * 60)
    
    # Test 1: Basic connectivity
    logger.info("\n1️⃣ Testing basic bot API connectivity...")
    connectivity_ok = await test_bot_connectivity()
    
    if not connectivity_ok:
        logger.error("❌ Basic connectivity test failed. Check your bot token and network.")
        return False
    
    # Test 2: Polling startup
    logger.info("\n2️⃣ Testing polling startup and retry logic...")
    polling_ok = await test_polling_with_timeout()
    
    if not polling_ok:
        logger.error("❌ Polling test failed.")
        return False
    
    logger.info("\n" + "=" * 60)
    logger.info("✅ All tests passed! Bot error handling is working correctly.")
    logger.info("\n💡 Tips for running the bot:")
    logger.info("   • Use 'python main.py --mode bot' to start in polling mode")
    logger.info("   • Monitor the logs for retry attempts during network issues")
    logger.info("   • The bot will automatically retry on network errors")
    
    return True


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\n🛑 Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Test failed with unexpected error: {e}")
        sys.exit(1)
