@echo off
cd /d "%~dp0"
title Cai dat Ollama va Tai Mo Hinh Qwen 3 14B
echo ===================================================
echo   TU DONG CAI DAT OLLAMA VA MO HINH QWEN 3 14B
echo ===================================================
echo.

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

echo [*] Dang tai va cai dat Ollama qua winget...
winget install Ollama.Ollama --accept-source-agreements --accept-package-agreements
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
    set "OLLAMA_CMD=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
) else if exist "C:\Program Files\Ollama\ollama.exe" (
    set "OLLAMA_CMD=C:\Program Files\Ollama\ollama.exe"
) else (
    set OLLAMA_CMD=ollama
)

:check_running
echo [*] Kiem tra may chu Ollama...
curl.exe -s -m 1 http://127.0.0.1:11434/api/tags >nul 2>nul
if %errorlevel% equ 0 goto pull_model

echo [*] Dang khoi chay ngam may chu Ollama...
start "" "%OLLAMA_CMD%" serve
timeout /t 3 /nobreak > nul

:pull_model
echo [*] Dang tai mo hinh Qwen 3 14B [qwen3:14b]...
"%OLLAMA_CMD%" pull qwen3:14b
if %errorlevel% neq 0 (
    echo [!] Khong the tai qwen3:14b, dang thu tai ban thay the qwen2.5:14b...
    "%OLLAMA_CMD%" pull qwen2.5:14b
)

echo.
echo ===================================================
echo   Hoan tat! Mo hinh Qwen 14B da san sang su dung!
echo ===================================================
pause
