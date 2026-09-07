@echo off
title Frontend - Streamlit TTTN
echo ===================================================
echo   Khoi dong Frontend Streamlit tren Port 8501
echo   Truy cap: http://localhost:8501
echo ===================================================
python -m streamlit run frontend/app.py --server.port 8501
pause
