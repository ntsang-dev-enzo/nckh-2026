@echo off
cd /d "%~dp0"
title TTTN - Khoi dong he thong (FastAPI + Streamlit)
echo ===================================================
echo   Dang khoi dong he thong TTTN:
echo   - Backend:  Python FastAPI (Port 8000)
echo   - Frontend: Streamlit     (Port 8501)
echo   - RAG/AI:   LangChain + Qdrant Client
echo   - Security: passlib[argon2]
echo ===================================================

start "Backend FastAPI" cmd /c "start-backend.bat"
timeout /t 3 /nobreak > nul

start "Frontend Streamlit" cmd /c "start-frontend.bat"
timeout /t 3 /nobreak > nul

echo.
echo He thong da khoi dong thanh cong!
echo - Swagger API: http://127.0.0.1:8000/docs
echo - Ung dung:    http://localhost:8501
echo.
pause
