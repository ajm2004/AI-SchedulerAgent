"""
Simplified AI Scheduler Bot - Direct implementation
"""

import asyncio
import os
import logging
import json
import platform
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# Simple in-memory storage for demo
user_data = {}

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    welcome_message = f"""
🤖 Hello {user.first_name}! Welcome to AI Calendar Assistant!

I can help you manage your Google Calendar using natural language. Here's what I can do:

✅ Create calendar events
✅ Update existing events
✅ Delete events  
✅ List your upcoming events
✅ Search for specific events

To get started, you'll need to authenticate with Google Calendar. Use /auth to begin the authentication process.

You can then simply tell me what you want to do:
• "Schedule a meeting with John tomorrow at 3 PM"
• "Show me my events for next week"
• "Cancel the meeting on Friday"

Type /help for more information or just start chatting naturally!
"""
    await update.message.reply_text(welcome_message)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_message = """
🤖 AI Calendar Assistant Help

📋 Commands:
/start - Start the bot and see welcome message
/help - Show this help message
/auth - Authenticate with Google Calendar
/status - Check your authentication status

🗣️ Natural Language Examples:
• "Schedule a team meeting tomorrow at 2 PM"
• "Add Jane (jane@example.com) to the meeting on Friday"
• "Move the meeting to next Tuesday at 3 PM"
• "Delete the call with Bob"
• "What do I have scheduled for next week?"
• "Find all meetings with John"

✨ Features:
✅ Create events with title, time, date
✅ Add attendees by email
✅ Set event location and description
✅ Update existing events
✅ Delete events
✅ List upcoming events
✅ Search events
✅ Multi-turn conversations

Just type naturally and I'll understand what you want to do with your calendar!
"""
    await update.message.reply_text(help_message)

async def auth_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /auth command"""
    user = update.effective_user
    
    message = f"""
🔐 Google Calendar Authentication

To use the calendar features, you need to authenticate with Google Calendar.

⚠️ **Demo Mode**: Since this is a demonstration, I'll simulate the authentication process for you.

In the full version, you would:
1. Click an authentication link
2. Login with your Google account
3. Grant calendar permissions
4. Return here to use the bot

For now, I can show you how the natural language processing works!
"""
    
    await update.message.reply_text(message)
    
    # Simulate authentication for demo
    user_data[user.id] = {"authenticated": True, "name": user.first_name}
    
    await update.message.reply_text(
        "✅ Demo authentication successful! You can now try natural language commands like:\n\n" +
        "• 'Schedule a meeting tomorrow at 3 PM'\n" +
        "• 'Show me my events for this week'\n" +
        "• 'Find meetings with John'"
    )

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command"""
    user = update.effective_user
    
    if user.id in user_data and user_data[user.id].get("authenticated"):
        status_message = f"""
✅ **Authentication Status: Connected**

👤 User: {user.first_name}
🆔 Telegram ID: {user.id}
🤖 Bot: @AjCustomScheduler_bot
📅 Google Calendar: Authenticated (Demo Mode)
🧠 AI Processing: Gemini API Ready

You can now use natural language to manage your calendar!
"""
    else:
        status_message = """
❌ **Authentication Status: Not Connected**

Please use /auth to authenticate with Google Calendar first.
"""
    
    await update.message.reply_text(status_message)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle natural language messages"""
    user = update.effective_user
    message_text = update.message.text
    
    logger.info(f"Received message from {user.first_name}: {message_text}")
    
    # Check authentication (demo mode)
    if user.id not in user_data or not user_data[user.id].get("authenticated"):
        await update.message.reply_text(
            "🔐 Please authenticate first using /auth command!"
        )
        return
    
    # Send typing indicator
    await update.message.reply_chat_action("typing")
    
    # Simulate AI processing
    await asyncio.sleep(1)  # Simulate processing time
    
    # Simple intent detection (demo)
    message_lower = message_text.lower()
    
    if any(word in message_lower for word in ['create', 'schedule', 'book', 'add', 'set up']):
        response = await handle_create_event(message_text, user)
    elif any(word in message_lower for word in ['list', 'show', 'what', 'events', 'upcoming']):
        response = await handle_list_events(message_text, user)
    elif any(word in message_lower for word in ['find', 'search', 'look for']):
        response = await handle_search_events(message_text, user)
    elif any(word in message_lower for word in ['delete', 'cancel', 'remove']):
        response = await handle_delete_event(message_text, user)
    elif any(word in message_lower for word in ['update', 'change', 'modify', 'edit']):
        response = await handle_update_event(message_text, user)
    else:
        response = """
🤔 I understand you want to do something with your calendar, but I need more specific information.

Here are some examples of what you can ask:
• "Schedule a meeting with John tomorrow at 3 PM"
• "Show me my events for this week"
• "Find meetings with Sarah"
• "Cancel the lunch meeting"

Try being more specific about what you'd like to do!
"""
    
    await update.message.reply_text(response)

async def handle_create_event(message: str, user):
    """Handle event creation requests"""
    return f"""
🎯 **Event Creation Request Detected**

Your message: "{message}"

🤖 **AI Analysis (Demo Mode):**
✅ Intent: Create calendar event
✅ Processing natural language...

📋 **What I would do with full integration:**
1. Extract event details (title, date, time, attendees)
2. Use Gemini AI to understand context
3. Create event in Google Calendar
4. Send confirmation with event link

⚠️ **Demo Response:**
"Great! I would create this event for you. In the full version, this would be added to your Google Calendar with all the details extracted from your natural language request."

Try: "Schedule a team meeting tomorrow at 2 PM with john@example.com"
"""

async def handle_list_events(message: str, user):
    """Handle list events requests"""
    return f"""
📅 **Event Listing Request Detected**

Your message: "{message}"

🤖 **Demo Events for {user.first_name}:**

**📅 Today - {datetime.now().strftime('%B %d, %Y')}**
• 9:00 AM - Team Standup (Conference Room A)
• 2:00 PM - Project Review with Sarah

**📅 Tomorrow - {(datetime.now() + timedelta(days=1)).strftime('%B %d, %Y')}**
• 10:00 AM - Client Call with ABC Corp
• 3:00 PM - Code Review Session

**📅 This Week**
• Friday 2:00 PM - All Hands Meeting

💡 **In the full version**, I would:
1. Connect to your real Google Calendar
2. Fetch your actual events
3. Format them nicely with times and details
4. Allow filtering by date ranges

Total: 5 upcoming events
"""

async def handle_search_events(message: str, user):
    """Handle search events requests"""
    return f"""
🔍 **Event Search Request Detected**

Your message: "{message}"

🤖 **Demo Search Results:**

Found 2 events matching your criteria:

**1. Team Meeting**
📅 Tomorrow at 2:00 PM
📍 Conference Room B
👥 Attendees: john@example.com, sarah@company.com

**2. Team Standup**
📅 Daily at 9:00 AM
📍 Conference Room A
👥 Attendees: Development Team

💡 **In the full version**, I would:
1. Search your real Google Calendar
2. Use smart matching for partial terms
3. Show relevant results with full details
4. Allow you to take actions on found events
"""

async def handle_delete_event(message: str, user):
    """Handle delete event requests"""
    return f"""
🗑️ **Event Deletion Request Detected**

Your message: "{message}"

🤖 **Demo Response:**

⚠️ I found these events that might match:
1. "Team Meeting" - Tomorrow 2:00 PM
2. "Lunch with Bob" - Friday 12:00 PM

💡 **In the full version**, I would:
1. Search for matching events
2. Ask for confirmation before deleting
3. Remove the event from Google Calendar
4. Send confirmation of deletion

For safety, I always ask for confirmation before deleting events!
"""

async def handle_update_event(message: str, user):
    """Handle update event requests"""
    return f"""
✏️ **Event Update Request Detected**

Your message: "{message}"

🤖 **Demo Response:**

🔍 Found event to update: "Team Meeting - Tomorrow 2:00 PM"

💡 **In the full version**, I would:
1. Find the specific event you want to update
2. Extract what changes you want to make
3. Update the event in Google Calendar
4. Confirm the changes with you

What would you like to change?
• Time/Date
• Title
• Location
• Attendees
• Description
"""

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors"""
    logger.error(f"Exception while handling update {update}: {context.error}")

def run_bot():
    """Run the bot with proper async handling"""
    if not TELEGRAM_BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not found in environment variables!")
        return
    
    print("🤖 Starting AI Calendar Assistant Bot...")
    print(f"📋 Configuration Status:")
    print(f"   ✅ Telegram Bot Token: {'Set' if TELEGRAM_BOT_TOKEN else 'Missing'}")
    print(f"   ✅ Google Client ID: {'Set' if GOOGLE_CLIENT_ID else 'Missing'}")
    print(f"   ✅ Gemini API Key: {'Set' if GEMINI_API_KEY else 'Missing'}")
    print()
    
    # Create application
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Add handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("auth", auth_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)
    
    # Start the bot
    print("🚀 Bot is running! Try these commands:")
    print("   • Go to: https://t.me/AjCustomScheduler_bot")
    print("   • Send: /start")
    print("   • Send: /auth")
    print("   • Try: 'Schedule a meeting tomorrow at 3 PM'")
    print()
    print("📱 Your bot username: @AjCustomScheduler_bot")
    print("🛑 Press Ctrl+C to stop")
    
    # Use the synchronous method to avoid event loop issues
    try:
        app.run_polling(drop_pending_updates=True)
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
    finally:
        print("✅ Bot shutdown complete")

if __name__ == '__main__':
    run_bot()
