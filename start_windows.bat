@echo off
title FedMed NLP - Local Dev

echo ============================================
echo  FedMed NLP - Starting without Docker
echo ============================================
echo.

REM ---- Check Python ----
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install from https://python.org
    pause
    exit /b 1
)

REM ---- Check Node ----
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Install from https://nodejs.org
    pause
    exit /b 1
)

echo [1/5] Creating Python virtual environment...
cd backend
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat

echo [2/5] Installing Python dependencies (this may take a few minutes)...
pip install -q -r requirements.txt

echo [3/5] Seeding demo data...
cd ..
python scripts\seed_demo.py

echo [4/5] Starting backend on port 8000...
cd backend
start "FedMed Backend" cmd /k "call venv\Scripts\activate.bat && uvicorn main:app --reload --port 8000"
cd ..

echo [5/5] Installing and starting frontend...
cd frontend
if not exist node_modules (
    echo Installing npm packages...
    npm install
)
start "FedMed Frontend" cmd /k "npm run dev"
cd ..

echo.
echo ============================================
echo  Both services are starting!
echo.
echo  Frontend  ^>  http://localhost:3000
echo  Backend   ^>  http://localhost:8000
echo  API Docs  ^>  http://localhost:8000/docs
echo ============================================
echo.
echo Two new terminal windows have opened.
echo Close them to stop the servers.
pause
