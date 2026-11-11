from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import db
from backend.services.rag_service import rag_service
from backend.migrations.topic_embeddings import ensure_topic_embedding_column
from backend.migrations.chat_history_migration import ensure_chat_history_tables
from backend.routers import (
    auth,
    users,
    topics,
    reports,
    turnitin,
    proposals,
    grades,
    academic,
    system_config,
    notifications,
    chat
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[Backend] Initializing TTTN FastAPI server...")
    try:
        ensure_topic_embedding_column(db)
        ensure_chat_history_tables(db)
    except Exception as mig_err:
        logging.getLogger(__name__).warning(f"Migration note: {mig_err}")
    # Initialize DB connection check
    status = "PostgreSQL" if db.is_postgres else "SQLite (Fallback mode)"
    print(f"[Backend] Database Engine Active: {status}")
    # Initialize Qdrant RAG service check
    print(f"[Backend] Qdrant Status: {'Active' if rag_service.initialized else 'Offline/Fallback'}")
    if rag_service.initialized:
        import threading
        threading.Thread(target=rag_service.sync_corpus_into_qdrant, daemon=True).start()
    yield
    print("[Backend] Shutting down TTTN FastAPI server...")

app = FastAPI(
    title="TTTN Management System API",
    description="Hệ thống Quản lý Đề tài Tốt nghiệp - FastAPI Backend với RAG, Qdrant, PyMuPDF, python-docx, openpyxl và passlib[argon2]",
    version="2.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(topics.router)
app.include_router(reports.router)
app.include_router(turnitin.router)
app.include_router(proposals.router)
app.include_router(grades.router)
app.include_router(academic.router)
app.include_router(system_config.router)
app.include_router(notifications.router)
app.include_router(chat.router)

@app.get("/")
def root_status():
    return {
        "system": "TTTN Graduation Thesis Management System",
        "backend": "FastAPI (Python)",
        "database": "PostgreSQL" if db.is_postgres else "SQLite Fallback",
        "docs": "/docs",
        "version": "2.0.0",
        "status": "online"
    }

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "database_connected": True,
        "is_postgres": db.is_postgres,
        "rag_initialized": rag_service.initialized
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
