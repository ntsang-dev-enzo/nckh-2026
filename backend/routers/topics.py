import json
import uuid
import logging
from typing import Optional, List, Any, Dict
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from backend.database import db
from backend.repositories.topic_repository import TopicRepository
from backend.schemas.topic_similarity import TopicSimilarityRequest, TopicSimilarityResponse
from backend.services.topic_embedding_service import EmbeddingUnavailableError, topic_embedding_service
from backend.services.topic_similarity_service import TopicSimilarityService

router = APIRouter(prefix="/api/topics", tags=["Topics"])
logger = logging.getLogger(__name__)
topic_similarity_service = TopicSimilarityService(TopicRepository(db), topic_embedding_service)


@router.post("/similar", response_model=TopicSimilarityResponse)
def find_similar_topics(payload: TopicSimilarityRequest):
    try:
        return topic_similarity_service.find_similar(payload.title, payload.description)
    except EmbeddingUnavailableError as exc:
        logger.exception("Topic embedding failed")
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Topic similarity lookup failed")
        raise HTTPException(
            status_code=503,
            detail="Chưa thể kiểm tra đề tài tương tự lúc này. Vui lòng thử lại sau; bạn vẫn có thể gửi đề xuất.",
        ) from exc

class TopicCreate(BaseModel):
    id: Optional[str] = None
    title: str
    description: Optional[str] = ""
    teacher_id: Optional[str] = None
    teacherId: Optional[str] = None
    status: Optional[str] = "approved"
    semester_id: Optional[str] = None
    semesterId: Optional[str] = None
    semester: Optional[str] = None
    max_students: Optional[int] = 1
    maxStudents: Optional[int] = 1
    department: Optional[str] = None
    date: Optional[str] = None
    type: Optional[str] = "Luận văn"
    tasks: Optional[List[Any]] = []
    students: Optional[List[str]] = []
    file_content: Optional[str] = None
    similarity_score: Optional[float] = 0.0

class TopicUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    teacher_id: Optional[str] = None
    teacherId: Optional[str] = None
    status: Optional[str] = None
    semester_id: Optional[str] = None
    semesterId: Optional[str] = None
    semester: Optional[str] = None
    max_students: Optional[int] = None
    maxStudents: Optional[int] = None
    department: Optional[str] = None
    date: Optional[str] = None
    type: Optional[str] = None
    tasks: Optional[List[Any]] = None
    students: Optional[List[str]] = None
    file_content: Optional[str] = None
    similarity_score: Optional[float] = None

class RegisterRequest(BaseModel):
    student_id: Optional[str] = None
    studentId: Optional[str] = None

def format_topic_row(topic: dict) -> dict:
    t = dict(topic)
    t.pop("topic_embedding", None)  # Internal cache must not inflate existing topic responses.
    t_id = str(t["id"])
    
    # Parse tasks JSON if string
    tasks_val = t.get("tasks")
    if isinstance(tasks_val, str):
        try:
            t["tasks"] = json.loads(tasks_val)
        except:
            t["tasks"] = []
    elif tasks_val is None:
        t["tasks"] = []

    # Get registered students
    student_rows = db.fetch_all("""
        SELECT u.id, u.username, u.name, u.email, u.class_id, ts.status
        FROM topic_students ts
        JOIN users u ON ts.student_id = u.id
        WHERE ts.topic_id = %s
    """, (t_id,))

    students_list = []
    for s in student_rows:
        students_list.append({
            "id": s["id"],
            "username": s["username"],
            "name": s["name"],
            "email": s["email"],
            "classId": s.get("class_id"),
            "status": s.get("status") or "pending",
            "registeredAt": str(s.get("created_at") or "")
        })
    
    t["students"] = students_list
    t["studentIds"] = [s["id"] for s in students_list]
    t["currentStudents"] = len(students_list)
    t["teacherId"] = t.get("teacher_id")
    t["teacherName"] = t.get("teacher_name") or ""
    t["semesterId"] = t.get("semester_id")
    t["maxStudents"] = t.get("max_students") or 1
    t["similarityScore"] = float(t.get("similarity_score") or 0.0)
    return t

@router.get("")
def get_topics(
    teacherId: Optional[str] = None,
    studentId: Optional[str] = None,
    semesterId: Optional[str] = None,
    status: Optional[str] = None,
    department: Optional[str] = None
):
    query = """
        SELECT t.*, u.name AS teacher_name, u.email AS teacher_email
        FROM topics t
        LEFT JOIN users u ON t.teacher_id = u.id
        WHERE 1=1
    """
    params = []

    if teacherId:
        query += " AND t.teacher_id = %s"
        params.append(teacherId)
    if semesterId:
        query += " AND (t.semester_id = %s OR t.semester = %s)"
        params.append(semesterId)
        params.append(semesterId)
    if status:
        query += " AND t.status = %s"
        params.append(status)
    if department:
        query += " AND t.department = %s"
        params.append(department)

    query += " ORDER BY t.id DESC"
    rows = db.fetch_all(query, tuple(params))
    results = [format_topic_row(r) for r in rows]

    # If filtered by studentId, keep only topics where student is in students list
    if studentId:
        results = [r for r in results if studentId in r["studentIds"]]

    return results

@router.get("/waiting")
def get_waiting_topics():
    rows = db.fetch_all("""
        SELECT t.*, u.name AS teacher_name, u.email AS teacher_email
        FROM topics t
        LEFT JOIN users u ON t.teacher_id = u.id
        WHERE t.status = 'pending'
        ORDER BY t.id DESC
    """)
    return [format_topic_row(r) for r in rows]

@router.get("/{topic_id}")
def get_topic(topic_id: str):
    row = db.fetch_one("""
        SELECT t.*, u.name AS teacher_name, u.email AS teacher_email
        FROM topics t
        LEFT JOIN users u ON t.teacher_id = u.id
        WHERE t.id = %s
    """, (topic_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy đề tài")
    return format_topic_row(row)

@router.post("", status_code=201)
def create_topic(payload: TopicCreate):
    topic_id = payload.id or str(uuid.uuid4())[:8]
    teacher_id = payload.teacher_id or payload.teacherId
    semester_id = payload.semester_id or payload.semesterId
    max_st = payload.max_students or payload.maxStudents or 1
    tasks_json = json.dumps(payload.tasks or [])

    db.execute("""
        INSERT INTO topics (id, title, description, teacher_id, status, semester_id, semester, max_students, department, date, type, tasks, file_content, similarity_score)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        topic_id, payload.title, payload.description, teacher_id, payload.status or "approved",
        semester_id, payload.semester, max_st, payload.department, payload.date, payload.type,
        tasks_json, payload.file_content, payload.similarity_score or 0.0
    ))

    # Insert students if provided
    if payload.students:
        for sid in payload.students:
            try:
                db.execute("INSERT INTO topic_students (topic_id, student_id) VALUES (%s, %s)", (topic_id, sid))
            except:
                pass

    return get_topic(topic_id)

@router.patch("/{topic_id}")
def update_topic(topic_id: str, payload: TopicUpdate):
    topic = db.fetch_one("SELECT * FROM topics WHERE id = %s", (topic_id,))
    if not topic:
        raise HTTPException(status_code=404, detail="Không tìm thấy đề tài")

    updates = []
    params = []

    if payload.title is not None:
        updates.append("title = %s")
        params.append(payload.title)
    if payload.description is not None:
        updates.append("description = %s")
        params.append(payload.description)
    
    teacher_id = payload.teacher_id or payload.teacherId
    if teacher_id is not None:
        updates.append("teacher_id = %s")
        params.append(teacher_id)

    if payload.status is not None:
        updates.append("status = %s")
        params.append(payload.status)

    semester_id = payload.semester_id or payload.semesterId
    if semester_id is not None:
        updates.append("semester_id = %s")
        params.append(semester_id)

    if payload.semester is not None:
        updates.append("semester = %s")
        params.append(payload.semester)

    max_st = payload.max_students or payload.maxStudents
    if max_st is not None:
        updates.append("max_students = %s")
        params.append(max_st)

    if payload.department is not None:
        updates.append("department = %s")
        params.append(payload.department)

    if payload.date is not None:
        updates.append("date = %s")
        params.append(payload.date)

    if payload.type is not None:
        updates.append("type = %s")
        params.append(payload.type)

    if payload.tasks is not None:
        updates.append("tasks = %s")
        params.append(json.dumps(payload.tasks))

    if payload.file_content is not None:
        updates.append("file_content = %s")
        params.append(payload.file_content)

    if payload.similarity_score is not None:
        updates.append("similarity_score = %s")
        params.append(payload.similarity_score)

    if updates:
        sql = f"UPDATE topics SET {', '.join(updates)} WHERE id = %s"
        params.append(topic_id)
        db.execute(sql, tuple(params))

    # Update students if explicitly provided
    if payload.students is not None:
        db.execute("DELETE FROM topic_students WHERE topic_id = %s", (topic_id,))
        for sid in payload.students:
            try:
                db.execute("INSERT INTO topic_students (topic_id, student_id) VALUES (%s, %s)", (topic_id, sid))
            except:
                pass

    return get_topic(topic_id)

@router.delete("/{topic_id}")
def delete_topic(topic_id: str):
    db.execute("DELETE FROM topic_students WHERE topic_id = %s", (topic_id,))
    affected = db.execute("DELETE FROM topics WHERE id = %s", (topic_id,))
    if affected == 0:
        raise HTTPException(status_code=404, detail="Không tìm thấy đề tài")
    return {"message": "Xóa đề tài thành công"}

@router.post("/{topic_id}/register")
def register_topic(topic_id: str, payload: RegisterRequest):
    student_id = payload.student_id or payload.studentId
    if not student_id:
        raise HTTPException(status_code=400, detail="Thiếu mã sinh viên")

    topic = db.fetch_one("SELECT * FROM topics WHERE id = %s", (topic_id,))
    if not topic:
        raise HTTPException(status_code=404, detail="Không tìm thấy đề tài")

    # Check student existence
    student = db.fetch_one("SELECT * FROM users WHERE id = %s AND role = 'student'", (student_id,))
    if not student:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    # Check deadline from system_config
    cfg = db.fetch_one("SELECT * FROM system_config LIMIT 1")
    if cfg and cfg.get("register_deadline"):
        from datetime import date
        today = date.today()
        dl = cfg.get("register_deadline")
        if isinstance(dl, str):
            try:
                dl_date = date.fromisoformat(dl[:10])
                if today > dl_date:
                    raise HTTPException(status_code=400, detail="Đã hết thời hạn đăng ký đề tài!")
            except:
                pass

    # RULE 1: Each student can only choose 1 topic at a time (pending or approved)
    student_active_registrations = db.fetch_all(
        "SELECT topic_id, status FROM topic_students WHERE student_id = %s",
        (student_id,)
    )
    if student_active_registrations:
        raise HTTPException(
            status_code=400,
            detail="Mỗi sinh viên chỉ được đăng ký tối đa 1 đồ án! Bạn cần hủy yêu cầu cũ hoặc liên hệ giảng viên xóa tên nếu muốn chọn đề tài khác."
        )

    # Check max students on topic
    current_reg = db.fetch_all("SELECT student_id FROM topic_students WHERE topic_id = %s", (topic_id,))
    max_students = topic.get("max_students") or 1
    if len(current_reg) >= max_students:
        raise HTTPException(status_code=400, detail="Đề tài này đã đủ số lượng sinh viên đăng ký!")

    # Add to topic_students with status 'pending' (requires lecturer approval)
    db.execute(
        "INSERT INTO topic_students (topic_id, student_id, status) VALUES (%s, %s, 'pending')",
        (topic_id, student_id)
    )

    # Send notification to teacher
    teacher_id = topic.get("teacher_id")
    if teacher_id:
        db.execute("""
            INSERT INTO notifications (user_id, title, message, type)
            VALUES (%s, %s, %s, 'info')
        """, (
            teacher_id,
            "Yêu cầu đăng ký đồ án mới",
            f"Sinh viên {student.get('name')} ({student.get('username')}) đã gửi yêu cầu đăng ký đề tài '{topic.get('title')}'. Vui lòng xem xét và phê duyệt."
        ))

    return {
        "message": "Gửi yêu cầu đăng ký đồ án thành công. Vui lòng đợi Giảng viên hướng dẫn duyệt!",
        "topic": get_topic(topic_id)
    }

@router.delete("/{topic_id}/register")
def unregister_topic(topic_id: str, studentId: Optional[str] = None, role: Optional[str] = None):
    if not studentId:
        raise HTTPException(status_code=400, detail="Thiếu tham số studentId")

    reg = db.fetch_one(
        "SELECT * FROM topic_students WHERE topic_id = %s AND student_id = %s",
        (topic_id, studentId)
    )
    if not reg:
        raise HTTPException(status_code=404, detail="Sinh viên chưa đăng ký đề tài này")

    reg_status = reg.get("status") or "pending"

    # RULE 2: If approved, student CANNOT cancel by themselves. Only teacher/admin can delete the student.
    if reg_status == "approved" and role != "teacher" and role != "admin":
        raise HTTPException(
            status_code=400,
            detail="Đồ án đã được giảng viên duyệt chính thức. Bạn không thể tự hủy đăng ký! Nếu muốn thay đổi, vui lòng liên hệ Giảng viên hướng dẫn để được xóa tên."
        )

    db.execute("DELETE FROM topic_students WHERE topic_id = %s AND student_id = %s", (topic_id, studentId))

    # Update topics student_id
    remaining = db.fetch_all("SELECT student_id FROM topic_students WHERE topic_id = %s AND status = 'approved' LIMIT 1", (topic_id,))
    new_sid = remaining[0]["student_id"] if remaining else None
    db.execute("UPDATE topics SET student_id = %s WHERE id = %s", (new_sid, topic_id))

    return {"message": "Hủy đăng ký đề tài thành công"}

@router.post("/{topic_id}/students/{student_id}/approve")
def approve_student_registration(topic_id: str, student_id: str):
    reg = db.fetch_one(
        "SELECT * FROM topic_students WHERE topic_id = %s AND student_id = %s",
        (topic_id, student_id)
    )
    if not reg:
        raise HTTPException(status_code=404, detail="Không tìm thấy yêu cầu đăng ký của sinh viên cho đề tài này")

    db.execute(
        "UPDATE topic_students SET status = 'approved' WHERE topic_id = %s AND student_id = %s",
        (topic_id, student_id)
    )
    db.execute("UPDATE topics SET student_id = %s WHERE id = %s", (student_id, topic_id))

    topic = db.fetch_one("SELECT * FROM topics WHERE id = %s", (topic_id,))
    topic_title = topic.get("title") if topic else "đề tài"

    db.execute("""
        INSERT INTO notifications (user_id, title, message, type)
        VALUES (%s, %s, %s, 'success')
    """, (
        student_id,
        "Đăng ký đồ án đã được duyệt",
        f"Giảng viên hướng dẫn đã phê duyệt yêu cầu thực hiện đề tài '{topic_title}' của bạn."
    ))

    return {"message": "Phê duyệt sinh viên thực hiện đề tài thành công", "topic": get_topic(topic_id)}

@router.delete("/{topic_id}/students/{student_id}")
def remove_student_from_topic(topic_id: str, student_id: str):
    reg = db.fetch_one(
        "SELECT * FROM topic_students WHERE topic_id = %s AND student_id = %s",
        (topic_id, student_id)
    )
    if not reg:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên trong đề tài này")

    db.execute("DELETE FROM topic_students WHERE topic_id = %s AND student_id = %s", (topic_id, student_id))

    remaining = db.fetch_all("SELECT student_id FROM topic_students WHERE topic_id = %s AND status = 'approved' LIMIT 1", (topic_id,))
    new_sid = remaining[0]["student_id"] if remaining else None
    db.execute("UPDATE topics SET student_id = %s WHERE id = %s", (new_sid, topic_id))

    topic = db.fetch_one("SELECT * FROM topics WHERE id = %s", (topic_id,))
    topic_title = topic.get("title") if topic else "đề tài"

    db.execute("""
        INSERT INTO notifications (user_id, title, message, type)
        VALUES (%s, %s, %s, 'warning')
    """, (
        student_id,
        "Cập nhật đăng ký đồ án",
        f"Giảng viên đã xóa tên bạn khỏi đề tài '{topic_title}'. Bạn hiện có thể đăng ký chọn đề tài mới."
    ))

    return {"message": "Đã xóa tên sinh viên khỏi đề tài thành công"}
