"""
Chat Tool Service - NCKH 2026
=============================
Bộ công cụ tra cứu dữ liệu MySQL/SQLite an toàn, định kiểu rõ ràng (Deterministic Tools).
Tuân thủ nguyên tắc Zero Trust:
- Toàn bộ hàm nhận user_id và role được backend xác thực.
- Sử dụng parameterized queries 100%, không cho phép AI tự sinh SQL.
- Phân quyền chặt chẽ theo vai trò (Student, Teacher, Admin).
- Sinh viên chỉ xem dữ liệu của chính mình.
- Giảng viên chỉ xem dữ liệu trong phạm vi sinh viên/đề tài mình hướng dẫn.
"""

import re
from typing import Dict, Any, List, Optional
import logging
from backend.database import db

logger = logging.getLogger("chat_tool_service")


class ChatToolService:

    # =========================================================================
    # NHÓM CÔNG CỤ DÀNH CHO SINH VIÊN (STUDENT TOOLS)
    # =========================================================================

    @staticmethod
    def get_student_profile(user_id: str) -> Dict[str, Any]:
        """Lấy thông tin hồ sơ học vụ của chính sinh viên."""
        user = db.fetch_one("""
            SELECT u.id, u.username, u.name, u.email, u.role, u.class_id,
                   m.name AS major_name, f.name AS faculty_name
            FROM users u
            LEFT JOIN majors m ON u.major_id = m.id
            LEFT JOIN faculties f ON u.faculty_id = f.id
            WHERE u.id = %s AND u.role = 'student'
        """, (user_id,))
        if not user:
            return {"error": "Không tìm thấy hồ sơ sinh viên."}
        return {
            "mssv": user.get("id"),
            "ho_ten": user.get("name"),
            "email": user.get("email"),
            "lop": user.get("class_id") or "Chưa cập nhật",
            "chuyen_nganh": user.get("major_name") or "Chưa cập nhật",
            "khoa": user.get("faculty_name") or "Khoa Công nghệ thông tin"
        }

    @staticmethod
    def get_student_topic(user_id: str) -> Dict[str, Any]:
        """Lấy thông tin đề tài tốt nghiệp / thực tập tốt nghiệp mà sinh viên đã đăng ký."""
        # Kiểm tra qua topic_students trước
        row = db.fetch_one("""
            SELECT t.id, t.title, t.description, t.type, t.semester, t.status AS topic_status,
                   ts.status AS student_status, u.name AS teacher_name, u.email AS teacher_email,
                   u.academic_rank
            FROM topic_students ts
            JOIN topics t ON ts.topic_id = t.id
            LEFT JOIN users u ON t.teacher_id = u.id
            WHERE ts.student_id = %s
            ORDER BY t.id DESC LIMIT 1
        """, (user_id,))

        if not row:
            # Fallback kiểm tra student_id trực tiếp trên bảng topics
            row = db.fetch_one("""
                SELECT t.id, t.title, t.description, t.type, t.semester, t.status AS topic_status,
                       'approved' AS student_status, u.name AS teacher_name, u.email AS teacher_email,
                       u.academic_rank
                FROM topics t
                LEFT JOIN users u ON t.teacher_id = u.id
                WHERE t.student_id = %s
                LIMIT 1
            """, (user_id,))

        if not row:
            return {
                "da_dang_ky": False,
                "thong_bao": "Bạn hiện chưa đăng ký hoặc chưa được duyệt đề tài tốt nghiệp / thực tập tốt nghiệp nào."
            }

        st_status = row.get("student_status") or "pending"
        st_label = "Đã được Giảng viên duyệt" if st_status == "approved" else "Đang chờ Giảng viên phê duyệt"

        topic_type = row.get("type") or "Đồ án tốt nghiệp / Luận văn"

        return {
            "da_dang_ky": True,
            "ma_de_tai": row.get("id"),
            "ten_de_tai": row.get("title"),
            "loai_de_tai": topic_type,
            "hoc_ky": row.get("semester") or "Mặc định",
            "trang_thai_dang_ky": st_label,
            "trang_thai_raw": st_status,
            "giang_vien_huong_dan": row.get("teacher_name") or "Chưa phân công",
            "hoc_ham_hoc_vi": row.get("academic_rank") or "Giảng viên",
            "email_giang_vien": row.get("teacher_email") or "Chưa có",
            "mo_ta": row.get("description") or "Chưa có mô tả chi tiết."
        }

    @staticmethod
    def get_student_reports(user_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách các báo cáo tiến độ / báo cáo thực tập mà chính sinh viên đã nộp."""
        reports = db.fetch_all("""
            SELECT r.id, r.file_name, r.file_type, r.status, r.grade, r.comments,
                   r.created_at, r.updated_at, t.title AS topic_title
            FROM topic_reports r
            LEFT JOIN topics t ON r.topic_id = t.id
            WHERE r.student_id = %s
            ORDER BY r.id DESC
        """, (user_id,))

        if not reports:
            return []

        results = []
        for r in reports:
            results.append({
                "ma_bao_cao": r.get("id"),
                "ten_file": r.get("file_name"),
                "de_tai": r.get("topic_title"),
                "trang_thai": r.get("status") or "uploaded",
                "diem": r.get("grade") if r.get("grade") is not None else "Chưa chấm",
                "nhan_xet_giang_vien": r.get("comments") or "Chưa có nhận xét",
                "ngay_nop": str(r.get("created_at") or "")[:19]
            })
        return results

    @staticmethod
    def get_student_grades(user_id: str) -> Dict[str, Any]:
        """Lấy toàn diện thông tin điểm số bài thi, đồ án, điểm hội đồng và điểm các bài báo cáo của sinh viên."""
        # 1. Điểm tổng kết đồ án từ bảng grades
        grade_row = db.fetch_one("""
            SELECT g.id, g.advisor_score, g.reviewer_score, g.council_score, g.final_score,
                   g.status, g.comments, g.advisor_comment, g.updated_at, t.title AS topic_title
            FROM grades g
            LEFT JOIN topics t ON g.topic_id = t.id
            WHERE g.student_id = %s
            ORDER BY g.updated_at DESC LIMIT 1
        """, (user_id,))

        # 2. Điểm các bài báo cáo tiến độ gần nhất từ topic_reports
        report_grades = db.fetch_all("""
            SELECT r.id, r.file_name, r.grade, r.comments, r.status, r.created_at, r.updated_at,
                   t.title AS topic_title
            FROM topic_reports r
            LEFT JOIN topics t ON r.topic_id = t.id
            WHERE r.student_id = %s AND r.grade IS NOT NULL
            ORDER BY r.updated_at DESC
        """, (user_id,))

        latest_report = report_grades[0] if report_grades else None

        res = {
            "co_du_lieu_diem": bool(grade_row or report_grades),
            "diem_bai_thi_hoac_bao_cao_gan_nhat": None,
            "diem_tong_ket_do_an": None,
            "cac_bai_da_cham_diem": []
        }

        if latest_report:
            res["diem_bai_thi_hoac_bao_cao_gan_nhat"] = {
                "ma_bao_cao": latest_report.get("id"),
                "ten_file": latest_report.get("file_name"),
                "de_tai": latest_report.get("topic_title"),
                "diem_so": float(latest_report["grade"]) if latest_report.get("grade") is not None else None,
                "nhan_xet_giang_vien": latest_report.get("comments") or "Chưa có nhận xét chi tiết",
                "ngay_cham": str(latest_report.get("updated_at") or latest_report.get("created_at") or "")[:19]
            }

        if grade_row:
            res["diem_tong_ket_do_an"] = {
                "de_tai": grade_row.get("topic_title"),
                "diem_huong_dan": float(grade_row["advisor_score"]) if grade_row.get("advisor_score") is not None else "Chưa có",
                "diem_phan_bien": float(grade_row["reviewer_score"]) if grade_row.get("reviewer_score") is not None else "Chưa có",
                "diem_hoi_dong": float(grade_row["council_score"]) if grade_row.get("council_score") is not None else "Chưa có",
                "diem_tong_ket": float(grade_row["final_score"]) if grade_row.get("final_score") is not None else "Chưa có",
                "trang_thai": grade_row.get("status") or "Chưa công bố",
                "nhan_xet_gvhd": grade_row.get("advisor_comment") or "Chưa có",
                "nhan_xet_hoi_dong": grade_row.get("comments") or "Chưa có"
            }

        for rg in report_grades:
            res["cac_bai_da_cham_diem"].append({
                "ma_bao_cao": rg.get("id"),
                "ten_file": rg.get("file_name"),
                "diem": float(rg["grade"]) if rg.get("grade") is not None else None,
                "nhan_xet": rg.get("comments") or "Không có",
                "ngay_cham": str(rg.get("updated_at") or rg.get("created_at") or "")[:19]
            })

        return res

    @classmethod
    def detect_and_get_specific_report(cls, query: str, user_id: str, role: str) -> Optional[Dict[str, Any]]:
        """
        Nhận diện và trích xuất thông tin độc quyền của 1 bài báo cáo cụ thể.
        Đảm bảo tuyệt đối không trích xuất hoặc trộn lẫn các bài báo cáo khác.
        """
        q_lower = query.lower()

        # 1. Tìm theo mã số báo cáo rõ ràng: "báo cáo số 3", "báo cáo #5", "bài 2", "report 3"
        match_num = re.search(r"(?:báo\s*cáo|bài|report)\s*(?:số\s*|#\s*)?(\d+)", q_lower)
        target_id = None
        if match_num:
            try:
                target_id = int(match_num.group(1))
            except ValueError:
                pass

        # 2. Tìm theo tên file: "file_name.docx", ".pdf", v.v.
        match_file = re.search(r"([a-zA-Z0-9_\-][a-zA-Z0-9_\-\.]*\.(?:docx|pdf|odt))", query, re.IGNORECASE)
        target_filename = match_file.group(1).strip() if match_file else None

        # 3. Tìm theo thứ tự thời gian tương đối:
        is_latest = any(k in q_lower for k in ["báo cáo gần nhất", "bài gần nhất", "báo cáo mới nhất", "bài nộp mới nhất", "vừa nộp"])
        is_first = any(k in q_lower for k in ["báo cáo đầu tiên", "bài đầu tiên", "báo cáo đợt 1", "bài 1"])

        report_row = None
        if role == "student":
            if target_id:
                report_row = db.fetch_one("""
                    SELECT r.id, r.topic_id, r.student_id, r.file_name, r.file_type, r.summary,
                           r.grade, r.comments, r.status, r.extracted_text, r.created_at, r.updated_at,
                           t.title AS topic_title
                    FROM topic_reports r
                    LEFT JOIN topics t ON r.topic_id = t.id
                    WHERE r.id = %s AND r.student_id = %s
                """, (target_id, user_id))

            if not report_row and target_filename:
                report_row = db.fetch_one("""
                    SELECT r.id, r.topic_id, r.student_id, r.file_name, r.file_type, r.summary,
                           r.grade, r.comments, r.status, r.extracted_text, r.created_at, r.updated_at,
                           t.title AS topic_title
                    FROM topic_reports r
                    LEFT JOIN topics t ON r.topic_id = t.id
                    WHERE r.file_name LIKE %s AND r.student_id = %s
                    ORDER BY r.id DESC LIMIT 1
                """, (f"%{target_filename}%", user_id))

            if not report_row and is_latest:
                report_row = db.fetch_one("""
                    SELECT r.id, r.topic_id, r.student_id, r.file_name, r.file_type, r.summary,
                           r.grade, r.comments, r.status, r.extracted_text, r.created_at, r.updated_at,
                           t.title AS topic_title
                    FROM topic_reports r
                    LEFT JOIN topics t ON r.topic_id = t.id
                    WHERE r.student_id = %s
                    ORDER BY r.id DESC LIMIT 1
                """, (user_id,))

            if not report_row and is_first:
                report_row = db.fetch_one("""
                    SELECT r.id, r.topic_id, r.student_id, r.file_name, r.file_type, r.summary,
                           r.grade, r.comments, r.status, r.extracted_text, r.created_at, r.updated_at,
                           t.title AS topic_title
                    FROM topic_reports r
                    LEFT JOIN topics t ON r.topic_id = t.id
                    WHERE r.student_id = %s
                    ORDER BY r.id ASC LIMIT 1
                """, (user_id,))

            if not report_row and any(k in q_lower for k in ["bài báo cáo của tôi", "bài báo cáo này", "nội dung bài báo cáo"]):
                all_reports = db.fetch_all("SELECT id FROM topic_reports WHERE student_id = %s", (user_id,))
                if len(all_reports) == 1:
                    report_row = db.fetch_one("""
                        SELECT r.id, r.topic_id, r.student_id, r.file_name, r.file_type, r.summary,
                               r.grade, r.comments, r.status, r.extracted_text, r.created_at, r.updated_at,
                               t.title AS topic_title
                        FROM topic_reports r
                        LEFT JOIN topics t ON r.topic_id = t.id
                        WHERE r.id = %s
                    """, (all_reports[0]["id"],))

        elif role == "teacher":
            if target_id:
                report_row = db.fetch_one("""
                    SELECT r.id, r.topic_id, r.student_id, r.file_name, r.file_type, r.summary,
                           r.grade, r.comments, r.status, r.extracted_text, r.created_at, r.updated_at,
                           t.title AS topic_title, u.name AS student_name
                    FROM topic_reports r
                    JOIN topics t ON r.topic_id = t.id
                    JOIN users u ON r.student_id = u.id
                    WHERE r.id = %s AND t.teacher_id = %s
                """, (target_id, user_id))

        if not report_row:
            return None

        clean_extracted = (report_row.get("extracted_text") or "").strip()
        sample_text = clean_extracted[:1500] + ("..." if len(clean_extracted) > 1500 else "")

        return {
            "id": report_row.get("id"),
            "ma_bao_cao": report_row.get("id"),
            "ten_file": report_row.get("file_name"),
            "de_tai": report_row.get("topic_title"),
            "trang_thai": report_row.get("status"),
            "diem_so": float(report_row["grade"]) if report_row.get("grade") is not None else "Chưa chấm",
            "nhan_xet_giang_vien": report_row.get("comments") or "Chưa có nhận xét",
            "tom_tat_chi_tiet": report_row.get("summary") or "Chưa có bản tóm tắt nội dung.",
            "trich_yeu_van_ban_file": sample_text or "Không có văn bản trích xuất.",
            "ngay_nop": str(report_row.get("created_at") or "")[:19]
        }

    @staticmethod
    def get_student_deadlines() -> Dict[str, Any]:
        """Lấy các mốc thời gian quy định học vụ từ cấu hình hệ thống."""
        cfg = db.fetch_one("SELECT * FROM system_config ORDER BY id ASC LIMIT 1")
        if not cfg:
            return {
                "han_dang_ky": "Chưa thiết lập",
                "han_bao_cao_tien_do": "Chưa thiết lập",
                "han_nop_bao_cao_cuoi_ky": "Chưa thiết lập"
            }
        return {
            "ngay_bat_dau": str(cfg.get("start_date") or "Chưa thiết lập"),
            "han_dang_ky": str(cfg.get("register_deadline") or "Chưa thiết lập"),
            "han_bao_cao_tien_do": str(cfg.get("progress_deadline") or "Chưa thiết lập"),
            "han_nop_bao_cao_cuoi_ky": str(cfg.get("submit_deadline") or "Chưa thiết lập"),
            "so_de_tai_toi_da_sinh_vien": cfg.get("max_topics_per_student", 1)
        }

    @staticmethod
    def get_student_proposals(user_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách các đề xuất đề tài do sinh viên tự đề xuất."""
        proposals = db.fetch_all("""
            SELECT p.id, p.topic_title, p.description, p.status, p.date, p.type,
                   u.name AS teacher_name
            FROM proposals p
            LEFT JOIN users u ON p.teacher_id = u.id
            WHERE p.student_id = %s
            ORDER BY p.id DESC
        """, (user_id,))
        results = []
        for p in proposals:
            results.append({
                "ma_de_xuat": p.get("id"),
                "ten_de_tai": p.get("topic_title"),
                "loai": p.get("type") or "Đồ án tốt nghiệp",
                "giang_vien_huong_dan": p.get("teacher_name") or "Chưa rõ",
                "trang_thai": p.get("status") or "Chờ duyệt",
                "ngay_gui": p.get("date") or ""
            })
        return results

    # =========================================================================
    # NHÓM CÔNG CỤ DÀNH CHO GIẢNG VIÊN (TEACHER TOOLS)
    # =========================================================================

    @staticmethod
    def get_teacher_supervised_students(teacher_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách sinh viên do chính giảng viên này hướng dẫn."""
        rows = db.fetch_all("""
            SELECT DISTINCT u.id AS student_id, u.name AS student_name, u.email AS student_email,
                   u.class_id, t.id AS topic_id, t.title AS topic_title, t.type AS topic_type,
                   ts.status AS reg_status
            FROM topic_students ts
            JOIN topics t ON ts.topic_id = t.id
            JOIN users u ON ts.student_id = u.id
            WHERE t.teacher_id = %s
            ORDER BY u.id ASC
        """, (teacher_id,))

        if not rows:
            # Fallback nếu đề tài gán student_id trực tiếp
            rows = db.fetch_all("""
                SELECT DISTINCT u.id AS student_id, u.name AS student_name, u.email AS student_email,
                       u.class_id, t.id AS topic_id, t.title AS topic_title, t.type AS topic_type,
                       'approved' AS reg_status
                FROM topics t
                JOIN users u ON t.student_id = u.id
                WHERE t.teacher_id = %s AND t.student_id IS NOT NULL
                ORDER BY u.id ASC
            """, (teacher_id,))

        results = []
        for r in rows:
            results.append({
                "mssv": r.get("student_id"),
                "ho_ten": r.get("student_name"),
                "lop": r.get("class_id") or "Chưa cập nhật",
                "email": r.get("student_email"),
                "de_tai": r.get("topic_title"),
                "loai": r.get("topic_type") or "Đồ án tốt nghiệp",
                "trang_thai_duyet": "Đã duyệt" if r.get("reg_status") == "approved" else "Chờ duyệt"
            })
        return results

    @staticmethod
    def get_teacher_assigned_topics(teacher_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách đề tài do chính giảng viên này quản lý / phụ trách."""
        topics = db.fetch_all("""
            SELECT t.id, t.title, t.type, t.status, t.semester, t.max_students,
                   COUNT(ts.student_id) AS registered_count
            FROM topics t
            LEFT JOIN topic_students ts ON t.id = ts.topic_id
            WHERE t.teacher_id = %s
            GROUP BY t.id, t.title, t.type, t.status, t.semester, t.max_students
            ORDER BY t.id DESC
        """, (teacher_id,))

        results = []
        for t in topics:
            results.append({
                "ma_de_tai": t.get("id"),
                "ten_de_tai": t.get("title"),
                "loai": t.get("type") or "Đồ án tốt nghiệp",
                "trang_thai": t.get("status"),
                "hoc_ky": t.get("semester") or "Mặc định",
                "so_sinh_vien_toi_da": t.get("max_students", 1),
                "so_sinh_vien_da_dang_ky": t.get("registered_count", 0)
            })
        return results

    @staticmethod
    def get_teacher_pending_reviews(teacher_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách báo cáo của các sinh viên do giảng viên hướng dẫn đang chờ nhận xét/chấm điểm."""
        reports = db.fetch_all("""
            SELECT r.id AS report_id, r.file_name, r.created_at, u.name AS student_name,
                   u.id AS student_id, t.title AS topic_title
            FROM topic_reports r
            JOIN topics t ON r.topic_id = t.id
            JOIN users u ON r.student_id = u.id
            WHERE t.teacher_id = %s AND (r.comments IS NULL OR r.comments = '' OR r.grade IS NULL)
            ORDER BY r.id DESC
        """, (teacher_id,))

        results = []
        for r in reports:
            results.append({
                "ma_bao_cao": r.get("report_id"),
                "ten_file": r.get("file_name"),
                "sinh_vien": f"{r.get('student_name')} ({r.get('student_id')})",
                "de_tai": r.get("topic_title"),
                "ngay_nop": str(r.get("created_at") or "")[:19]
            })
        return results

    @staticmethod
    def get_teacher_pending_proposals(teacher_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách các đề xuất đề tài từ sinh viên gửi đến giảng viên này đang chờ phê duyệt."""
        proposals = db.fetch_all("""
            SELECT p.id, p.topic_title, p.description, p.date, u.name AS student_name, u.id AS student_id
            FROM proposals p
            JOIN users u ON p.student_id = u.id
            WHERE p.teacher_id = %s AND p.status = 'Chờ duyệt'
            ORDER BY p.id DESC
        """, (teacher_id,))

        results = []
        for p in proposals:
            results.append({
                "ma_de_xuat": p.get("id"),
                "ten_de_tai": p.get("topic_title"),
                "sinh_vien": f"{p.get('student_name')} ({p.get('student_id')})",
                "ngay_gui": p.get("date") or "",
                "mo_ta": p.get("description") or ""
            })
        return results

    # =========================================================================
    # NHÓM CÔNG CỤ DÀNH CHO QUẢN TRỊ VIÊN (ADMIN TOOLS)
    # =========================================================================

    @staticmethod
    def get_admin_system_overview() -> Dict[str, Any]:
        """Lấy số liệu thống kê tổng quan toàn hệ thống đào tạo."""
        users_count = db.fetch_all("SELECT role, COUNT(*) as cnt FROM users GROUP BY role")
        user_stats = {r["role"]: r["cnt"] for r in users_count}

        topics_count = db.fetch_all("SELECT COUNT(*) as cnt FROM topics")
        total_topics = topics_count[0]["cnt"] if topics_count else 0

        reports_count = db.fetch_all("SELECT COUNT(*) as cnt FROM topic_reports")
        total_reports = reports_count[0]["cnt"] if reports_count else 0

        unassigned = db.fetch_all("""
            SELECT COUNT(*) as cnt FROM topics t
            LEFT JOIN topic_students ts ON t.id = ts.topic_id
            WHERE ts.student_id IS NULL AND t.student_id IS NULL
        """)
        total_unassigned = unassigned[0]["cnt"] if unassigned else 0

        return {
            "tong_nguoi_dung": sum(user_stats.values()),
            "so_sinh_vien": user_stats.get("student", 0),
            "so_giang_vien": user_stats.get("teacher", 0),
            "so_quan_tri_vien": user_stats.get("admin", 0),
            "tong_so_de_tai": total_topics,
            "so_de_tai_chua_co_sinh_vien": total_unassigned,
            "tong_so_bao_cao_da_nop": total_reports
        }

    # =========================================================================
    # BỘ ĐIỀU PHỐI TOOL DỰA TRÊN NGỮ CẢNH VÀ VAI TRÒ (INTENT TO DATA)
    # =========================================================================

    @classmethod
    def execute_tools_for_query(cls, query: str, user_id: str, role: str) -> Dict[str, Any]:
        """
        Phân tích truy vấn và tự động gọi các tool nghiệp vụ tương ứng với vai trò.
        Chỉ trả về dữ liệu nội bộ được cấp phép theo Zero Trust.
        """
        q_lower = query.lower()
        tool_results = {}

        if role == "student":
            # 1. Hỏi về một bài báo cáo cụ thể (Ưu tiên số 1 - Độc quyền, không trộn lẫn bài khác)
            specific_rep = cls.detect_and_get_specific_report(query, user_id, role)
            if specific_rep:
                tool_results["bao_cao_cu_the_duoc_hoi"] = specific_rep

            # 2. Hỏi về hồ sơ, cá nhân, mã sinh viên, họ tên, lớp, chuyên ngành, email
            if any(k in q_lower for k in [
                "hồ sơ", "thông tin của em", "thông tin cá nhân", "mssv", "mã sinh viên",
                "mã số", "tôi tên", "tôi là ai", "tên của tôi", "tên tôi", "lớp của em",
                "lớp tôi", "lớp của tôi", "học lớp", "chuyên ngành", "khoa", "email của tôi"
            ]):
                tool_results["ho_so_sinh_vien"] = cls.get_student_profile(user_id)

            # 3. Hỏi về điểm số, bài thi, kết quả chấm, bài nộp gần nhất
            if any(k in q_lower for k in [
                "điểm", "bài thi", "kết quả", "chấm", "đánh giá", "điểm số", "bao nhiêu điểm",
                "bài thi gần nhất", "báo cáo gần nhất", "điểm tổng kết", "điểm khóa luận"
            ]):
                tool_results["diem_so_sinh_vien"] = cls.get_student_grades(user_id)

            # 4. Hỏi về đề tài, GVHD, trạng thái đăng ký
            if any(k in q_lower for k in ["đề tài của em", "đồ án của em", "thực tập của em", "giảng viên hướng dẫn", "gvhd", "trạng thái", "phân công"]):
                tool_results["de_tai_sinh_vien"] = cls.get_student_topic(user_id)

            # 5. Hỏi về danh sách báo cáo, nhận xét, tiến độ đã nộp
            if any(k in q_lower for k in ["báo cáo", "tiến độ", "nhận xét", "đã nộp", "nhật ký"]):
                tool_results["bao_cao_da_nop"] = cls.get_student_reports(user_id)

            # 6. Hỏi về hạn chót, deadline, thời gian
            if any(k in q_lower for k in ["hạn", "deadline", "thời gian", "khi nào", "mốc"]):
                tool_results["moc_thoi_gian_hoc_vu"] = cls.get_student_deadlines()

            # 7. Hỏi về đề xuất đề tài
            if any(k in q_lower for k in ["đề xuất", "yêu cầu đề tài"]):
                tool_results["de_xuat_da_gui"] = cls.get_student_proposals(user_id)

        elif role == "teacher":
            # 1. Báo cáo cụ thể của sinh viên
            specific_rep = cls.detect_and_get_specific_report(query, user_id, role)
            if specific_rep:
                tool_results["bao_cao_cu_the_duoc_hoi"] = specific_rep

            # 2. Hỏi về sinh viên hướng dẫn
            if any(k in q_lower for k in ["sinh viên", "danh sách", "hướng dẫn", "nhóm"]):
                tool_results["sinh_vien_huong_dan"] = cls.get_teacher_supervised_students(teacher_id=user_id)

            # 3. Hỏi về đề tài phụ trách
            if any(k in q_lower for k in ["đề tài", "đồ án", "môn học"]):
                tool_results["de_tai_phu_trach"] = cls.get_teacher_assigned_topics(teacher_id=user_id)

            # 4. Hỏi về báo cáo chờ duyệt, nhận xét
            if any(k in q_lower for k in ["chưa nhận xét", "chưa chấm", "chờ duyệt", "báo cáo"]):
                tool_results["bao_cao_cho_duyet"] = cls.get_teacher_pending_reviews(teacher_id=user_id)
                tool_results["de_xuat_cho_duyet"] = cls.get_teacher_pending_proposals(teacher_id=user_id)

            # 5. Mốc thời hạn học vụ
            if any(k in q_lower for k in ["hạn", "deadline", "thời gian"]):
                tool_results["moc_thoi_gian_hoc_vu"] = cls.get_student_deadlines()

        elif role == "admin":
            # Thống kê, tổng quan
            if any(k in q_lower for k in ["thống kê", "tổng quan", "bao nhiêu", "số lượng", "tình hình", "tiến độ"]):
                tool_results["thong_ke_he_thong"] = cls.get_admin_system_overview()

            # Mốc thời hạn học vụ
            if any(k in q_lower for k in ["hạn", "cấu hình", "thời gian"]):
                tool_results["moc_thoi_gian_hoc_vu"] = cls.get_student_deadlines()

        return tool_results


chat_tool_service = ChatToolService()

