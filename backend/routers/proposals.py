import uuid
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database import db

router = APIRouter(prefix="/api/proposals", tags=["Proposals"])

class ProposalCreate(BaseModel):
    id: Optional[str] = None
    student_id: Optional[str] = None
    studentId: Optional[str] = None
    teacher_id: Optional[str] = None
    teacherId: Optional[str] = None
    topic_title: Optional[str] = None
    topicTitle: Optional[str] = None
    description: Optional[str] = ""
    status: Optional[str] = "Chờ duyệt"
    date: Optional[str] = None
    type: Optional[str] = "Luận văn"

class ProposalUpdate(BaseModel):
    status: Optional[str] = None

@router.get("")
def get_proposals(
    studentId: Optional[str] = None,
    teacherId: Optional[str] = None,
    status: Optional[str] = None
):
    query = """
        SELECT p.*, s.name AS student_name, s.email AS student_email, s.username AS student_username,
               t.name AS teacher_name, t.email AS teacher_email
        FROM proposals p
        LEFT JOIN users s ON p.student_id = s.id
        LEFT JOIN users t ON p.teacher_id = t.id
        WHERE 1=1
    """
    params = []
    if studentId:
        query += " AND p.student_id = %s"
        params.append(studentId)
    if teacherId:
        query += " AND p.teacher_id = %s"
        params.append(teacherId)
    if status:
        query += " AND p.status = %s"
        params.append(status)

    query += " ORDER BY p.id DESC"
    rows = db.fetch_all(query, tuple(params))
    
    results = []
    for r in rows:
        item = dict(r)
        item["studentId"] = item.get("student_id")
        item["teacherId"] = item.get("teacher_id")
        item["topicTitle"] = item.get("topic_title")
        item["studentName"] = item.get("student_name")
        item["studentUsername"] = item.get("student_username")
        item["teacherName"] = item.get("teacher_name")
        results.append(item)
    return results

@router.post("", status_code=201)
def create_proposal(payload: ProposalCreate):
    prop_id = payload.id or str(uuid.uuid4())[:8]
    student_id = payload.student_id or payload.studentId
    teacher_id = payload.teacher_id or payload.teacherId
    title = payload.topic_title or payload.topicTitle or "Đề tài đề xuất"
    date_str = payload.date or datetime.now().strftime("%d/%m/%Y")

    if not student_id or not teacher_id:
        raise HTTPException(status_code=400, detail="Thiếu studentId hoặc teacherId")

    db.execute("""
        INSERT INTO proposals (id, student_id, teacher_id, topic_title, description, status, date, type)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (prop_id, student_id, teacher_id, title, payload.description, payload.status or "Chờ duyệt", date_str, payload.type or "Luận văn"))

    # Notify teacher
    student = db.fetch_one("SELECT name FROM users WHERE id = %s", (student_id,))
    st_name = student.get("name") if student else student_id
    db.execute("""
        INSERT INTO notifications (user_id, title, message, type)
        VALUES (%s, %s, %s, 'info')
    """, (
        teacher_id,
        "Đề xuất đề tài mới từ sinh viên",
        f"Sinh viên {st_name} đã đề xuất đề tài mới: '{title}'."
    ))

    return {"message": "Gửi đề xuất thành công", "proposalId": prop_id}

@router.patch("/{proposal_id}")
def update_proposal_status(proposal_id: str, payload: ProposalUpdate):
    prop = db.fetch_one("SELECT * FROM proposals WHERE id = %s", (proposal_id,))
    if not prop:
        raise HTTPException(status_code=404, detail="Không tìm thấy đề xuất")

    new_status = payload.status
    if not new_status:
        raise HTTPException(status_code=400, detail="Thiếu trạng thái mới")

    db.execute("UPDATE proposals SET status = %s WHERE id = %s", (new_status, proposal_id))

    # If approved ('Đã duyệt'), automatically convert into an approved topic
    if new_status in ["Đã duyệt", "approved"]:
        topic_id = str(uuid.uuid4())[:8]
        teacher_id = prop.get("teacher_id")
        student_id = prop.get("student_id")
        title = prop.get("topic_title")
        desc = prop.get("description")

        # Create topic
        db.execute("""
            INSERT INTO topics (id, title, description, teacher_id, status, max_students, student_id, type)
            VALUES (%s, %s, %s, %s, 'approved', 1, %s, %s)
        """, (topic_id, title, desc, teacher_id, student_id, prop.get("type") or "Luận văn"))

        # Link to topic_students
        if student_id:
            try:
                db.execute("INSERT INTO topic_students (topic_id, student_id) VALUES (%s, %s)", (topic_id, student_id))
            except:
                pass

        # Send notification to student
        if student_id:
            db.execute("""
                INSERT INTO notifications (user_id, title, message, type)
                VALUES (%s, %s, %s, 'success')
            """, (
                student_id,
                "Đề xuất đề tài đã được duyệt!",
                f"Giảng viên đã duyệt đề xuất '{title}'. Đề tài đã được thêm vào danh sách chính thức."
            ))
    elif new_status in ["Từ chối", "rejected"]:
        student_id = prop.get("student_id")
        if student_id:
            db.execute("""
                INSERT INTO notifications (user_id, title, message, type)
                VALUES (%s, %s, %s, 'warning')
            """, (
                student_id,
                "Đề xuất đề tài bị từ chối",
                f"Đề xuất đề tài '{prop.get('topic_title')}' của bạn chưa được giảng viên phê duyệt."
            ))

    return {"message": "Cập nhật trạng thái đề xuất thành công"}
