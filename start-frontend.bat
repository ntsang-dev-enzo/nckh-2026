@echo off
cd /d "%~dp0"
title Frontend - Streamlit TTTN
echo ===================================================
echo   Khoi dong Frontend Streamlit tren Port 8501
echo   Truy cap: http://localhost:8501
echo ===================================================
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -B -m streamlit run frontend/app.py --server.port 8501 --server.headless true
) else (
    python -B -m streamlit run frontend/app.py --server.port 8501 --server.headless true
)
pause
