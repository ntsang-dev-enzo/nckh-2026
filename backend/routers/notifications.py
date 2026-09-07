from typing import Optional
from fastapi import APIRouter, HTTPException
from backend.database import db

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])

@router.get("")
def get_notifications(userId: Optional[str] = None):
    query = "SELECT * FROM notifications WHERE 1=1"
    params = []
    if userId:
        query += " AND user_id = %s"
        params.append(userId)
    query += " ORDER BY id DESC LIMIT 50"
    return db.fetch_all(query, tuple(params))

@router.patch("/{notif_id}/read")
def mark_read(notif_id: int):
    db.execute("UPDATE notifications SET is_read = true WHERE id = %s", (notif_id,))
    return {"message": "Đã đánh dấu thông báo đã đọc"}
