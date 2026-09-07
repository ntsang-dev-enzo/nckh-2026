import json
from typing import Optional, List, Any
from fastapi import APIRouter, HTTPException, Query, Response, UploadFile, File, Form
from pydantic import BaseModel
from backend.database import db
from backend.services.doc_parser import extract_text_from_upload
from backend.services.turnitin_service import check_turnitin_against_corpus
from backend.services.rag_service import rag_service
from backend.services.excel_service import build_grade_report_excel

router = APIRouter(tags=["Reports"])

class ReportUploadBody(BaseModel):
    student_id: Optional[str] = None
    studentId: Optional[str] = None
    file_name: Optional[str] = None
    fileName: Optional[str] = None
    file_type: Optional[str] = None
    fileType: Optional[str] = None
    file_content: Optional[str] = None
    fileContent: Optional[str] = None
    status: Optional[str] = "uploaded"
    attachments: Optional[List[Any]] = []

class ReportPatchBody(BaseModel):
    grade: Optional[float] = None
    comments: Optional[str] = None
    status: Optional[str] = None

@router.get("/api/reports")
def get_reports(
    topicId: Optional[str] = None,
    studentId: Optional[str] = None,
    teacherId: Optional[str] = None
):
    query = """
        SELECT r.*, t.title AS topic_title, t.semester, u.name AS student_name, u.email AS student_email,
               tu.name AS teacher_name, tu.id AS teacher_id
        FROM topic_reports r
        LEFT JOIN topics t ON r.topic_id = t.id
        LEFT JOIN users u ON r.student_id = u.id
        LEFT JOIN users tu ON t.teacher_id = tu.id
        WHERE 1=1
    """
    params = []
    if topicId:
        query += " AND r.topic_id = %s"
        params.append(topicId)
    if studentId:
        query += " AND r.student_id = %s"
        params.append(studentId)
    if teacherId:
        query += " AND t.teacher_id = %s"
        params.append(teacherId)

    query += " ORDER BY r.id DESC"
    rows = db.fetch_all(query, tuple(params))
    
    results = []
    for r in rows:
        item = dict(r)
        item["topicId"] = item.get("topic_id")
        item["studentId"] = item.get("student_id")
        item["fileName"] = item.get("file_name")
        item["fileType"] = item.get("file_type")
        item["topicTitle"] = item.get("topic_title")
        item["studentName"] = item.get("student_name")
        item["teacherName"] = item.get("teacher_name")
        item["createdAt"] = str(item.get("created_at") or "")[:19]
        results.append(item)
    return results

@router.post("/api/topics/{topic_id}/reports/upload")
def upload_report_json(topic_id: str, payload: ReportUploadBody):
    student_id = payload.student_id or payload.studentId
    file_name = payload.file_name or payload.fileName or "report.pdf"
    file_type = payload.file_type or payload.fileType or "application/pdf"
    raw_content = payload.file_content or payload.fileContent or ""

    if not student_id:
        raise HTTPException(status_code=400, detail="Thiếu studentId")

    # 1. Extract text using PyMuPDF / pdfplumber / python-docx
    extracted_text = extract_text_from_upload(file_name, raw_content)

    # 2. Check Turnitin similarity against existing topics & reports
    corpus = db.fetch_all("SELECT id, title, description, file_content FROM topics WHERE id != %s", (topic_id,))
    turnitin_result = check_turnitin_against_corpus(extracted_text, corpus)
    sim_score = turnitin_result.get("similarity_score", 0.0)

    # 3. Index into Qdrant via LangChain RAG service
    report_id = db.execute_returning_id("""
        INSERT INTO topic_reports (topic_id, student_id, file_name, file_type, file_content, extracted_text, status, attachments)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        topic_id, student_id, file_name, file_type, raw_content, extracted_text,
        payload.status or "uploaded", json.dumps(payload.attachments or [])
    ))

    # Async / background Qdrant indexing
    rag_service.index_document(
        doc_id=f"report_{report_id}",
        text=extracted_text,
        metadata={"topic_id": topic_id, "student_id": student_id, "file_name": file_name}
    )

    # Update topic similarity score if higher
    db.execute("UPDATE topics SET similarity_score = %s WHERE id = %s", (sim_score, topic_id))

    return {
        "message": "Nộp báo cáo thành công",
        "reportId": report_id,
        "extractedTextLength": len(extracted_text),
        "similarityScore": sim_score,
        "turnitin": turnitin_result
    }

@router.patch("/api/reports/{report_id}")
def update_report(report_id: int, payload: ReportPatchBody):
    report = db.fetch_one("SELECT * FROM topic_reports WHERE id = %s", (report_id,))
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo")

    updates = []
    params = []
    if payload.grade is not None:
        updates.append("grade = %s")
        params.append(payload.grade)
    if payload.comments is not None:
        updates.append("comments = %s")
        params.append(payload.comments)
    if payload.status is not None:
        updates.append("status = %s")
        params.append(payload.status)

    if updates:
        sql = f"UPDATE topic_reports SET {', '.join(updates)}, updated_at = NOW() WHERE id = %s"
        params.append(report_id)
        db.execute(sql, tuple(params))

    return {"message": "Cập nhật đánh giá báo cáo thành công"}

@router.get("/api/reports/statistics")
def get_report_statistics():
    total_topics = db.fetch_one("SELECT COUNT(*) AS c FROM topics")["c"]
    total_reports = db.fetch_one("SELECT COUNT(*) AS c FROM topic_reports")["c"]
    graded_reports = db.fetch_one("SELECT COUNT(*) AS c FROM topic_reports WHERE grade IS NOT NULL")["c"]
    avg_grade_row = db.fetch_one("SELECT AVG(grade) AS a FROM topic_reports WHERE grade IS NOT NULL")
    avg_grade = round(float(avg_grade_row["a"] or 0), 2) if avg_grade_row and avg_grade_row["a"] else 0.0

    return {
        "totalTopics": total_topics,
        "totalReports": total_reports,
        "gradedReports": graded_reports,
        "averageGrade": avg_grade
    }

@router.get("/api/reports/export-excel")
def export_reports_excel(teacherId: Optional[str] = None, semester: Optional[str] = None):
    query = """
        SELECT r.id, r.grade, r.comments, r.created_at,
               t.id AS topic_id, t.title AS topic_title, t.semester,
               u.name AS student_name, tu.name AS teacher_name
        FROM topic_reports r
        JOIN topics t ON r.topic_id = t.id
        LEFT JOIN users u ON r.student_id = u.id
        LEFT JOIN users tu ON t.teacher_id = tu.id
        WHERE 1=1
    """
    params = []
    if teacherId:
        query += " AND t.teacher_id = %s"
        params.append(teacherId)
    if semester:
        query += " AND t.semester = %s"
        params.append(semester)

    query += " ORDER BY t.id, r.created_at DESC"
    rows = db.fetch_all(query, tuple(params))

    excel_bytes = build_grade_report_excel(rows)
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=BangDiem_DeTai.xlsx"}
    )
