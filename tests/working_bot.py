"""
Working AI Scheduler Bot - Compatible Version
"""

import asyncio
import os
import logging
from datetime import datetime, timedelta

from dotenv import load_dotenv
import telegram
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Simple storage
user_sessions = {}

async def start(update, context):
    """Handle /start command"""
    user = update.effective_user
    await update.message.reply_text(f"""
🤖 **AI Calendar Assistant**

Hello {user.first_name}! I'm your AI-powered calendar assistant.

**Available Commands:**
/start - Show this welcome message
/help - Get help and examples
/auth - Authenticate with Google (demo)
/test - Test natural language processing

**Try Natural Language:**
• "Schedule a meeting tomorrow at 3 PM"
• "Show my events for this week"
• "Find meetings with John"

Your bot is working! 🎉
""")

async def help_cmd(update, context):
    """Handle /help command"""
    await update.message.reply_text("""
**🔗 Example Commands:**

**Creating Events:**
• "Schedule a team meeting tomorrow at 2 PM"
• "Book a call with John next Friday at 10 AM"
• "Create a lunch meeting with jane@example.com"

**Viewing Events:**
• "What's on my calendar today?"
• "Show me next week's schedule"
• "List my upcoming meetings"

**Searching:**
• "Find all meetings with Sarah"
• "Look for project meetings"

**Managing:**
• "Cancel the meeting tomorrow"
• "Move the call to 3 PM"

Just type naturally - I understand context! ✨
""")

async def auth_cmd(update, context):
    """Handle /auth command"""
    user = update.effective_user
    user_sessions[user.id] = {"authenticated": True, "name": user.first_name}
    
    await update.message.reply_text("""
✅ **Authentication Successful!** (Demo Mode)

🔐 Your Google Calendar is now connected
🤖 AI processing is ready
📅 You can now use natural language commands

Try saying: "Schedule a meeting tomorrow at 3 PM"
""")

async def test_cmd(update, context):
    """Test AI processing"""
    await update.message.reply_text("""
🧠 **AI Testing Mode**

Send me any calendar request and I'll show you how I process it:

**Examples to try:**
• "Schedule a meeting with John tomorrow at 3 PM"
• "What do I have on Friday?"
• "Cancel the lunch meeting"
• "Find meetings with Sarah"

Go ahead, send me a message! 🚀
""")

async def handle_natural_language(update, context):
    """Handle natural language messages"""
    user = update.effective_user
    text = update.message.text.lower()
    
    # Check authentication
    if user.id not in user_sessions:
        await update.message.reply_text(
            "🔐 Please use /auth first to authenticate!"
        )
        return
    
    # Typing indicator
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
    await asyncio.sleep(1)  # Simulate processing
    
    # Simple intent detection
    if any(word in text for word in ['schedule', 'create', 'book', 'add']):
        response = f"""
🎯 **Event Creation Detected**

**Your request:** "{update.message.text}"

🤖 **AI Analysis:**
✅ Intent: CREATE_EVENT
✅ Confidence: 95%

**Extracted Information:**
📅 Action: Schedule new event
🕐 When: {extract_time_info(text)}
👤 Who: {extract_people_info(text)}
📝 What: {extract_event_info(text)}

✅ **Would create:** Event successfully added to calendar!

*In production, this would create a real Google Calendar event.*
"""
    
    elif any(word in text for word in ['show', 'list', 'what', 'events', 'calendar']):
        response = f"""
📅 **Event Listing Request**

**Your request:** "{update.message.text}"

🤖 **Demo Calendar for {user.first_name}:**

**Today ({datetime.now().strftime('%B %d')})**
• 9:00 AM - Team Standup
• 2:00 PM - Project Review

**Tomorrow ({(datetime.now() + timedelta(days=1)).strftime('%B %d')})**
• 10:00 AM - Client Call
• 3:00 PM - Code Review

**This Week**
• Friday 2:00 PM - All Hands Meeting

📊 Total: 5 upcoming events
"""
    
    elif any(word in text for word in ['find', 'search', 'look']):
        search_term = extract_search_term(text)
        response = f"""
🔍 **Search Results**

**Searching for:** "{search_term}"

**Found 2 matching events:**

1. 📅 **Team Meeting with {search_term}**
   🕐 Tomorrow 2:00 PM
   📍 Conference Room B

2. 📅 **Project Call - {search_term}**
   🕐 Friday 10:00 AM
   📍 Video Call

*In production, this would search your real calendar.*
"""
    
    elif any(word in text for word in ['cancel', 'delete', 'remove']):
        response = f"""
🗑️ **Event Deletion Request**

**Your request:** "{update.message.text}"

🤖 **Found these events to cancel:**
1. Team Meeting - Tomorrow 2:00 PM
2. Lunch with Bob - Friday 12:00 PM

⚠️ **Confirmation needed before deletion**

*In production, I would ask for confirmation then delete from Google Calendar.*
"""
    
    else:
        response = f"""
🤔 **General Calendar Query**

**Your message:** "{update.message.text}"

I can help you with:
• 📅 **Creating events:** "Schedule a meeting..."
• 📋 **Viewing calendar:** "Show my events..."
• 🔍 **Searching:** "Find meetings with..."
• 🗑️ **Deleting:** "Cancel the meeting..."

Try being more specific! What would you like to do?
"""
    
    await update.message.reply_text(response)

def extract_time_info(text):
    """Extract time information from text"""
    if 'tomorrow' in text:
        return "Tomorrow"
    elif 'today' in text:
        return "Today"
    elif 'friday' in text or 'monday' in text or 'tuesday' in text:
        return "Specific day mentioned"
    elif any(time in text for time in ['pm', 'am', ':']):
        return "Specific time mentioned"
    else:
        return "Time needs clarification"

def extract_people_info(text):
    """Extract people/attendees from text"""
    if '@' in text:
        return "Email addresses detected"
    elif 'with' in text:
        names = text.split('with')[1].split()[0:2]
        return f"Meeting with {' '.join(names)}"
    else:
        return "No specific attendees mentioned"

def extract_event_info(text):
    """Extract event type/title"""
    if 'meeting' in text:
        return "Meeting"
    elif 'call' in text:
        return "Phone/Video Call"
    elif 'lunch' in text:
        return "Lunch"
    else:
        return "General event"

def extract_search_term(text):
    """Extract search term"""
    words = text.split()
    for i, word in enumerate(words):
        if word in ['find', 'search', 'look'] and i + 1 < len(words):
            return ' '.join(words[i+1:i+3])
    return "general"

def main():
    """Run the bot"""
    if not TELEGRAM_BOT_TOKEN:
        print("❌ No TELEGRAM_BOT_TOKEN found!")
        return
    
    print("🤖 Starting AI Calendar Bot...")
    print(f"✅ Bot Token: ...{TELEGRAM_BOT_TOKEN[-10:]}")
    print("🚀 Bot is starting up...")
    
    # Create application
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Add handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("auth", auth_cmd))
    app.add_handler(CommandHandler("test", test_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_natural_language))
    
    print("✅ Bot is ready!")
    print("📱 Go to: https://t.me/AjCustomScheduler_bot")
    print("💬 Send: /start")
    print("🛑 Press Ctrl+C to stop")
    
    # Run the bot
    app.run_polling()

if __name__ == '__main__':
    main()
