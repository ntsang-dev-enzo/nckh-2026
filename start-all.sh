#!/bin/bash

echo "==================================================="
echo "  Dang khoi dong he thong TTTN:"
echo "  - Backend:  FastAPI      :8000"
echo "  - Frontend: Streamlit    :8501"
echo "  - RAG/AI:   LangChain + Qdrant"
echo "==================================================="

./start-backend.sh &
BACKEND_PID=$!

sleep 3

./start-frontend.sh &
FRONTEND_PID=$!

echo ""
echo "He thong da khoi dong!"
echo "Swagger API: http://127.0.0.1:8000/docs"
echo "Ung dung:    http://localhost:8501"
echo ""
echo "Nhan Ctrl+C de dung ca Backend va Frontend."

trap 'kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit' INT TERM
wait
