# AI Scheduler Agent Setup and Usage Guide

## Quick Start

### 1. Prerequisites Setup

Before running the AI Scheduler Agent, you need to set up the required services:

#### A. Telegram Bot Setup
1. Open Telegram and search for @BotFather
2. Send `/newbot` to create a new bot
3. Follow the prompts to name your bot
4. Save the bot token (looks like: `123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11`)

#### B. Google Cloud Console Setup
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Calendar API:
   - Go to "APIs & Services" > "Library"
   - Search for "Google Calendar API"
   - Click "Enable"
4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Choose "Web application"
   - Add authorized redirect URIs: `http://localhost:8000/auth/callback`
   - Save the Client ID and Client Secret

#### C. Google Gemini API Setup
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create an API key
3. Save the API key

### 2. Installation

```powershell
# Clone or download the project
cd AI-SchedulerAgent

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
copy .env.example .env
```

### 3. Configuration

Edit the `.env` file with your API keys:

```env
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here

# Google APIs
GOOGLE_CLIENT_ID=your_google_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/callback

# Gemini API
GEMINI_API_KEY=your_gemini_api_key_here

# Database (SQLite for development)
DATABASE_URL=sqlite:///./scheduler.db

# Application
SECRET_KEY=your_secret_key_for_encryption_at_least_32_characters_long
DEBUG=True
HOST=0.0.0.0
PORT=8000

# OAuth
OAUTH_STATE_SECRET=your_oauth_state_secret_key
```

### 4. Database Setup

```powershell
# Initialize database
alembic upgrade head
```

### 5. Running the Application

You have three options:

#### Option A: Both API and Bot (Recommended for development)
```powershell
python main.py --mode both
```

#### Option B: Bot only (Polling mode)
```powershell
python main.py --mode bot
```

#### Option C: API only (Server only)
```powershell
python main.py --mode api
```

### 6. Testing the Bot

1. Start the application
2. Open Telegram and find your bot
3. Send `/start` to begin
4. Send `/auth` to authenticate with Google Calendar
5. Follow the authentication flow
6. Start scheduling: "Schedule a meeting tomorrow at 3 PM"

## Usage Examples

Once authenticated, you can use natural language to manage your calendar:

### Creating Events
- "Schedule a team meeting tomorrow at 2 PM"
- "Book a 1-hour call with John on Friday at 10 AM"
- "Create a lunch meeting with Jane at the restaurant downtown next Tuesday at 12:30"
- "Add a project review meeting on Monday from 3 to 4 PM with john@company.com"

### Listing Events
- "What do I have scheduled for today?"
- "Show me my events for next week"
- "What meetings do I have tomorrow?"

### Searching Events
- "Find all meetings with John"
- "Look for project meetings"
- "Search for calls scheduled this week"

### Advanced Features
- Add multiple attendees: "Schedule a meeting with john@example.com and jane@company.com"
- Set locations: "Book a meeting at the conference room tomorrow"
- Add descriptions: "Create a project kickoff meeting to discuss the new features"

## API Documentation

Once running, visit:
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health
- Application Info: http://localhost:8000/info

## Troubleshooting

### Common Issues

1. **Bot not responding**
   - Check if TELEGRAM_BOT_TOKEN is correct
   - Ensure the application is running
   - Check logs for errors

2. **Authentication fails**
   - Verify Google OAuth credentials
   - Check redirect URI matches exactly
   - Ensure Google Calendar API is enabled

3. **LLM parsing errors**
   - Verify GEMINI_API_KEY is valid
   - Check API quota and limits
   - Try simpler language in commands

4. **Database errors**
   - Run `alembic upgrade head` to ensure schema is up to date
   - Check database file permissions
   - For PostgreSQL, verify connection string

### Logs

Check application logs for detailed error information:
```powershell
# Run with debug logging
python main.py --mode both
```

### Development Mode

For development with auto-reload:
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Production Deployment

For production deployment:

1. **Environment Variables**
   - Set `DEBUG=False`
   - Use PostgreSQL instead of SQLite
   - Set strong SECRET_KEY and OAUTH_STATE_SECRET
   - Configure TELEGRAM_WEBHOOK_URL

2. **Database**
   ```env
   DATABASE_URL=postgresql://username:password@localhost:5432/scheduler_prod
   ```

3. **Webhook Mode**
   ```env
   TELEGRAM_WEBHOOK_URL=https://yourdomain.com/webhook
   ```

4. **Security**
   - Use HTTPS for webhook URL
   - Secure database credentials
   - Enable firewall rules
   - Regular security updates

## Features Implemented

✅ Natural language calendar event creation
✅ Google Calendar integration with OAuth2
✅ Telegram bot interface
✅ Session-based conversation memory
✅ Multi-turn dialogue support
✅ Event listing and searching
✅ Attendee management
✅ Error handling and fallbacks
✅ Database session management
✅ API documentation
✅ Health monitoring
✅ Comprehensive logging

## Future Enhancements

- Event updates and modifications
- Recurring event support
- Voice message processing
- Multi-calendar support
- Smart scheduling suggestions
- Integration with other calendar services
- Advanced NLP for complex scheduling scenarios
- Mobile app integration
- Team scheduling features
