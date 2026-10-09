@echo off
cd /d "%~dp0"
title NCKH 2026 - Khoi dong toan bo he thong (Ollama AI + FastAPI + Streamlit)
echo ===================================================
echo   Dang khoi dong he thong NCKH 2026:
echo   - Local AI:  Ollama Qwen 3.5 9B (Port 11434)
echo   - Backend:   Python FastAPI    (Port 8000)
echo   - Frontend:  Streamlit UI      (Port 8501)
echo   - RAG/NLP:   Qdrant Vector DB + TextRank Fallback
echo ===================================================

REM 1. Kiem tra va khoi dong Ollama AI neu da cai dat
set OLLAMA_CMD=
where ollama >nul 2>nul
if %errorlevel% equ 0 (
    set OLLAMA_CMD=ollama
)
if "%OLLAMA_CMD%"=="" (
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
        set "OLLAMA_CMD=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
    )
)
if "%OLLAMA_CMD%"=="" (
    if exist "C:\Program Files\Ollama\ollama.exe" (
        set "OLLAMA_CMD=C:\Program Files\Ollama\ollama.exe"
    )
)

curl.exe -s -m 1 http://127.0.0.1:11434/api/tags >nul 2>nul
if %errorlevel% equ 0 (
    echo [*] May chu Ollama AI da san sang tren Port 11434.
    goto start_services
)

if not "%OLLAMA_CMD%"=="" (
    echo [*] Dang khoi chay ngam Ollama AI Server...
    start "Ollama AI Server (Qwen 3.5 9B)" /min "%OLLAMA_CMD%" serve
    ping -n 3 127.0.0.1 > nul
    goto start_services
)

echo [!] Chu y: May chua cai Ollama - He thong se tu dong dung TextRank NLP Engine [Zero-Crash Fallback].
echo     De cai dat Ollama va tai Qwen 3.5 9B, chay file setup-ollama.bat

:start_services
REM 2. Khoi dong Backend FastAPI
echo [*] Dang khoi dong Backend FastAPI [Port 8000]...
start "Backend FastAPI" cmd /c "start-backend.bat"
ping -n 4 127.0.0.1 > nul

REM 3. Khoi dong Frontend Streamlit
echo [*] Dang khoi dong Frontend Streamlit [Port 8501]...
start "Frontend Streamlit" cmd /c "start-frontend.bat"
ping -n 3 127.0.0.1 > nul

echo.
echo ===================================================
echo   He thong da khoi dong thanh cong!
echo   - Giao dien nguoi dung: http://localhost:8501
echo   - Tai lieu Swagger API: http://127.0.0.1:8000/docs
echo   - May chu AI Local:     http://127.0.0.1:11434 [Qwen 3.5 9B]
echo ===================================================
echo.
pause
