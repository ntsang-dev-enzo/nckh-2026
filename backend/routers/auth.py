from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import BaseModel
from typing import Optional
from backend.security import check_and_handle_login
from backend.database import db

router = APIRouter(tags=["Authentication"])

class LoginRequest(BaseModel):
    username: str
    password: str

class GoogleAuthRequest(BaseModel):
    credential: str

@router.post("/api/auth/login")
def login(payload: LoginRequest):
    user, error, code = check_and_handle_login(payload.username, payload.password)
    if error:
        raise HTTPException(status_code=code, detail=error)
    return user

@router.post("/api/auth/google")
def login_google(payload: GoogleAuthRequest):
    # Optional Google verify_oauth2_token if library is installed
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as google_requests
        from backend.config import GOOGLE_CLIENT_ID
        id_info = id_token.verify_oauth2_token(
            payload.credential,
            google_requests.Request(),
            GOOGLE_CLIENT_ID
        )
        email = id_info.get("email")
        if not email:
            raise HTTPException(status_code=400, detail="Không tìm thấy email từ Google")
        user = db.fetch_one("SELECT * FROM users WHERE email = %s", (email,))
        if not user:
            raise HTTPException(status_code=404, detail="Email Google chưa được đăng ký trong hệ thống")
        return user
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Xác thực Google thất bại: {str(e)}")
