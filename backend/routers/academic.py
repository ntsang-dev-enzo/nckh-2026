import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database import db

router = APIRouter(tags=["Academic Management"])

# --- Models ---
class SemesterItem(BaseModel):
    id: Optional[str] = None
    name: str
    status: Optional[str] = "Đang diễn ra"

class MajorItem(BaseModel):
    id: str
    name: str
    description: Optional[str] = ""

class ClassItem(BaseModel):
    id: str
    name: str
    faculty_id: Optional[str] = None
    facultyId: Optional[str] = None
    major_id: Optional[str] = None
    majorId: Optional[str] = None
    academic_year: Optional[str] = None
    academicYear: Optional[str] = None

class FacultyItem(BaseModel):
    id: str
    name: str

# --- Semesters ---
@router.get("/api/semesters")
def get_semesters():
    return db.fetch_all("SELECT * FROM semesters ORDER BY id DESC")

@router.post("/api/semesters", status_code=201)
def create_semester(payload: SemesterItem):
    sem_id = payload.id or str(uuid.uuid4())[:8]
    db.execute("INSERT INTO semesters (id, name, status) VALUES (%s, %s, %s)", (sem_id, payload.name, payload.status))
    return db.fetch_one("SELECT * FROM semesters WHERE id = %s", (sem_id,))

@router.put("/api/semesters/{sem_id}")
def update_semester(sem_id: str, payload: SemesterItem):
    db.execute("UPDATE semesters SET name = %s, status = %s WHERE id = %s", (payload.name, payload.status, sem_id))
    return db.fetch_one("SELECT * FROM semesters WHERE id = %s", (sem_id,))

@router.delete("/api/semesters/{sem_id}")
def delete_semester(sem_id: str):
    db.execute("DELETE FROM semesters WHERE id = %s", (sem_id,))
    return {"message": "Xóa học kỳ thành công"}

# --- Majors ---
@router.get("/api/majors")
def get_majors():
    return db.fetch_all("SELECT * FROM majors ORDER BY id")

@router.post("/api/majors", status_code=201)
def create_major(payload: MajorItem):
    db.execute("INSERT INTO majors (id, name, description) VALUES (%s, %s, %s)", (payload.id, payload.name, payload.description))
    return db.fetch_one("SELECT * FROM majors WHERE id = %s", (payload.id,))

@router.put("/api/majors/{major_id}")
def update_major(major_id: str, payload: MajorItem):
    db.execute("UPDATE majors SET name = %s, description = %s WHERE id = %s", (payload.name, payload.description, major_id))
    return db.fetch_one("SELECT * FROM majors WHERE id = %s", (major_id,))

@router.delete("/api/majors/{major_id}")
def delete_major(major_id: str):
    db.execute("DELETE FROM majors WHERE id = %s", (major_id,))
    return {"message": "Xóa chuyên ngành thành công"}

# --- Classes ---
@router.get("/api/classes")
def get_classes():
    rows = db.fetch_all("""
        SELECT c.*, f.name AS faculty_name, m.name AS major_name
        FROM classes c
        LEFT JOIN faculties f ON c.faculty_id = f.id
        LEFT JOIN majors m ON c.major_id = m.id
        ORDER BY c.name
    """)
    results = []
    for r in rows:
        item = dict(r)
        item["facultyId"] = item.get("faculty_id")
        item["majorId"] = item.get("major_id")
        item["academicYear"] = item.get("academic_year")
        results.append(item)
    return results

@router.post("/api/classes", status_code=201)
def create_class(payload: ClassItem):
    fid = payload.faculty_id or payload.facultyId
    mid = payload.major_id or payload.majorId
    ay = payload.academic_year or payload.academicYear
    db.execute("INSERT INTO classes (id, name, faculty_id, major_id, academic_year) VALUES (%s, %s, %s, %s, %s)",
               (payload.id, payload.name, fid, mid, ay))
    return db.fetch_one("SELECT * FROM classes WHERE id = %s", (payload.id,))

@router.put("/api/classes/{class_id}")
def update_class(class_id: str, payload: ClassItem):
    fid = payload.faculty_id or payload.facultyId
    mid = payload.major_id or payload.majorId
    ay = payload.academic_year or payload.academicYear
    db.execute("UPDATE classes SET name = %s, faculty_id = %s, major_id = %s, academic_year = %s WHERE id = %s",
               (payload.name, fid, mid, ay, class_id))
    return db.fetch_one("SELECT * FROM classes WHERE id = %s", (class_id,))

@router.delete("/api/classes/{class_id}")
def delete_class(class_id: str):
    db.execute("DELETE FROM classes WHERE id = %s", (class_id,))
    return {"message": "Xóa lớp học thành công"}

# --- Faculties ---
@router.get("/api/faculties")
def get_faculties():
    return db.fetch_all("SELECT * FROM faculties ORDER BY name")

@router.post("/api/faculties", status_code=201)
def create_faculty(payload: FacultyItem):
    db.execute("INSERT INTO faculties (id, name) VALUES (%s, %s)", (payload.id, payload.name))
    return db.fetch_one("SELECT * FROM faculties WHERE id = %s", (payload.id,))

@router.put("/api/faculties/{faculty_id}")
def update_faculty(faculty_id: str, payload: FacultyItem):
    db.execute("UPDATE faculties SET name = %s WHERE id = %s", (payload.name, faculty_id))
    return db.fetch_one("SELECT * FROM faculties WHERE id = %s", (faculty_id,))

@router.delete("/api/faculties/{faculty_id}")
def delete_faculty(faculty_id: str):
    db.execute("DELETE FROM faculties WHERE id = %s", (faculty_id,))
    return {"message": "Xóa khoa thành công"}
