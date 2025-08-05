"""
Simple test script to verify your Telegram bot connection
"""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

async def test_bot():
    try:
        from telegram.ext import Application
        
        print("🤖 Testing Telegram Bot Connection...")
        print(f"Bot Token: {TELEGRAM_BOT_TOKEN[:10]}...{TELEGRAM_BOT_TOKEN[-10:]}")
        
        # Create application
        app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        
        # Initialize and test connection
        await app.initialize()
        
        # Get bot info
        bot_info = await app.bot.get_me()
        print(f"✅ Bot connected successfully!")
        print(f"Bot Name: {bot_info.first_name}")
        print(f"Bot Username: @{bot_info.username}")
        print(f"Bot ID: {bot_info.id}")
        
        # Test a simple API call
        await app.bot.get_updates(limit=1)
        print("✅ Bot API is working!")
        
        print("\n🎉 Your bot is ready!")
        print(f"Start chatting with your bot: https://t.me/{bot_info.username}")
        
        await app.shutdown()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_bot())
    
    if success:
        print("\n📋 Next steps:")
        print("1. Add your Google OAuth credentials to .env")
        print("2. Add your Gemini API key to .env") 
        print("3. Run: python main.py --mode bot")
    else:
        print("\n🔧 Please check your TELEGRAM_BOT_TOKEN in .env file")
