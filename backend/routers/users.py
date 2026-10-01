import uuid
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from backend.database import db
from backend.security import hash_password, check_and_handle_login

router = APIRouter(prefix="/api/users", tags=["Users"])

class UserCreate(BaseModel):
    id: Optional[str] = None
    username: str
    password: str
    name: str
    email: str
    role: str # admin, teacher, student
    major_id: Optional[str] = None
    majorId: Optional[str] = None
    class_id: Optional[str] = None
    classId: Optional[str] = None
    faculty_id: Optional[str] = None
    facultyId: Optional[str] = None
    academic_rank: Optional[str] = None
    academicRank: Optional[str] = None

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    major_id: Optional[str] = None
    majorId: Optional[str] = None
    class_id: Optional[str] = None
    classId: Optional[str] = None
    faculty_id: Optional[str] = None
    facultyId: Optional[str] = None
    academic_rank: Optional[str] = None
    academicRank: Optional[str] = None

class ResetPasswordRequest(BaseModel):
    newPassword: Optional[str] = "123"

def format_user_row(row: dict) -> dict:
    u = dict(row)
    u.pop("password", None)
    major_id = u.get("major_id")
    major_name = u.get("major_name") or major_id
    faculty_name = u.get("faculty_name") or u.get("faculty")
    u["majorId"] = major_id
    u["majorName"] = major_name
    u["department"] = major_name
    u["classId"] = u.get("class_id")
    u["facultyId"] = u.get("faculty_id")
    u["facultyName"] = faculty_name
    u["faculty"] = faculty_name
    u["academicRank"] = u.get("academic_rank")
    return u

@router.get("")
def get_users(
    role: Optional[str] = None,
    username: Optional[str] = None,
    password: Optional[str] = None
):
    # If login attempt via query params (compat with json-server & previous frontend)
    if username and password:
        user, error, code = check_and_handle_login(username, password)
        if error:
            raise HTTPException(status_code=code, detail=error)
        return [user]

    query = """
        SELECT u.*, f.name AS faculty_name, m.name AS major_name
        FROM users u
        LEFT JOIN faculties f ON u.faculty_id = f.id
        LEFT JOIN majors m ON u.major_id = m.id
        WHERE 1=1
    """
    params = []
    if role:
        query += " AND u.role = %s"
        params.append(role)
    query += " ORDER BY u.role, u.name"

    rows = db.fetch_all(query, tuple(params))
    return [format_user_row(r) for r in rows]

@router.get("/{user_id}")
def get_user(user_id: str):
    row = db.fetch_one("""
        SELECT u.*, f.name AS faculty_name, m.name AS major_name
        FROM users u
        LEFT JOIN faculties f ON u.faculty_id = f.id
        LEFT JOIN majors m ON u.major_id = m.id
        WHERE u.id = %s OR u.username = %s
    """, (user_id, user_id))
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return format_user_row(row)

@router.post("", status_code=201)
def create_user(payload: UserCreate):
    existing = db.fetch_one("SELECT id FROM users WHERE username = %s OR email = %s", (payload.username, payload.email))
    if existing:
        raise HTTPException(status_code=400, detail="Username hoặc email đã tồn tại")

    user_id = payload.id or str(uuid.uuid4())[:8]
    hashed_pw = hash_password(payload.password)
    major_id = payload.major_id or payload.majorId
    class_id = payload.class_id or payload.classId
    faculty_id = payload.faculty_id or payload.facultyId
    academic_rank = payload.academic_rank or payload.academicRank

    db.execute("""
        INSERT INTO users (id, username, password, name, email, role, major_id, class_id, faculty_id, academic_rank, failed_attempts)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0)
    """, (user_id, payload.username, hashed_pw, payload.name, payload.email, payload.role, major_id, class_id, faculty_id, academic_rank))

    return get_user(user_id)

@router.put("/{user_id}")
def update_user(user_id: str, payload: UserUpdate):
    user = db.fetch_one("SELECT * FROM users WHERE id = %s", (user_id,))
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")

    updates = []
    params = []

    if payload.name is not None:
        updates.append("name = %s")
        params.append(payload.name)
    if payload.email is not None:
        updates.append("email = %s")
        params.append(payload.email)
    if payload.role is not None:
        updates.append("role = %s")
        params.append(payload.role)

    major_id = payload.major_id or payload.majorId
    if major_id is not None:
        updates.append("major_id = %s")
        params.append(major_id)

    class_id = payload.class_id or payload.classId
    if class_id is not None:
        updates.append("class_id = %s")
        params.append(class_id)

    faculty_id = payload.faculty_id or payload.facultyId
    if faculty_id is not None:
        updates.append("faculty_id = %s")
        params.append(faculty_id)

    academic_rank = payload.academic_rank or payload.academicRank
    if academic_rank is not None:
        updates.append("academic_rank = %s")
        params.append(academic_rank)

    if payload.password:
        updates.append("password = %s")
        params.append(hash_password(payload.password))

    if updates:
        sql = f"UPDATE users SET {', '.join(updates)} WHERE id = %s"
        params.append(user_id)
        db.execute(sql, tuple(params))

    return get_user(user_id)

@router.post("/{user_id}/reset_password")
def reset_password(user_id: str, payload: Optional[ResetPasswordRequest] = None):
    new_pw = payload.newPassword if payload and payload.newPassword else "123"
    hashed = hash_password(new_pw)
    affected = db.execute("UPDATE users SET password = %s, failed_attempts = 0, lockout_until = NULL WHERE id = %s", (hashed, user_id))
    if affected == 0:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng để reset mật khẩu")
    return {"message": "Reset mật khẩu thành công", "defaultPassword": new_pw}

@router.delete("/{user_id}")
def delete_user(user_id: str):
    affected = db.execute("DELETE FROM users WHERE id = %s", (user_id,))
    if affected == 0:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return {"message": "Xóa người dùng thành công"}
