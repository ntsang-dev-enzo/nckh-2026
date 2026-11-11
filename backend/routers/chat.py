"""
Chat Router - NCKH 2026
=======================
FastAPI Router quản lý toàn diện các phiên trò chuyện của AI Academic Assistant:
- Quản lý cuộc hội thoại: danh sách, tạo mới, đổi tên, xóa.
- Truy xuất lịch sử tin nhắn.
- Gửi tin nhắn và nhận phản hồi dạng Streaming SSE (Server-Sent Events).
- Xác thực danh tính và phân quyền máy chủ (Zero Trust Server-Side Authorization).
"""

import json
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Header, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.database import db
from backend.services.academic_chat_service import academic_chat_service, ROUTE_REGISTRY

router = APIRouter(prefix="/api/chat", tags=["Academic Chat Assistant"])


# =============================================================================
# SCHEMAS
# =============================================================================

class CreateConversationRequest(BaseModel):
    userId: str
    role: str
    title: Optional[str] = "Cuộc trò chuyện mới"


class RenameConversationRequest(BaseModel):
    userId: str
    title: str


class SendMessageRequest(BaseModel):
    conversationId: str
    message: str
    userId: str
    role: str


class InstantFaqRequest(BaseModel):
    conversationId: str
    promptKey: str
    userId: str
    role: str


# =============================================================================
# HELPER: SERVER-SIDE AUTHORIZATION VERIFICATION
# =============================================================================

def verify_user_and_role(user_id: str, claimed_role: str) -> Dict[str, Any]:
    """
    Xác thực máy chủ: Truy vấn bảng users để đối chiếu danh tính và vai trò thực tế.
    Không bao giờ tin tưởng mù quáng role gửi từ client.
    """
    if not user_id:
        raise HTTPException(status_code=401, detail="Thiếu thông tin định danh người dùng.")

    user = db.fetch_one("SELECT id, username, name, email, role FROM users WHERE id = %s", (user_id,))
    if not user:
        # Thử tìm theo username
        user = db.fetch_one("SELECT id, username, name, email, role FROM users WHERE username = %s", (user_id,))

    if not user:
        raise HTTPException(status_code=401, detail="Tài khoản người dùng không tồn tại trong hệ thống.")

    actual_role = user.get("role")
    if actual_role != claimed_role and actual_role != "admin":
        raise HTTPException(
            status_code=403,
            detail=f"Quyền không hợp lệ: Tài khoản {user_id} có vai trò '{actual_role}', không thể thực thi với quyền '{claimed_role}'."
        )

    return dict(user)


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get("/conversations")
def get_conversations(
    userId: str = Query(..., description="Mã định danh người dùng"),
    role: str = Query(..., description="Vai trò người dùng")
):
    """Lấy danh sách các cuộc trò chuyện của chính tài khoản."""
    user = verify_user_and_role(userId, role)
    actual_id = str(user.get("id"))
    conversations = academic_chat_service.get_user_conversations(actual_id)
    return {"ok": True, "conversations": conversations}


@router.post("/conversations")
def create_conversation(payload: CreateConversationRequest):
    """Khởi tạo một cuộc trò chuyện mới."""
    user = verify_user_and_role(payload.userId, payload.role)
    actual_id = str(user.get("id"))
    conv = academic_chat_service.create_conversation(
        owner_user_id=actual_id,
        role=payload.role,
        title=payload.title or "Cuộc trò chuyện mới"
    )
    return {"ok": True, "conversation": conv}


@router.patch("/conversations/{conv_id}")
def rename_conversation(conv_id: str, payload: RenameConversationRequest):
    """Đổi tiêu đề cuộc trò chuyện (chỉ cho phép chủ sở hữu)."""
    user = db.fetch_one("SELECT id FROM users WHERE id = %s OR username = %s", (payload.userId, payload.userId))
    if not user:
        raise HTTPException(status_code=401, detail="Người dùng không hợp lệ.")
    actual_id = str(user.get("id"))

    success = academic_chat_service.rename_conversation(
        conv_id=conv_id,
        owner_user_id=actual_id,
        new_title=payload.title
    )
    if not success:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện hoặc bạn không có quyền chỉnh sửa.")
    return {"ok": True, "title": payload.title}


@router.delete("/conversations/{conv_id}")
def delete_conversation(
    conv_id: str,
    userId: str = Query(..., description="Mã người dùng yêu cầu xóa")
):
    """Xóa vĩnh viễn cuộc trò chuyện và toàn bộ tin nhắn liên quan."""
    user = db.fetch_one("SELECT id FROM users WHERE id = %s OR username = %s", (userId, userId))
    if not user:
        raise HTTPException(status_code=401, detail="Người dùng không hợp lệ.")
    actual_id = str(user.get("id"))

    success = academic_chat_service.delete_conversation(conv_id=conv_id, owner_user_id=actual_id)
    if not success:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện hoặc bạn không có quyền xóa.")
    return {"ok": True, "message": "Đã xóa cuộc trò chuyện thành công."}


@router.get("/conversations/{conv_id}/messages")
def get_conversation_messages(
    conv_id: str,
    userId: str = Query(..., description="Mã người dùng"),
    role: str = Query(..., description="Vai trò người dùng")
):
    """Lấy toàn bộ lịch sử tin nhắn của một cuộc trò chuyện."""
    user = verify_user_and_role(userId, role)
    actual_id = str(user.get("id"))

    messages = academic_chat_service.get_messages(conv_id=conv_id, owner_user_id=actual_id)
    return {"ok": True, "messages": messages}


@router.post("/stream")
def chat_stream(payload: SendMessageRequest):
    """
    Gửi câu hỏi và stream phản hồi từ AI Qwen 3 14B về client theo chuẩn Server-Sent Events (SSE).
    """
    user = verify_user_and_role(payload.userId, payload.role)

    def event_generator():
        stream = academic_chat_service.generate_chat_stream(
            conv_id=payload.conversationId,
            user_message=payload.message,
            user=user
        )
        for event in stream:
            event_line = f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            yield event_line.encode("utf-8")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/instant-faq")
def instant_faq(payload: InstantFaqRequest):
    """
    Trả về câu trả lời chuẩn bị sẵn tức thì (<50ms) cho các câu hỏi phổ biến.
    Tự động truy xuất dữ liệu động từ DB theo Zero Trust, lưu lịch sử và đính kèm Internal Links.
    """
    user = verify_user_and_role(payload.userId, payload.role)
    result = academic_chat_service.get_instant_faq_answer(
        prompt_key_or_query=payload.promptKey,
        user=user,
        conv_id=payload.conversationId,
        save_messages=True
    )
    return result


@router.get("/routes")
def get_available_routes(role: Optional[str] = None):
    """Lấy danh sách các liên kết nội bộ hợp lệ của hệ thống."""
    if role:
        filtered = {k: v for k, v in ROUTE_REGISTRY.items() if v["role"] == role}
        return {"ok": True, "routes": filtered}
    return {"ok": True, "routes": ROUTE_REGISTRY}

