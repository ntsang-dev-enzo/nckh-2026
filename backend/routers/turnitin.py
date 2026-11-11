from typing import Optional, List, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database import db
from backend.services.turnitin_service import check_turnitin_against_corpus
from backend.services.doc_parser import extract_text_from_upload
from backend.services.rag_service import rag_service

router = APIRouter(tags=["AI & Turnitin"])

class TurnitinCheckRequest(BaseModel):
    text: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    fileName: Optional[str] = None
    fileContent: Optional[str] = None
    currentTopicId: Optional[str] = None

class RAGAskRequest(BaseModel):
    query: str
    topicId: Optional[str] = None
    userId: Optional[str] = None
    user_id: Optional[str] = None
    role: Optional[str] = None

@router.post("/api/check-turnitin")
def check_turnitin(payload: TurnitinCheckRequest):
    target_text = payload.text or ""
    if not target_text and payload.fileContent:
        target_text = extract_text_from_upload(payload.fileName or "doc.pdf", payload.fileContent)
    if not target_text:
        target_text = f"{payload.title or ''} {payload.description or ''}".strip()

    if not target_text:
        return {
            "similarityScore": 0.0,
            "highestMatch": None,
            "matchingSentences": [],
            "matches": []
        }

    # Fetch existing topics corpus
    query = "SELECT id, title, description, file_content FROM topics"
    params = []
    if payload.currentTopicId:
        query += " WHERE id != %s"
        params.append(payload.currentTopicId)

    corpus = db.fetch_all(query, tuple(params))
    result = check_turnitin_against_corpus(target_text, corpus)

    return {
        "similarityScore": result["similarity_score"],
        "highestMatch": result["highest_match"],
        "matchingSentences": result["matching_sentences"],
        "matches": result["matches"]
    }

@router.post("/api/rag/ask")
def ask_rag_assistant(payload: RAGAskRequest):
    if not payload.query or not payload.query.strip():
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")
    
    uid = payload.userId or payload.user_id
    res = rag_service.answer_query(
        query=payload.query.strip(),
        topic_id=payload.topicId,
        user_id=uid,
        user_role=payload.role
    )
    return res

@router.post("/api/rag/sync")
def sync_rag_corpus():
    """Đồng bộ lại toàn bộ kho đề tài và báo cáo sinh viên vào Qdrant."""
    import threading
    threading.Thread(target=rag_service.sync_corpus_into_qdrant, daemon=True).start()
    return {"message": "Đang đồng bộ dữ liệu vào Qdrant trong tiến trình ngầm."}
