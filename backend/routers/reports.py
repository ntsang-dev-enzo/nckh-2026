import json
import threading
import logging
import urllib.parse
from typing import Optional, List, Any

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel
from backend.database import db
from backend.services.doc_parser import extract_text_from_upload, decode_base64_content
from backend.services.rag_service import rag_service
from backend.services.excel_service import build_grade_report_excel
from backend.services.ai_summary_service import generate_report_summary

router = APIRouter(tags=["Reports"])
logger = logging.getLogger("reports")


# ── Pydantic models ────────────────────────────────────────────────────────────

class ReportUploadBody(BaseModel):
    student_id: Optional[str] = None
    studentId:  Optional[str] = None
    file_name:  Optional[str] = None
    fileName:   Optional[str] = None
    file_type:  Optional[str] = None
    fileType:   Optional[str] = None
    file_content: Optional[str] = None
    fileContent:  Optional[str] = None
    status:      Optional[str] = "uploaded"
    attachments: Optional[List[Any]] = []

class ReportPatchBody(BaseModel):
    grade:    Optional[float] = None
    comments: Optional[str]   = None
    status:   Optional[str]   = None

class TeacherUploadBody(BaseModel):
    teacherId:   str
    fileName:    str
    fileType:    Optional[str] = "application/octet-stream"
    fileContent: str                   # base64-encoded bytes
    noteToSelf:  Optional[str] = ""    # giảng viên ghi chú mục đích upload


# ── Background worker ──────────────────────────────────────────────────────────

def _async_ai_summary_and_index(
    report_id: int, extracted_text: str, file_name: str, topic_id: str, student_id: str
):
    """
    Tiến trình xử lý ngầm:
    1. Gọi AI Qwen 3.5 9B (hoặc TextRank fallback) sinh tóm tắt 5 mục.
    2. Cập nhật tóm tắt vào CSDL.
    3. Lập chỉ mục vào Qdrant Vector DB cho RAG Chatbot.
    """
    try:
        if extracted_text and len(extracted_text.strip()) > 30:
            summary = generate_report_summary(extracted_text, file_name)
            if summary:
                db.execute(
                    "UPDATE topic_reports SET summary = %s, updated_at = NOW() WHERE id = %s",
                    (summary, report_id),
                )
        try:
            rag_service.index_document(
                doc_id=f"report_{report_id}",
                text=extracted_text,
                metadata={"topic_id": topic_id, "student_id": student_id, "file_name": file_name},
            )
        except Exception as rag_err:
            logger.warning(f"Qdrant RAG index note for report {report_id}: {rag_err}")
    except Exception as e:
        logger.error(f"Lỗi AI tóm tắt ngầm cho báo cáo {report_id}: {e}")


# ══════════════════════════════════════════════════════════════════════════════
#  STATIC ROUTES — phải đứng TRƯỚC route động  /{report_id}
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/api/reports")
def get_reports(
    topicId:   Optional[str] = None,
    studentId: Optional[str] = None,
    teacherId: Optional[str] = None,
):
    query = """
        SELECT r.*, t.title AS topic_title, t.semester, t.type AS topic_type,
               u.name  AS student_name, u.email AS student_email,
               tu.name AS teacher_name, tu.id   AS teacher_id
        FROM topic_reports r
        LEFT JOIN topics t  ON r.topic_id  = t.id
        LEFT JOIN users  u  ON r.student_id = u.id
        LEFT JOIN users  tu ON t.teacher_id = tu.id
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
        item["topicId"]     = item.get("topic_id")
        item["studentId"]   = item.get("student_id")
        item["fileName"]    = item.get("file_name")
        item["fileType"]    = item.get("file_type")
        item["topicTitle"]  = item.get("topic_title")
        item["studentName"] = item.get("student_name")
        item["teacherName"] = item.get("teacher_name")
        item["semester"]    = item.get("semester")  or "Chưa phân kỳ"
        item["topicType"]   = item.get("topic_type") or "Khóa luận tốt nghiệp"
        # Summary chỉ trả về cho giảng viên
        item["summary"] = "" if (studentId and not teacherId) else (item.get("summary") or "")
        item["createdAt"] = str(item.get("created_at") or "")[:19]
        results.append(item)
    return results


import threading
import logging

logger = logging.getLogger("reports")

def _async_ai_summary_and_index(report_id: int, extracted_text: str, file_name: str, topic_id: str, student_id: str):
    """
    Tiến trình xử lý ngầm (Asynchronous Worker) tại máy chủ:
    1. Tự động gọi mô hình AI Ollama Qwen 3 14B để sinh bản tóm tắt chi tiết, chuyên sâu 5 mục.
    2. Cập nhật kết quả tóm tắt vào CSDL (bảng topic_reports).
    3. Lập chỉ mục tài liệu vào Qdrant Vector Database với đầy đủ phân quyền student_id & teacher_id.
    """
    try:
        summary = ""
        if extracted_text and len(extracted_text.strip()) > 30:
            summary = generate_report_summary(extracted_text, file_name)
            if summary:
                db.execute(
                    "UPDATE topic_reports SET summary = %s, updated_at = NOW() WHERE id = %s",
                    (summary, report_id)
                )

        # Lấy teacher_id từ bảng topics để phân quyền cho Giảng viên hướng dẫn
        teacher_id = ""
        topic_title = ""
        try:
            top_row = db.fetch_one("SELECT teacher_id, title FROM topics WHERE id = %s", (topic_id,))
            if top_row:
                teacher_id = str(top_row.get("teacher_id") or "")
                topic_title = top_row.get("title") or ""
        except Exception:
            pass

        # Index vào Qdrant RAG
        try:
            full_index_text = extracted_text
            if summary:
                full_index_text = f"TÓM TẮT ĐỒ ÁN:\n{summary}\n\nNỘI DUNG TOÀN VĂN BÁO CÁO:\n{extracted_text}"

            rag_service.index_document(
                doc_id=f"report_{report_id}",
                text=full_index_text,
                metadata={
                    "report_id": report_id,
                    "topic_id": str(topic_id),
                    "student_id": str(student_id),
                    "teacher_id": teacher_id,
                    "file_name": file_name,
                    "title": topic_title or file_name,
                    "doc_type": "student_report",
                    "is_public": False,
                    "is_confidential_teacher": False
                }
            )
        except Exception as rag_err:
            logger.warning(f"Qdrant RAG index note for report {report_id}: {rag_err}")
    except Exception as e:
        logger.error(f"Lỗi khi AI phân tích tóm tắt ngầm cho báo cáo {report_id}: {e}")

@router.post("/api/topics/{topic_id}/reports/upload")
def upload_report_json(
    topic_id: str,
    payload: ReportUploadBody,
    sync: bool = Query(False, description="Tùy chọn chờ tóm tắt đồng bộ (mặc định False = chạy ngầm)")
):
    student_id = payload.student_id or payload.studentId
    file_name = payload.file_name or payload.fileName or "report.docx"
    file_type = payload.file_type or payload.fileType or "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    raw_content = payload.file_content or payload.fileContent or ""

    if not student_id:
        raise HTTPException(status_code=400, detail="Thiếu studentId")

    # 1. Trích xuất văn bản từ file tải lên (DOCX, PDF, ODT)
    extracted_text = extract_text_from_upload(file_name, raw_content)

    # 2. Xử lý đồng bộ hoặc chạy ngầm (asynchronous background)
    ai_summary = ""
    if sync:
        ai_summary = generate_report_summary(extracted_text, file_name)

    # 3. Lưu bản ghi nộp báo cáo vào topic_reports (sinh viên nộp thành công ngay lập tức)
    report_id = db.execute_returning_id("""
        INSERT INTO topic_reports (topic_id, student_id, file_name, file_type, file_content, extracted_text, summary, status, attachments)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        topic_id, student_id, file_name, file_type, raw_content, extracted_text, ai_summary,
        payload.status or "uploaded", json.dumps(payload.attachments or [])
    ))

    # 4. Kích hoạt luồng chạy ngầm trên server (nếu không yêu cầu sync)
    if not sync:
        worker_thread = threading.Thread(
            target=_async_ai_summary_and_index,
            args=(report_id, extracted_text, file_name, topic_id, student_id),
            daemon=True
        )
        worker_thread.start()
    else:
        try:
            top_row = db.fetch_one("SELECT teacher_id, title FROM topics WHERE id = %s", (topic_id,))
            teacher_id = str(top_row.get("teacher_id") or "") if top_row else ""
            topic_title = top_row.get("title") if top_row else ""
            full_idx_text = extracted_text
            if ai_summary:
                full_idx_text = f"TÓM TẮT ĐỒ ÁN:\n{ai_summary}\n\nNỘI DUNG TOÀN VĂN BÁO CÁO:\n{extracted_text}"
            rag_service.index_document(
                doc_id=f"report_{report_id}",
                text=full_idx_text,
                metadata={
                    "report_id": report_id,
                    "topic_id": str(topic_id),
                    "student_id": str(student_id),
                    "teacher_id": teacher_id,
                    "file_name": file_name,
                    "title": topic_title or file_name,
                    "doc_type": "student_report",
                    "is_public": False,
                    "is_confidential_teacher": False
                }
            )
        except Exception:
            pass

    return {
        "message": "Nộp báo cáo thành công! AI đang tự động phân tích và tóm tắt ngầm ở server.",
        "reportId": report_id,
        "extractedTextLength": len(extracted_text),
        "summary": ai_summary,
        "similarityScore": 0.0,
        "status": "processing" if not sync else "completed",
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
    total_topics  = db.fetch_one("SELECT COUNT(*) AS c FROM topics")["c"]
    total_reports = db.fetch_one("SELECT COUNT(*) AS c FROM topic_reports")["c"]
    graded_reports = db.fetch_one(
        "SELECT COUNT(*) AS c FROM topic_reports WHERE grade IS NOT NULL"
    )["c"]
    avg_row   = db.fetch_one("SELECT AVG(grade) AS a FROM topic_reports WHERE grade IS NOT NULL")
    avg_grade = round(float(avg_row["a"] or 0), 2) if avg_row and avg_row["a"] else 0.0
    return {
        "totalTopics":   total_topics,
        "totalReports":  total_reports,
        "gradedReports": graded_reports,
        "averageGrade":  avg_grade,
    }


@router.get("/api/reports/export-excel")
def export_reports_excel(teacherId: Optional[str] = None, semester: Optional[str] = None):
    query = """
        SELECT r.id, r.grade, r.comments, r.created_at,
               t.id AS topic_id, t.title AS topic_title, t.semester, t.type AS topic_type,
               u.name AS student_name, tu.name AS teacher_name
        FROM topic_reports r
        JOIN  topics t  ON r.topic_id  = t.id
        LEFT JOIN users u  ON r.student_id = u.id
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
        headers={"Content-Disposition": "attachment; filename=BangDiem_DeTai.xlsx"},
    )


@router.post("/api/reports/teacher-upload")
def teacher_upload_for_summary(
    payload: TeacherUploadBody,
    sync: bool = Query(False, description="Chờ AI tóm tắt đồng bộ (mặc định: chạy ngầm)"),
):
    """
    Giảng viên tự tải file (.docx / .pdf / .odt) lên để AI phân tích độc lập.
    Lưu với topic_id = NULL, student_id = teacherId, status = 'teacher_upload'.
    """
    file_name = payload.fileName or "teacher_upload.docx"
    file_type = payload.fileType or "application/octet-stream"
    extracted_text = extract_text_from_upload(file_name, payload.fileContent)

    ai_summary = ""
    if sync and extracted_text:
        ai_summary = generate_report_summary(extracted_text, file_name)

    report_id = db.execute_returning_id(
        """
        INSERT INTO topic_reports
            (topic_id, student_id, file_name, file_type, file_content,
             extracted_text, summary, status, attachments, comments)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            None, payload.teacherId, file_name, file_type, payload.fileContent,
            extracted_text, ai_summary, "teacher_upload", "[]", payload.noteToSelf or "",
        ),
    )

    if not sync:
        threading.Thread(
            target=_async_ai_summary_and_index,
            args=(report_id, extracted_text, file_name, "teacher_upload", payload.teacherId),
            daemon=True,
        ).start()
    else:
        try:
            rag_service.index_document(
                doc_id=f"report_{report_id}",
                text=extracted_text,
                metadata={"teacher_id": payload.teacherId, "file_name": file_name},
            )
        except Exception:
            pass

    return {
        "message": "Tải lên thành công! AI đang phân tích và sinh tóm tắt.",
        "reportId": report_id,
        "extractedTextLength": len(extracted_text),
        "summary": ai_summary,
        "status": "processing" if not sync else "completed",
    }


@router.post("/api/topics/{topic_id}/reports/upload")
def upload_report_json(
    topic_id: str,
    payload:  ReportUploadBody,
    sync: bool = Query(False, description="Chờ tóm tắt đồng bộ (mặc định: chạy ngầm)"),
):
    student_id   = payload.student_id or payload.studentId
    file_name    = payload.file_name  or payload.fileName  or "report.docx"
    file_type    = payload.file_type  or payload.fileType  or \
                   "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    raw_content  = payload.file_content or payload.fileContent or ""

    if not student_id:
        raise HTTPException(status_code=400, detail="Thiếu studentId")

    extracted_text = extract_text_from_upload(file_name, raw_content)

    ai_summary = ""
    if sync:
        ai_summary = generate_report_summary(extracted_text, file_name)

    report_id = db.execute_returning_id(
        """
        INSERT INTO topic_reports
            (topic_id, student_id, file_name, file_type, file_content,
             extracted_text, summary, status, attachments)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            topic_id, student_id, file_name, file_type, raw_content,
            extracted_text, ai_summary, payload.status or "uploaded",
            json.dumps(payload.attachments or []),
        ),
    )

    if not sync:
        threading.Thread(
            target=_async_ai_summary_and_index,
            args=(report_id, extracted_text, file_name, topic_id, student_id),
            daemon=True,
        ).start()
    else:
        try:
            rag_service.index_document(
                doc_id=f"report_{report_id}",
                text=extracted_text,
                metadata={"topic_id": topic_id, "student_id": student_id, "file_name": file_name},
            )
        except Exception:
            pass

    return {
        "message": "Nộp báo cáo thành công! AI đang tự động phân tích và tóm tắt ngầm.",
        "reportId": report_id,
        "extractedTextLength": len(extracted_text),
        "summary": ai_summary,
        "similarityScore": 0.0,
        "status": "processing" if not sync else "completed",
    }


# ══════════════════════════════════════════════════════════════════════════════
#  DYNAMIC ROUTES  /{report_id}  — phải đứng SAU tất cả route tĩnh
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/api/reports/{report_id}/download")
def download_report_file(report_id: int):
    """Giảng viên / sinh viên tải file gốc (.docx / .pdf / .odt)."""
    report = db.fetch_one("SELECT * FROM topic_reports WHERE id = %s", (report_id,))
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo")

    file_name    = report.get("file_name") or f"report_{report_id}.docx"
    file_content = report.get("file_content") or ""
    file_bytes   = decode_base64_content(file_content) or file_content.encode("utf-8")

    fn_lower = file_name.lower()
    if fn_lower.endswith(".docx"):
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif fn_lower.endswith(".doc"):
        media_type = "application/msword"
    elif fn_lower.endswith(".pdf"):
        media_type = "application/pdf"
    elif fn_lower.endswith(".odt"):
        media_type = "application/vnd.oasis.opendocument.text"
    else:
        media_type = report.get("file_type") or "application/octet-stream"

    encoded = urllib.parse.quote(file_name)
    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded}"},
    )


@router.post("/api/reports/{report_id}/summarize")
def re_summarize_report(report_id: int):
    """Tạo lại tóm tắt AI cho báo cáo đã tồn tại."""
    report = db.fetch_one("SELECT * FROM topic_reports WHERE id = %s", (report_id,))
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo")

    extracted_text = report.get("extracted_text") or ""
    file_name      = report.get("file_name") or "report.docx"
    if not extracted_text:
        extracted_text = extract_text_from_upload(file_name, report.get("file_content") or "")

    new_summary = generate_report_summary(extracted_text, file_name)
    db.execute(
        "UPDATE topic_reports SET summary = %s, updated_at = NOW() WHERE id = %s",
        (new_summary, report_id),
    )
    return {"message": "Tạo lại tóm tắt thành công", "reportId": report_id, "summary": new_summary}


@router.patch("/api/reports/{report_id}")
def update_report(report_id: int, payload: ReportPatchBody):
    report = db.fetch_one("SELECT * FROM topic_reports WHERE id = %s", (report_id,))
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo")

    updates, params = [], []
    if payload.grade    is not None: updates.append("grade = %s");    params.append(payload.grade)
    if payload.comments is not None: updates.append("comments = %s"); params.append(payload.comments)
    if payload.status   is not None: updates.append("status = %s");   params.append(payload.status)

    if updates:
        sql = f"UPDATE topic_reports SET {', '.join(updates)}, updated_at = NOW() WHERE id = %s"
        params.append(report_id)
        db.execute(sql, tuple(params))

    return {"message": "Cập nhật đánh giá báo cáo thành công"}
