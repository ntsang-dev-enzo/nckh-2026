import os
import requests
from typing import Dict, Any, List, Optional

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
TOPIC_SIMILARITY_TIMEOUT = float(os.getenv("TOPIC_SIMILARITY_TIMEOUT", "120"))

def handle_response(res: requests.Response):
    if res.status_code >= 400:
        try:
            err = res.json()
            detail = err.get("detail") or err.get("error") or res.text
        except:
            detail = res.text
        return False, detail
    try:
        return True, res.json()
    except:
        return True, res.content

# --- Auth ---
def login(username: str, password: str):
    url = f"{BASE_URL}/api/auth/login"
    try:
        res = requests.post(url, json={"username": username, "password": password}, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, f"Không thể kết nối đến Backend ({e})"

# --- Topics ---
def find_similar_topics(title: str, description: str):
    """Keep failures distinct from a successful search with no matches."""
    try:
        res = requests.post(
            f"{BASE_URL}/api/topics/similar",
            json={"title": title, "description": description},
            timeout=TOPIC_SIMILARITY_TIMEOUT,
        )
        ok, data = handle_response(res)
        if not ok:
            if res.status_code == 422 and isinstance(data, list):
                messages = [str(item.get("msg", "Dữ liệu chưa hợp lệ.")).removeprefix("Value error, ")
                            for item in data if isinstance(item, dict)]
                return False, " ".join(messages) or "Vui lòng kiểm tra lại tên và mô tả đề tài."
            if res.status_code == 503 and isinstance(data, str) and not data.lstrip().startswith("<"):
                return False, data
            return False, "Chưa thể kiểm tra đề tài tương tự. Vui lòng thử lại sau."
        if (not isinstance(data, dict) or not isinstance(data.get("results"), list)
                or data.get("status") not in {"ok", "empty_database", "no_matches"}):
            return False, "Kết quả kiểm tra chưa hợp lệ. Vui lòng thử lại sau."
        for match in data["results"]:
            if (not isinstance(match, dict) or not isinstance(match.get("title"), str)
                    or not isinstance(match.get("similarity_score"), (int, float))
                    or not 0 <= match["similarity_score"] <= 1):
                return False, "Kết quả kiểm tra chưa hợp lệ. Vui lòng thử lại sau."
        return True, data
    except requests.Timeout:
        return False, "Kiểm tra đang mất nhiều thời gian hơn dự kiến. Vui lòng thử lại sau; bạn vẫn có thể gửi đề xuất."
    except (requests.RequestException, ValueError):
        return False, "Không thể kết nối đến chức năng kiểm tra tương đồng. Vui lòng thử lại sau."


def get_topics(teacher_id=None, student_id=None, semester_id=None, status=None, department=None):
    url = f"{BASE_URL}/api/topics"
    params = {}
    if teacher_id: params["teacherId"] = teacher_id
    if student_id: params["studentId"] = student_id
    if semester_id: params["semesterId"] = semester_id
    if status: params["status"] = status
    if department: params["department"] = department
    try:
        res = requests.get(url, params=params, timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except:
        return []

def create_topic(payload: Dict[str, Any]):
    url = f"{BASE_URL}/api/topics"
    try:
        res = requests.post(url, json=payload, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def update_topic(topic_id: str, payload: Dict[str, Any]):
    url = f"{BASE_URL}/api/topics/{topic_id}"
    try:
        res = requests.patch(url, json=payload, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def delete_topic(topic_id: str):
    url = f"{BASE_URL}/api/topics/{topic_id}"
    try:
        res = requests.delete(url, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def register_topic(topic_id: str, student_id: str):
    url = f"{BASE_URL}/api/topics/{topic_id}/register"
    try:
        res = requests.post(url, json={"studentId": student_id}, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def unregister_topic(topic_id: str, student_id: str, role: str = "student"):
    url = f"{BASE_URL}/api/topics/{topic_id}/register"
    try:
        res = requests.delete(url, params={"studentId": student_id, "role": role}, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def approve_topic_student(topic_id: str, student_id: str):
    url = f"{BASE_URL}/api/topics/{topic_id}/students/{student_id}/approve"
    try:
        res = requests.post(url, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def remove_topic_student(topic_id: str, student_id: str):
    url = f"{BASE_URL}/api/topics/{topic_id}/students/{student_id}"
    try:
        res = requests.delete(url, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

# --- Reports & Documents ---
def get_reports(topic_id=None, student_id=None, teacher_id=None):
    url = f"{BASE_URL}/api/reports"
    params = {}
    if topic_id: params["topicId"] = topic_id
    if student_id: params["studentId"] = student_id
    if teacher_id: params["teacherId"] = teacher_id
    try:
        res = requests.get(url, params=params, timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except:
        return []

def upload_report(topic_id: str, student_id: str, file_name: str, file_type: str, file_content_base64: str):
    url = f"{BASE_URL}/api/topics/{topic_id}/reports/upload"
    payload = {
        "studentId": student_id,
        "fileName": file_name,
        "fileType": file_type,
        "fileContent": file_content_base64
    }
    try:
        res = requests.post(url, json=payload, timeout=120)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def patch_report(report_id: int, grade: Optional[float] = None, comments: Optional[str] = None):
    url = f"{BASE_URL}/api/reports/{report_id}"
    payload = {}
    if grade is not None: payload["grade"] = grade
    if comments is not None: payload["comments"] = comments
    try:
        res = requests.patch(url, json=payload, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def get_report_statistics():
    url = f"{BASE_URL}/api/reports/statistics"
    try:
        res = requests.get(url, timeout=10)
        ok, data = handle_response(res)
        return data if ok else {}
    except:
        return {}

def export_reports_excel_bytes(teacher_id=None, semester=None) -> bytes:
    url = f"{BASE_URL}/api/reports/export-excel"
    params = {}
    if teacher_id: params["teacherId"] = teacher_id
    if semester: params["semester"] = semester
    try:
        res = requests.get(url, params=params, timeout=15)
        return res.content if res.status_code == 200 else b""
    except:
        return b""

def download_report_bytes(report_id: int) -> bytes:
    """Downloads the original report file (.docx / .pdf) as raw bytes."""
    url = f"{BASE_URL}/api/reports/{report_id}/download"
    try:
        res = requests.get(url, timeout=60)
        return res.content if res.status_code == 200 else b""
    except:
        return b""

def teacher_upload_for_summary(
    teacher_id: str,
    file_name: str,
    file_type: str,
    file_content_base64: str,
    note: str = "",
    sync: bool = False,
):
    """
    Giảng viên tự tải file (.docx / .pdf / .odt) lên để AI phân tích độc lập.
    Trả về (ok, data) — data chứa reportId và summary nếu sync=True.
    """
    url = f"{BASE_URL}/api/reports/teacher-upload"
    payload = {
        "teacherId": teacher_id,
        "fileName": file_name,
        "fileType": file_type,
        "fileContent": file_content_base64,
        "noteToSelf": note,
    }
    try:
        res = requests.post(
            url,
            json=payload,
            params={"sync": "true" if sync else "false"},
            timeout=300,  # AI tóm tắt có thể mất 1–3 phút với Qwen
        )
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def summarize_report(report_id: int):
    """Triggers AI to regenerate the 10-20 line executive summary for a report."""
    url = f"{BASE_URL}/api/reports/{report_id}/summarize"
    try:
        res = requests.post(url, timeout=180)
        return handle_response(res)
    except Exception as e:
        return False, str(e)


# --- AI & Turnitin ---
def check_turnitin(text: str = None, title: str = None, description: str = None, file_content_base64: str = None, current_topic_id: str = None):
    url = f"{BASE_URL}/api/check-turnitin"
    payload = {
        "text": text,
        "title": title,
        "description": description,
        "fileContent": file_content_base64,
        "currentTopicId": current_topic_id
    }
    try:
        res = requests.post(url, json=payload, timeout=20)
        ok, data = handle_response(res)
        return data if ok else {"similarityScore": 0.0, "highestMatch": None}
    except:
        return {"similarityScore": 0.0, "highestMatch": None}

def ask_rag_assistant(query: str, topic_id: Optional[str] = None, user_id: Optional[str] = None, role: Optional[str] = None):
    url = f"{BASE_URL}/api/rag/ask"
    try:
        payload = {
            "query": query,
            "topicId": topic_id,
            "userId": user_id,
            "role": role
        }
        res = requests.post(url, json=payload, timeout=120)
        ok, data = handle_response(res)
        return data if ok else {"answer": "Không thể kết nối đến trợ lý AI."}
    except Exception as e:
        return {"answer": f"Lỗi AI: {e}"}

# --- Proposals ---
def get_proposals(student_id=None, teacher_id=None, status=None):
    url = f"{BASE_URL}/api/proposals"
    params = {}
    if student_id: params["studentId"] = student_id
    if teacher_id: params["teacherId"] = teacher_id
    if status: params["status"] = status
    try:
        res = requests.get(url, params=params, timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except:
        return []

def create_proposal(payload: Dict[str, Any]):
    url = f"{BASE_URL}/api/proposals"
    try:
        res = requests.post(url, json=payload, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def update_proposal_status(proposal_id: str, new_status: str):
    url = f"{BASE_URL}/api/proposals/{proposal_id}"
    try:
        res = requests.patch(url, json={"status": new_status}, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

# --- Grades ---
def get_grades(student_id=None, topic_id=None, semester=None):
    url = f"{BASE_URL}/api/grades"
    params = {}
    if student_id: params["studentId"] = student_id
    if topic_id: params["topicId"] = topic_id
    if semester: params["semester"] = semester
    try:
        res = requests.get(url, params=params, timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except:
        return []

def save_grade(payload: Dict[str, Any]):
    url = f"{BASE_URL}/api/grades"
    try:
        res = requests.post(url, json=payload, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

# --- Users ---
def get_users(role=None):
    url = f"{BASE_URL}/api/users"
    params = {"role": role} if role else {}
    try:
        res = requests.get(url, params=params, timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except:
        return []

def get_user(user_id: str):
    url = f"{BASE_URL}/api/users/{user_id}"
    try:
        res = requests.get(url, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def create_user(payload: Dict[str, Any]):
    url = f"{BASE_URL}/api/users"
    try:
        res = requests.post(url, json=payload, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def update_user(user_id: str, payload: Dict[str, Any]):
    url = f"{BASE_URL}/api/users/{user_id}"
    try:
        res = requests.put(url, json=payload, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def reset_password(user_id: str, new_password: str = "123"):
    url = f"{BASE_URL}/api/users/{user_id}/reset_password"
    try:
        res = requests.post(url, json={"newPassword": new_password}, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

def delete_user(user_id: str):
    url = f"{BASE_URL}/api/users/{user_id}"
    try:
        res = requests.delete(url, timeout=10)
        return handle_response(res)
    except Exception as e:
        return False, str(e)

# --- Academic ---
def get_semesters():
    try:
        res = requests.get(f"{BASE_URL}/api/semesters", timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except: return []

def create_semester(payload):
    try:
        res = requests.post(f"{BASE_URL}/api/semesters", json=payload, timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

def delete_semester(sem_id):
    try:
        res = requests.delete(f"{BASE_URL}/api/semesters/{sem_id}", timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

def get_majors():
    try:
        res = requests.get(f"{BASE_URL}/api/majors", timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except: return []

def create_major(payload):
    try:
        res = requests.post(f"{BASE_URL}/api/majors", json=payload, timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

def delete_major(major_id):
    try:
        res = requests.delete(f"{BASE_URL}/api/majors/{major_id}", timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

def get_classes():
    try:
        res = requests.get(f"{BASE_URL}/api/classes", timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except: return []

def create_class(payload):
    try:
        res = requests.post(f"{BASE_URL}/api/classes", json=payload, timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

def delete_class(class_id):
    try:
        res = requests.delete(f"{BASE_URL}/api/classes/{class_id}", timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

def get_faculties():
    try:
        res = requests.get(f"{BASE_URL}/api/faculties", timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except: return []

def create_faculty(payload):
    try:
        res = requests.post(f"{BASE_URL}/api/faculties", json=payload, timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

def delete_faculty(faculty_id):
    try:
        res = requests.delete(f"{BASE_URL}/api/faculties/{faculty_id}", timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

# --- System Config ---
def get_system_config():
    try:
        res = requests.get(f"{BASE_URL}/api/system_config", timeout=10)
        ok, data = handle_response(res)
        return data[0] if (ok and data and isinstance(data, list)) else (data if ok else {})
    except: return {}

def update_system_config(cfg_id, payload):
    try:
        res = requests.put(f"{BASE_URL}/api/system_config/{cfg_id}", json=payload, timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)

# --- Notifications ---
def get_notifications(user_id):
    try:
        res = requests.get(f"{BASE_URL}/api/notifications", params={"userId": user_id}, timeout=10)
        ok, data = handle_response(res)
        return data if ok else []
    except: return []

def mark_notification_read(notif_id):
    try:
        res = requests.patch(f"{BASE_URL}/api/notifications/{notif_id}/read", timeout=10)
        return handle_response(res)
    except Exception as e: return False, str(e)


# =============================================================================
# AI ACADEMIC ASSISTANT (CONVERSATIONS & STREAMING)
# =============================================================================

def get_chat_conversations(user_id: str, role: str) -> List[Dict[str, Any]]:
    """Lấy danh sách các cuộc trò chuyện của người dùng."""
    try:
        res = requests.get(
            f"{BASE_URL}/api/chat/conversations",
            params={"userId": user_id, "role": role},
            timeout=10
        )
        ok, data = handle_response(res)
        return data.get("conversations", []) if ok and isinstance(data, dict) else []
    except Exception as e:
        print(f"[API] get_chat_conversations error: {e}")
        return []


def create_chat_conversation(user_id: str, role: str, title: str = "Cuộc trò chuyện mới") -> Optional[Dict[str, Any]]:
    """Tạo một cuộc trò chuyện mới."""
    try:
        res = requests.post(
            f"{BASE_URL}/api/chat/conversations",
            json={"userId": user_id, "role": role, "title": title},
            timeout=10
        )
        ok, data = handle_response(res)
        return data.get("conversation") if ok and isinstance(data, dict) else None
    except Exception as e:
        print(f"[API] create_chat_conversation error: {e}")
        return None


def rename_chat_conversation(conv_id: str, user_id: str, new_title: str):
    """Đổi tên cuộc trò chuyện."""
    try:
        res = requests.patch(
            f"{BASE_URL}/api/chat/conversations/{conv_id}",
            json={"userId": user_id, "title": new_title},
            timeout=10
        )
        return handle_response(res)
    except Exception as e:
        return False, str(e)


def delete_chat_conversation(conv_id: str, user_id: str):
    """Xóa cuộc trò chuyện."""
    try:
        res = requests.delete(
            f"{BASE_URL}/api/chat/conversations/{conv_id}",
            params={"userId": user_id},
            timeout=10
        )
        return handle_response(res)
    except Exception as e:
        return False, str(e)


def get_chat_messages(conv_id: str, user_id: str, role: str) -> List[Dict[str, Any]]:
    """Lấy toàn bộ tin nhắn trong cuộc trò chuyện."""
    try:
        res = requests.get(
            f"{BASE_URL}/api/chat/conversations/{conv_id}/messages",
            params={"userId": user_id, "role": role},
            timeout=10
        )
        ok, data = handle_response(res)
        return data.get("messages", []) if ok and isinstance(data, dict) else []
    except Exception as e:
        print(f"[API] get_chat_messages error: {e}")
        return []


def get_instant_faq_answer(conv_id: str, prompt_key: str, user_id: str, role: str) -> Dict[str, Any]:
    """
    Lấy câu trả lời chuẩn bị sẵn tức thì (<50ms) cho các câu hỏi phổ biến.
    Tự động truy xuất dữ liệu động từ DB theo Zero Trust, lưu lịch sử và đính kèm Internal Links.
    """
    url = f"{BASE_URL}/api/chat/instant-faq"
    payload = {
        "conversationId": conv_id,
        "promptKey": prompt_key,
        "userId": user_id,
        "role": role
    }
    try:
        res = requests.post(url, json=payload, timeout=10)
        ok, data = handle_response(res)
        if ok and isinstance(data, dict):
            return data
        return {"ok": False, "error": str(data)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def stream_chat_response(conv_id: str, message: str, user_id: str, role: str):
    """
    Gọi endpoint streaming SSE và yield từng event parsed:
    - {'type': 'token', 'token': '...'}
    - {'type': 'sources', 'sources': [...]}
    - {'type': 'conv_renamed', 'new_title': '...'}
    - {'type': 'done', 'full_text': '...', 'internal_links': [...]}
    """
    url = f"{BASE_URL}/api/chat/stream"
    payload = {
        "conversationId": conv_id,
        "message": message,
        "userId": user_id,
        "role": role
    }
    try:
        with requests.post(url, json=payload, stream=True, timeout=120) as resp:
            if resp.status_code != 200:
                yield {"type": "error", "error": f"Lỗi máy chủ: {resp.status_code} - {resp.text}"}
                return

            for line in resp.iter_lines():
                if line:
                    decoded = line.decode("utf-8").strip()
                    if decoded.startswith("data: "):
                        json_str = decoded[6:]
                        try:
                            event = json.loads(json_str)
                            yield event
                        except Exception:
                            continue
    except Exception as e:
        yield {"type": "error", "error": f"Lỗi kết nối AI: {str(e)}"}

