import json
from typing import Optional, List, Any
from fastapi import APIRouter, HTTPException, Query, Response, UploadFile, File, Form
from pydantic import BaseModel
from backend.database import db
from backend.services.doc_parser import extract_text_from_upload, decode_base64_content
from backend.services.turnitin_service import check_turnitin_against_corpus
from backend.services.rag_service import rag_service
from backend.services.excel_service import build_grade_report_excel
from backend.services.ai_summary_service import generate_report_summary
import urllib.parse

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
        # Security: AI summary is strictly confidential to the supervisor/teacher
        if studentId and not teacherId:
            item["summary"] = ""
        else:
            item["summary"] = item.get("summary") or ""
        item["createdAt"] = str(item.get("created_at") or "")[:19]
        results.append(item)
    return results

@router.post("/api/topics/{topic_id}/reports/upload")
def upload_report_json(topic_id: str, payload: ReportUploadBody):
    student_id = payload.student_id or payload.studentId
    file_name = payload.file_name or payload.fileName or "report.docx"
    file_type = payload.file_type or payload.fileType or "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    raw_content = payload.file_content or payload.fileContent or ""

    if not student_id:
        raise HTTPException(status_code=400, detail="Thiếu studentId")

    # 1. Extract text using python-docx / PyMuPDF / pdfplumber
    extracted_text = extract_text_from_upload(file_name, raw_content)

    # 2. Automatically generate 10-20 line executive AI summary
    ai_summary = generate_report_summary(extracted_text, file_name)

    # 3. Check Turnitin similarity against existing topics & reports
    corpus = db.fetch_all("SELECT id, title, description, file_content FROM topics WHERE id != %s", (topic_id,))
    turnitin_result = check_turnitin_against_corpus(extracted_text, corpus)
    sim_score = turnitin_result.get("similarity_score", 0.0)

    # 4. Insert into topic_reports with extracted_text and summary
    report_id = db.execute_returning_id("""
        INSERT INTO topic_reports (topic_id, student_id, file_name, file_type, file_content, extracted_text, summary, status, attachments)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        topic_id, student_id, file_name, file_type, raw_content, extracted_text, ai_summary,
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
        "summary": ai_summary,
        "similarityScore": sim_score,
        "turnitin": turnitin_result
    }

@router.get("/api/reports/{report_id}/download")
def download_report_file(report_id: int):
    """Allows teachers and students to download the original uploaded document (.docx / .pdf)."""
    report = db.fetch_one("SELECT * FROM topic_reports WHERE id = %s", (report_id,))
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo")

    file_name = report.get("file_name") or f"report_{report_id}.docx"
    file_content = report.get("file_content") or ""
    
    file_bytes = decode_base64_content(file_content)
    if not file_bytes:
        # If raw text or plain string was stored
        file_bytes = file_content.encode("utf-8")

    # Determine media type
    if file_name.lower().endswith(".docx"):
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif file_name.lower().endswith(".doc"):
        media_type = "application/msword"
    elif file_name.lower().endswith(".pdf"):
        media_type = "application/pdf"
    elif file_name.lower().endswith(".odt"):
        media_type = "application/vnd.oasis.opendocument.text"
    else:
        media_type = report.get("file_type") or "application/octet-stream"

    encoded_filename = urllib.parse.quote(file_name)
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
    }
    return Response(content=file_bytes, media_type=media_type, headers=headers)

@router.post("/api/reports/{report_id}/summarize")
def re_summarize_report(report_id: int):
    """Regenerates or updates the AI summary for an existing report."""
    report = db.fetch_one("SELECT * FROM topic_reports WHERE id = %s", (report_id,))
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo")

    extracted_text = report.get("extracted_text") or ""
    file_name = report.get("file_name") or "report.docx"
    
    if not extracted_text:
        file_content = report.get("file_content") or ""
        extracted_text = extract_text_from_upload(file_name, file_content)

    new_summary = generate_report_summary(extracted_text, file_name)
    db.execute("UPDATE topic_reports SET summary = %s, updated_at = NOW() WHERE id = %s", (new_summary, report_id))

    return {
        "message": "Tạo lại tóm tắt báo cáo thành công",
        "reportId": report_id,
        "summary": new_summary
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
