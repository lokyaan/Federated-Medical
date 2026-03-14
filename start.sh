#!/bin/bash
# Quick start script for local development

echo "🚀 FedMed NLP - Starting up..."

# Backend
echo "📦 Setting up backend..."
cd backend
python -m venv venv 2>/dev/null || true
source venv/bin/activate

pip install -q -r requirements.txt

echo "🌱 Seeding demo data..."
cd ..
python scripts/seed_demo.py

echo "🖥️  Starting backend (port 8000)..."
cd backend
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

cd ../frontend

echo "⚡ Installing frontend dependencies..."
npm install -q

echo "🎨 Starting frontend (port 3000)..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ Both services running!"
echo "   Frontend → http://localhost:3000"
echo "   Backend  → http://localhost:8000"
echo "   API Docs → http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop"

wait $BACKEND_PID $FRONTEND_PID
