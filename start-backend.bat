@echo off
title Backend - FastAPI TTTN
echo ===================================================
echo   Khoi dong Backend FastAPI (Python) tren Port 8000
echo   Tai lieu Swagger UI: http://127.0.0.1:8000/docs
echo ===================================================
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
pause
