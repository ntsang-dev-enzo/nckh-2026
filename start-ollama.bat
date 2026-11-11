@echo off
cd /d "%~dp0"
title Ollama AI Engine - Qwen 3 14B
echo ===================================================
echo   Kiem tra va Khoi dong May chu Ollama AI Local
echo   Mo hinh AI dung chung (Tom tat + RAG): Qwen 3 14B [qwen3:14b]
echo ===================================================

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

if not "%OLLAMA_CMD%"=="" goto check_running

echo [CANH BAO] Chua tim thay Ollama tren may tinh!
echo.
echo - Tinh nang tom tat van hoat dong qua bo du phong TextRank NLP Engine [GPU/CPU].
echo - De kich hoat mo hinh Qwen 3 14B:
echo     1. Chay file: setup-ollama.bat
echo     2. Hoac chay lenh: winget install Ollama.Ollama
echo     3. Hoac tai tai: https://ollama.com/download/windows
echo.
pause
exit /b 1

:check_running
curl.exe -s -m 1 http://127.0.0.1:11434/api/tags >nul 2>nul
if %errorlevel% equ 0 (
    echo [*] May chu Ollama da dang chay tren http://127.0.0.1:11434
    echo [*] San sang phuc vu mo hinh qwen3:14b (Tom tat & Box Chat RAG)
    goto done
)

echo [*] Dang khoi chay may chu Ollama tai port 11434...
"%OLLAMA_CMD%" serve

:done
pause
