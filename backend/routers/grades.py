import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database import db

router = APIRouter(prefix="/api/grades", tags=["Grades"])

class GradeCreateOrUpdate(BaseModel):
    id: Optional[str] = None
    student_id: Optional[str] = None
    studentId: Optional[str] = None
    student_name: Optional[str] = None
    studentName: Optional[str] = None
    topic_id: Optional[str] = None
    topicId: Optional[str] = None
    advisor_score: Optional[float] = None
    advisorScore: Optional[float] = None
    reviewer_score: Optional[float] = None
    reviewerScore: Optional[float] = None
    council_score: Optional[float] = None
    councilScore: Optional[float] = None
    final_score: Optional[float] = None
    finalScore: Optional[float] = None
    status: Optional[str] = None
    comments: Optional[str] = None

@router.get("")
def get_grades(
    studentId: Optional[str] = None,
    topicId: Optional[str] = None,
    semester: Optional[str] = None
):
    query = """
        SELECT g.*, u.name AS student_name, u.username AS student_username,
               t.title AS topic_title, t.semester, tu.name AS teacher_name
        FROM grades g
        LEFT JOIN users u ON g.student_id = u.id
        LEFT JOIN topics t ON g.topic_id = t.id
        LEFT JOIN users tu ON t.teacher_id = tu.id
        WHERE 1=1
    """
    params = []
    if studentId:
        query += " AND g.student_id = %s"
        params.append(studentId)
    if topicId:
        query += " AND g.topic_id = %s"
        params.append(topicId)
    if semester:
        query += " AND t.semester = %s"
        params.append(semester)

    rows = db.fetch_all(query, tuple(params))
    
    results = []
    for r in rows:
        item = dict(r)
        item["studentId"] = item.get("student_id")
        item["topicId"] = item.get("topic_id")
        item["studentName"] = item.get("student_name")
        item["topicTitle"] = item.get("topic_title")
        item["advisorScore"] = item.get("advisor_score")
        item["reviewerScore"] = item.get("reviewer_score")
        item["councilScore"] = item.get("council_score")
        item["finalScore"] = item.get("final_score")
        results.append(item)
    return results

@router.post("")
def save_grade(payload: GradeCreateOrUpdate):
    student_id = payload.student_id or payload.studentId
    topic_id = payload.topic_id or payload.topicId
    adv_score = payload.advisor_score if payload.advisor_score is not None else payload.advisorScore
    rev_score = payload.reviewer_score if payload.reviewer_score is not None else payload.reviewerScore
    coun_score = payload.council_score if payload.council_score is not None else payload.councilScore
    
    # Auto compute final score if not given
    fin_score = payload.final_score if payload.final_score is not None else payload.finalScore
    if fin_score is None:
        scores = [s for s in [adv_score, rev_score, coun_score] if s is not None]
        fin_score = round(sum(scores) / len(scores), 1) if scores else None

    stat = payload.status
    if not stat and fin_score is not None:
        stat = "Đã qua" if fin_score >= 5.0 else "Rớt"

    # Check if grade record exists
    existing = None
    if payload.id:
        existing = db.fetch_one("SELECT * FROM grades WHERE id = %s", (payload.id,))
    elif student_id and topic_id:
        existing = db.fetch_one("SELECT * FROM grades WHERE student_id = %s AND topic_id = %s", (student_id, topic_id))

    if existing:
        grade_id = existing["id"]
        db.execute("""
            UPDATE grades SET advisor_score = %s, reviewer_score = %s, council_score = %s,
                              final_score = %s, status = %s, comments = %s
            WHERE id = %s
        """, (adv_score, rev_score, coun_score, fin_score, stat, payload.comments, grade_id))
    else:
        grade_id = payload.id or str(uuid.uuid4())[:8]
        st_name = payload.student_name or payload.studentName
        db.execute("""
            INSERT INTO grades (id, student_id, student_name, topic_id, advisor_score, reviewer_score, council_score, final_score, status, comments)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (grade_id, student_id, st_name, topic_id, adv_score, rev_score, coun_score, fin_score, stat, payload.comments))

    return {"message": "Lưu điểm thành công", "gradeId": grade_id, "finalScore": fin_score, "status": stat}
