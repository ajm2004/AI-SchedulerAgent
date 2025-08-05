# AI Scheduler Agent

A Telegram bot that uses AI to manage Google Calendar events through natural language interactions.

## Features

- Natural language event creation, updating, and deletion
- Google Calendar integration with OAuth2 authentication
- Multi-turn conversation support with session management
- AI-powered intent recognition using Gemini API
- Secure token storage and user authentication
- Support for complex scheduling scenarios

## Architecture

### Core Components
- **Telegram Bot**: Frontend interface for user interactions
- **LLM Backend**: Natural language understanding using Gemini API
- **Google Calendar API**: Calendar management backend
- **Database**: Session storage and user authentication tokens
- **Redis**: Chat history and session caching

## Prerequisites

1. **Telegram Bot Token**
   - Message @BotFather on Telegram
   - Use `/newbot` to create a new bot
   - Save the bot token

2. **Google Cloud Console Setup**
   - Create a new project in Google Cloud Console
   - Enable Google Calendar API
   - Set up OAuth 2.0 credentials
   - Add authorized redirect URIs

3. **Gemini API Key**
   - Go to Google AI Studio
   - Sign up and get API key
   - Enable Generative Language API

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd AI-SchedulerAgent
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your actual API keys and configuration
```

5. Set up database:
```bash
alembic upgrade head
```

6. Start Redis server (if using Redis for sessions)

## Usage

1. Start the application:
```bash
python main.py
```

2. Start chatting with your Telegram bot:
   - "Schedule a meeting with John tomorrow at 3 PM"
   - "Add Jane to the meeting on Friday"
   - "List my events for next week"
   - "Cancel the meeting with Bob"

## Project Structure

```
AI-SchedulerAgent/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py              # Configuration management
│   ├── models/                # Database models
│   ├── api/                   # API routes
│   ├── services/              # Business logic services
│   ├── utils/                 # Utility functions
│   └── telegram/              # Telegram bot implementation
├── alembic/                   # Database migrations
├── tests/                     # Test files
├── requirements.txt
├── .env.example
└── README.md
```

## Configuration

All configuration is managed through environment variables. See `.env.example` for required variables.

## API Endpoints

- `POST /webhook` - Telegram webhook endpoint
- `GET /auth/login` - Google OAuth login
- `GET /auth/callback` - OAuth callback
- `GET /health` - Health check

## Security

- OAuth2 authentication for Google Calendar access
- Encrypted token storage
- Secure session management
- Scoped calendar permissions

## Development

1. Install development dependencies:
```bash
pip install -r requirements.txt
```

2. Run tests:
```bash
pytest
```

3. Format code:
```bash
black app/
```

## Deployment

The application can be deployed to various platforms:
- Heroku
- Google Cloud Platform
- Railway
- Render
- Docker containers

## License

MIT License
