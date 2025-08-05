#!/bin/bash

echo "================================"
echo "AI Scheduler Agent Setup Script"
echo "================================"
echo

echo "[1/6] Creating virtual environment..."
python -m venv venv
if [ $? -ne 0 ]; then
    echo "Error: Failed to create virtual environment"
    exit 1
fi

echo "[2/6] Activating virtual environment..."
source venv/bin/activate

echo "[3/6] Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "Error: Failed to install dependencies"
    exit 1
fi

echo "[4/6] Copying environment configuration..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Please edit .env file with your API keys before running the application."
else
    echo ".env file already exists, skipping copy."
fi

echo "[5/6] Setting up database..."
alembic upgrade head
if [ $? -ne 0 ]; then
    echo "Warning: Database setup failed. You may need to configure DATABASE_URL in .env"
fi

echo "[6/6] Setup complete!"
echo
echo "Next steps:"
echo "1. Edit .env file with your API keys"
echo "2. Run: python main.py --mode both"
echo
echo "See SETUP.md for detailed configuration instructions."
