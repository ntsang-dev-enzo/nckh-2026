import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.database import db

router = APIRouter(prefix="/api/system_config", tags=["System Config"])

class SystemConfigModel(BaseModel):
    id: Optional[str] = None
    start_date: Optional[str] = None
    register_deadline: Optional[str] = None
    progress_deadline: Optional[str] = None
    submit_deadline: Optional[str] = None
    max_topics_per_student: Optional[int] = 1
    max_topics_per_teacher: Optional[int] = 5
    academic_rank: Optional[str] = "Thạc sĩ"
    max_students_per_topic: Optional[int] = 2
    max_students_thac_si: Optional[int] = 0
    max_students_tien_si: Optional[int] = 0
    max_students_pho_giao_su: Optional[int] = 0
    max_students_giao_su: Optional[int] = 0
    is_maintenance: Optional[bool] = False
    allow_teacher_edit: Optional[bool] = False
    auto_lock_registration: Optional[bool] = True

@router.get("")
def get_configs():
    rows = db.fetch_all("SELECT * FROM system_config ORDER BY id")
    return rows

@router.get("/{cfg_id}")
def get_config_by_id(cfg_id: str):
    row = db.fetch_one("SELECT * FROM system_config WHERE id = %s", (cfg_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy cấu hình")
    return row

@router.post("", status_code=201)
def create_config(payload: SystemConfigModel):
    cfg_id = payload.id or str(uuid.uuid4())[:8]
    db.execute("""
        INSERT INTO system_config (id, start_date, register_deadline, progress_deadline, submit_deadline,
                                   max_topics_per_student, max_topics_per_teacher, academic_rank, max_students_per_topic,
                                   is_maintenance, allow_teacher_edit, auto_lock_registration)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        cfg_id, payload.start_date, payload.register_deadline, payload.progress_deadline, payload.submit_deadline,
        payload.max_topics_per_student, payload.max_topics_per_teacher, payload.academic_rank, payload.max_students_per_topic,
        payload.is_maintenance, payload.allow_teacher_edit, payload.auto_lock_registration
    ))
    return db.fetch_one("SELECT * FROM system_config WHERE id = %s", (cfg_id,))

@router.put("/{cfg_id}")
def update_config(cfg_id: str, payload: SystemConfigModel):
    db.execute("""
        UPDATE system_config SET
            start_date = %s, register_deadline = %s, progress_deadline = %s, submit_deadline = %s,
            max_topics_per_student = %s, max_topics_per_teacher = %s, academic_rank = %s,
            max_students_per_topic = %s, is_maintenance = %s, allow_teacher_edit = %s,
            auto_lock_registration = %s
        WHERE id = %s
    """, (
        payload.start_date, payload.register_deadline, payload.progress_deadline, payload.submit_deadline,
        payload.max_topics_per_student, payload.max_topics_per_teacher, payload.academic_rank,
        payload.max_students_per_topic, payload.is_maintenance, payload.allow_teacher_edit,
        payload.auto_lock_registration, cfg_id
    ))
    return db.fetch_one("SELECT * FROM system_config WHERE id = %s", (cfg_id,))

@router.delete("/{cfg_id}")
def delete_config(cfg_id: str):
    db.execute("DELETE FROM system_config WHERE id = %s", (cfg_id,))
    return {"message": "Xóa cấu hình thành công"}
