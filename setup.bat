@echo off
echo ================================
echo AI Scheduler Agent Setup Script
echo ================================
echo.

echo [1/6] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo Error: Failed to create virtual environment
    pause
    exit /b 1
)

echo [2/6] Activating virtual environment...
call venv\Scripts\activate

echo [3/6] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies
    pause
    exit /b 1
)

echo [4/6] Copying environment configuration...
if not exist .env (
    copy .env.example .env
    echo Please edit .env file with your API keys before running the application.
) else (
    echo .env file already exists, skipping copy.
)

echo [5/6] Setting up database...
alembic upgrade head
if errorlevel 1 (
    echo Warning: Database setup failed. You may need to configure DATABASE_URL in .env
)

echo [6/6] Setup complete!
echo.
echo Next steps:
echo 1. Edit .env file with your API keys
echo 2. Run: python main.py --mode both
echo.
echo See SETUP.md for detailed configuration instructions.
pause
