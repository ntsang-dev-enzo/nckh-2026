"""
Unit and Integration Tests for AI Academic Assistant (NCKH 2026)
=================================================================
Kiểm thử toàn diện 10 tiêu chí theo Testing Matrix:
1. Quản lý hội thoại và cách ly quyền sở hữu (Conversation CRUD & Ownership Isolation).
2. Sinh viên không thể xem dữ liệu đồ án/báo cáo của sinh viên khác.
3. Giảng viên không thể xem sinh viên/báo cáo của giảng viên khác.
4. Sinh viên không được xem nhận xét nội bộ hoặc thông tin mật của Giảng viên.
5. Bảo vệ chống giả mạo danh tính (Server-Side Authorization).
6. Hoạt động chính xác của bộ công cụ tra cứu MySQL (ChatToolService).
7. Hoạt động của Route Registry và cơ chế tạo nút liên kết nội bộ (Internal Links).
8. Khả năng sinh dữ liệu dự phòng ngoại tuyến an toàn (Offline Zero-Crash Fallback).
9. Luồng gọi API Endpoint Streaming SSE.
10. Tính toàn vẹn của cơ sở dữ liệu và không ảnh hưởng đến các chức năng cũ.
"""

import unittest
import json
import sqlite3
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend import config
from backend.database import db
from backend.migrations.chat_history_migration import ensure_chat_history_tables
from backend.services.academic_chat_service import academic_chat_service, ROUTE_REGISTRY
from backend.services.chat_tool_service import chat_tool_service
from backend.routers.chat import router as chat_router


class AcademicChatTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Thiết lập cơ sở dữ liệu test SQLite cách ly
        ensure_chat_history_tables(db)

        cls.app = FastAPI()
        cls.app.include_router(chat_router)
        cls.client = TestClient(cls.app)

        # Đảm bảo có tài khoản test trong users
        cls.student_a = "B2109432"
        cls.student_b = "B2113333"
        cls.teacher_a = "E4zlD0sJomI"
        cls.teacher_b = "ef0iD-Qcwn8"
        cls.admin_user = "1"

    # -------------------------------------------------------------------------
    # TEST 1: QUẢN LÝ HỘI THOẠI VÀ CÁCH LY QUYỀN SỞ HỮU (OWNERSHIP ISOLATION)
    # -------------------------------------------------------------------------
    def test_conversation_crud_and_isolation(self):
        # Sinh viên A tạo cuộc trò chuyện
        conv_a = academic_chat_service.create_conversation(
            owner_user_id=self.student_a,
            role="student",
            title="Đồ án Web AI của A"
        )
        self.assertIsNotNone(conv_a.get("id"))
        conv_a_id = conv_a["id"]

        # Sinh viên B KHÔNG THỂ lấy cuộc trò chuyện của A
        conv_b_view = academic_chat_service.get_conversation(conv_a_id, owner_user_id=self.student_b)
        self.assertIsNone(conv_b_view, "Sinh viên B không được phép xem cuộc trò chuyện của Sinh viên A!")

        # Sinh viên B KHÔNG THỂ đổi tên cuộc trò chuyện của A
        renamed = academic_chat_service.rename_conversation(conv_a_id, owner_user_id=self.student_b, new_title="B hack A")
        self.assertFalse(renamed)

        # Sinh viên B KHÔNG THỂ xóa cuộc trò chuyện của A
        deleted = academic_chat_service.delete_conversation(conv_a_id, owner_user_id=self.student_b)
        self.assertFalse(deleted)

        # Sinh viên A đổi tên thành công
        renamed_ok = academic_chat_service.rename_conversation(conv_a_id, owner_user_id=self.student_a, new_title="Đồ án mới của A")
        self.assertTrue(renamed_ok)

        # Sinh viên A thêm tin nhắn và đọc lại
        msg = academic_chat_service.add_message(
            conv_id=conv_a_id,
            sender="user",
            content="Xin chào trợ lý AI"
        )
        self.assertIsNotNone(msg.get("id"))

        msgs_a = academic_chat_service.get_messages(conv_a_id, owner_user_id=self.student_a)
        self.assertEqual(len(msgs_a), 1)

        # Sinh viên B KHÔNG THỂ đọc tin nhắn của A
        msgs_b = academic_chat_service.get_messages(conv_a_id, owner_user_id=self.student_b)
        self.assertEqual(len(msgs_b), 0)

        # Dọn dẹp
        academic_chat_service.delete_conversation(conv_a_id, owner_user_id=self.student_a)

    # -------------------------------------------------------------------------
    # TEST 2: CÁCH LY DỮ LIỆU ĐỒ ÁN VÀ TIẾN ĐỘ GIỮA CÁC SINH VIÊN
    # -------------------------------------------------------------------------
    def test_student_data_isolation(self):
        # Lấy đề tài của Sinh viên A
        topic_a = chat_tool_service.get_student_topic(self.student_a)
        # Lấy đề tài của Sinh viên B
        topic_b = chat_tool_service.get_student_topic(self.student_b)

        # Báo cáo của Sinh viên B
        reports_b = chat_tool_service.get_student_reports(self.student_b)
        # Đảm bảo toàn bộ báo cáo trả về đều là của chính Sinh viên B
        for rep in reports_b:
            raw_check = db.fetch_one("SELECT student_id FROM topic_reports WHERE id = %s", (rep["ma_bao_cao"],))
            if raw_check:
                self.assertEqual(raw_check["student_id"], self.student_b)

    # -------------------------------------------------------------------------
    # TEST 3: CÁCH LY DỮ LIỆU GIẢNG VIÊN VÀ SINH VIÊN HƯỚNG DẪN
    # -------------------------------------------------------------------------
    def test_teacher_supervised_students_isolation(self):
        students_tc_a = chat_tool_service.get_teacher_supervised_students(self.teacher_a)
        students_tc_b = chat_tool_service.get_teacher_supervised_students(self.teacher_b)

        # Không được có sự trùng lặp đề tài của GV A sang kết quả GV B
        topics_a = chat_tool_service.get_teacher_assigned_topics(self.teacher_a)
        topics_b = chat_tool_service.get_teacher_assigned_topics(self.teacher_b)

        topics_a_ids = {t["ma_de_tai"] for t in topics_a}
        topics_b_ids = {t["ma_de_tai"] for t in topics_b}

        # Hai giảng viên khác nhau có danh sách đề tài tách biệt
        intersection = topics_a_ids.intersection(topics_b_ids)
        self.assertEqual(len(intersection), 0, "Dữ liệu đề tài giữa các giảng viên bị rò rỉ!")

    # -------------------------------------------------------------------------
    # TEST 4: SERVER-SIDE AUTHORIZATION & CHỐNG GIẢ MẠO IDENTITY TRÊN API
    # -------------------------------------------------------------------------
    def test_server_side_authorization_on_api(self):
        # 1. Người dùng không tồn tại
        res = self.client.get("/api/chat/conversations", params={"userId": "unknown_user_999", "role": "student"})
        self.assertEqual(res.status_code, 401)

        # 2. Sinh viên cố gắng khai báo giả mạo vai trò "teacher"
        res_impersonate = self.client.get("/api/chat/conversations", params={"userId": self.student_a, "role": "teacher"})
        self.assertEqual(res_impersonate.status_code, 403, "Phải từ chối khi vai trò khai báo không khớp với DB!")

        # 3. Sinh viên khai báo đúng vai trò "student"
        res_ok = self.client.get("/api/chat/conversations", params={"userId": self.student_a, "role": "student"})
        self.assertEqual(res_ok.status_code, 200)

    # -------------------------------------------------------------------------
    # TEST 5: ROUTE REGISTRY VÀ INTERNAL LINKS
    # -------------------------------------------------------------------------
    def test_route_registry_and_links(self):
        # Kiểm tra danh mục routes hợp lệ
        res = self.client.get("/api/chat/routes", params={"role": "student"})
        self.assertEqual(res.status_code, 200)
        data = res.json()["routes"]

        self.assertIn("student.available_topics", data)
        self.assertIn("student.my_topic", data)
        self.assertNotIn("teacher.dashboard", data, "Route của Giảng viên không được xuất hiện cho Sinh viên!")

        # Route teacher
        res_tc = self.client.get("/api/chat/routes", params={"role": "teacher"})
        data_tc = res_tc.json()["routes"]
        self.assertIn("teacher.dashboard", data_tc)
        self.assertNotIn("student.available_topics", data_tc)

    # -------------------------------------------------------------------------
    # TEST 6: CHAT TOOL SERVICE (DETERMINISTIC TOOLS)
    # -------------------------------------------------------------------------
    def test_chat_tool_service_queries(self):
        # Test student profile
        profile = chat_tool_service.get_student_profile(self.student_a)
        self.assertEqual(profile.get("mssv"), self.student_a)

        # Test deadlines
        deadlines = chat_tool_service.get_student_deadlines()
        self.assertIn("han_dang_ky", deadlines)

        # Test admin overview
        stats = chat_tool_service.get_admin_system_overview()
        self.assertGreater(stats.get("tong_nguoi_dung", 0), 0)
        self.assertGreater(stats.get("tong_so_de_tai", 0), 0)

    # -------------------------------------------------------------------------
    # TEST 7: OFFLINE ZERO-CRASH FALLBACK
    # -------------------------------------------------------------------------
    def test_offline_fallback_generation(self):
        # Kiểm tra hàm sinh câu trả lời dự phòng khi AI offline
        fallback = academic_chat_service._build_offline_fallback(
            query="Em muốn nộp báo cáo",
            internal_data={"de_tai": {"ten": "Đề tài A"}},
            sources=[{"title": "Quy chế đồ án", "excerpt": "Sinh viên cần nộp trước deadline."}],
            role="student"
        )
        self.assertIn("Hệ thống đã tra cứu", fallback)
        self.assertIn("student.my_topic", fallback)

    # -------------------------------------------------------------------------
    # TEST 8: BỘ GIẢI QUYẾT CÂU HỎI SOẠN SẴN TỨC THÌ (INSTANT FAQ RESOLUTION)
    # -------------------------------------------------------------------------
    def test_instant_faq_resolver_and_zero_trust(self):
        # 1. Kiểm tra xác định key theo câu hỏi
        key_cond = academic_chat_service.resolve_faq_key("Em muốn đăng ký đồ án tốt nghiệp cần điều kiện gì?", "student")
        self.assertEqual(key_cond, "student_conditions")

        key_prog = academic_chat_service.resolve_faq_key("Đề tài của em hiện tại đang ở trạng thái nào?", "student")
        self.assertEqual(key_prog, "student_progress")

        key_tc_students = academic_chat_service.resolve_faq_key("Tôi đang hướng dẫn những sinh viên nào?", "teacher")
        self.assertEqual(key_tc_students, "teacher_students")

        key_admin_ov = academic_chat_service.resolve_faq_key("Thống kê tổng quan số lượng sinh viên, giảng viên", "admin")
        self.assertEqual(key_admin_ov, "admin_overview")

        # 2. Sinh viên A tra cứu tiến độ cá nhân tức thì (<50ms)
        user_st_a = {"id": self.student_a, "name": "Nguyễn Văn A", "role": "student"}
        res_a = academic_chat_service.get_instant_faq_answer("student_progress", user_st_a, conv_id=None, save_messages=False)
        self.assertTrue(res_a["ok"])
        self.assertTrue("THÔNG TIN TIẾN ĐỘ" in res_a["answer"] or "THÔNG BÁO TÌNH TRẠNG ĐỀ TÀI" in res_a["answer"])
        self.assertTrue(len(res_a["internal_links"]) > 0)

        # 3. Giảng viên A tra cứu sinh viên hướng dẫn tức thì
        user_tc_a = {"id": self.teacher_a, "name": "Thầy A", "role": "teacher"}
        res_tc = academic_chat_service.get_instant_faq_answer("teacher_students", user_tc_a, conv_id=None, save_messages=False)
        self.assertTrue(res_tc["ok"])
        self.assertIn("teacher.dashboard", [l["route_key"] for l in res_tc["internal_links"]])

        # 4. Quản trị viên tra cứu tổng quan tức thì
        user_adm = {"id": self.admin_user, "name": "Admin", "role": "admin"}
        res_adm = academic_chat_service.get_instant_faq_answer("admin_overview", user_adm, conv_id=None, save_messages=False)
        self.assertTrue(res_adm["ok"])
        self.assertIn("THỐNG KÊ TỔNG QUAN", res_adm["answer"])
        self.assertIn("admin.overview", [l["route_key"] for l in res_adm["internal_links"]])

    # -------------------------------------------------------------------------
    # TEST 9: API ENDPOINT INSTANT FAQ (POST /api/chat/instant-faq)
    # -------------------------------------------------------------------------
    def test_instant_faq_api_endpoint(self):
        # Tạo phiên hội thoại test
        conv = academic_chat_service.create_conversation(self.student_a, "student", "Phiên test FAQ")
        conv_id = conv["id"]

        # Gọi endpoint instant-faq
        payload = {
            "conversationId": conv_id,
            "promptKey": "student_conditions",
            "userId": self.student_a,
            "role": "student"
        }
        res = self.client.post("/api/chat/instant-faq", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("ok"))
        self.assertIn("QUY ĐỊNH & ĐIỀU KIỆN", data.get("answer", ""))
        self.assertGreater(len(data.get("internal_links", [])), 0)
        self.assertGreater(len(data.get("sources", [])), 0)

        # Kiểm tra tin nhắn đã được lưu vào database
        msgs = academic_chat_service.get_messages(conv_id, self.student_a)
        self.assertEqual(len(msgs), 2)  # 1 User message + 1 Assistant message
        self.assertEqual(msgs[0]["sender"], "user")
        self.assertEqual(msgs[1]["sender"], "assistant")

        # Dọn dẹp
        academic_chat_service.delete_conversation(conv_id, self.student_a)

    # -------------------------------------------------------------------------
    # TEST 10: STREAMING TỰ ĐỘNG BẮT INSTANT FAQ KHÔNG GỌI OLLAMA
    # -------------------------------------------------------------------------
    def test_instant_faq_in_streaming(self):
        conv = academic_chat_service.create_conversation(self.student_a, "student", "Phiên test Stream FAQ")
        conv_id = conv["id"]

        user_st_a = {"id": self.student_a, "name": "Nguyễn Văn A", "role": "student"}
        # Gửi câu hỏi khớp với danh mục soạn sẵn
        stream = academic_chat_service.generate_chat_stream(
            conv_id=conv_id,
            user_message="Báo cáo tốt nghiệp chuẩn theo mẫu khoa CNTT gồm những chương nào?",
            user=user_st_a
        )

        tokens = []
        done_event = None
        for event in stream:
            if event.get("type") == "token":
                tokens.append(event.get("token"))
            elif event.get("type") == "done":
                done_event = event

        full_output = "".join(tokens)
        self.assertIn("CẤU TRÚC BÁO CÁO TỐT NGHIỆP CHUẨN 5 CHƯƠNG", full_output)
        self.assertIsNotNone(done_event)
        self.assertIn("student.my_topic", [l["route_key"] for l in done_event.get("internal_links", [])])

        # Dọn dẹp
        academic_chat_service.delete_conversation(conv_id, self.student_a)

    # -------------------------------------------------------------------------
    # TEST 11: TRA CỨU TRỰC TIẾP THÔNG TIN CÁ NHÂN & ĐIỂM SỐ (KHÔNG ÉP TRÍCH XUẤT TÀI LIỆU)
    # -------------------------------------------------------------------------
    def test_direct_personal_queries_and_student_info(self):
        # 1. Kiểm tra nhận diện câu hỏi cá nhân trực tiếp (Skip RAG để tránh nhiễu)
        self.assertTrue(academic_chat_service.is_direct_personal_query("mã sinh viên tôi là gì?"))
        self.assertTrue(academic_chat_service.is_direct_personal_query("tôi học lớp nào?"))
        self.assertTrue(academic_chat_service.is_direct_personal_query("điểm bài thi gần nhất là bao nhiêu?"))
        self.assertTrue(academic_chat_service.is_direct_personal_query("chào bạn"))
        self.assertFalse(academic_chat_service.is_direct_personal_query("quy trình thực hiện đề tài tốt nghiệp thế nào?"))

        # 2. Kiểm tra bộ công cụ lấy điểm thi / điểm bài nộp
        grades_res = chat_tool_service.get_student_grades(self.student_a)
        self.assertIn("co_du_lieu_diem", grades_res)
        self.assertIn("cac_bai_da_cham_diem", grades_res)

        # 3. Kiểm tra System Prompt chứa đầy đủ User Context (MSSV, tên, lớp, chuyên ngành)
        user_st_a = {
            "id": self.student_a,
            "name": "Nguyễn Văn A",
            "role": "student",
            "class_id": "DI21V7A1",
            "email": "vana@student.edu.vn"
        }
        prompt = academic_chat_service.build_system_prompt("student", "Nguyễn Văn A", user_st_a)
        self.assertIn(self.student_a, prompt)
        self.assertIn("DI21V7A1", prompt)
        self.assertIn("Nguyễn Văn A", prompt)
        self.assertIn("THÔNG TIN TÀI KHOẢN ĐANG TRÒ CHUYỆN", prompt)

    # -------------------------------------------------------------------------
    # TEST 12: CÔ LẬP NỘI DUNG KHI HỎI VỀ 1 BÀI BÁO CÁO CỤ THỂ
    # -------------------------------------------------------------------------
    def test_specific_report_isolation(self):
        # Lấy topic_id hợp lệ có sẵn trong DB để thỏa mãn ràng buộc khóa ngoại
        existing_top = db.fetch_one("SELECT id FROM topics LIMIT 1")
        valid_topic_id = str(existing_top["id"]) if existing_top else "7070"

        db.execute("""
            INSERT INTO topic_reports (id, topic_id, student_id, file_name, file_type, summary, grade, comments, status, extracted_text)
            VALUES (99991, %s, %s, 'bao_cao_dac_ta_module_ai.docx', 'docx', 'Bản tóm tắt hệ thống AI', 9.0, 'Rất tốt', 'graded', 'Nội dung chi tiết về thuật toán Transformer và RAG')
        """, (valid_topic_id, self.student_b))
        db.execute("""
            INSERT INTO topic_reports (id, topic_id, student_id, file_name, file_type, summary, grade, comments, status, extracted_text)
            VALUES (99992, %s, %s, 'bao_cao_kiem_thu_he_thong.docx', 'docx', 'Bản tóm tắt kiểm thử phần mềm', 8.0, 'Đạt', 'graded', 'Nội dung kiểm thử Unit test')
        """, (valid_topic_id, self.student_b))

        try:
            # Sinh viên B hỏi về CỤ THỂ bài báo cáo số 99991
            rep = chat_tool_service.detect_and_get_specific_report("nói cho tôi về báo cáo số 99991", self.student_b, "student")
            self.assertIsNotNone(rep)
            self.assertEqual(rep["ma_bao_cao"], 99991)
            self.assertEqual(rep["ten_file"], "bao_cao_dac_ta_module_ai.docx")
            self.assertIn("Transformer", rep["trich_yeu_van_ban_file"])
            # Đảm bảo KHÔNG TRỘN LẪN nội dung của bài 99992
            self.assertNotIn("Unit test", rep["trich_yeu_van_ban_file"])

            # Sinh viên A KHÔNG THỂ trích xuất bài báo cáo của Sinh viên B (Zero Trust)
            rep_leak = chat_tool_service.detect_and_get_specific_report("nói cho tôi về báo cáo số 99991", self.student_a, "student")
            self.assertIsNone(rep_leak, "Sinh viên A không được phép trích xuất bài báo cáo của Sinh viên B!")

            # Sinh viên B hỏi theo tên file
            rep_file = chat_tool_service.detect_and_get_specific_report("nội dung file bao_cao_kiem_thu_he_thong.docx", self.student_b, "student")
            self.assertIsNotNone(rep_file)
            self.assertEqual(rep_file["ma_bao_cao"], 99992)
            self.assertIn("Unit test", rep_file["trich_yeu_van_ban_file"])
            self.assertNotIn("Transformer", rep_file["trich_yeu_van_ban_file"])

        finally:
            # Dọn dẹp dữ liệu test
            db.execute("DELETE FROM topic_reports WHERE id IN (99991, 99992)")

    # -------------------------------------------------------------------------
    # TEST 13: BỘ NHỚ HỘI THOẠI ĐA LƯỢT (CONVERSATIONAL MEMORY UP TO 16 TURNS)
    # -------------------------------------------------------------------------
    def test_conversational_memory_and_dialog_history(self):
        conv = academic_chat_service.create_conversation(self.student_a, "student", "Hội thoại nhớ ngữ cảnh")
        conv_id = conv["id"]

        try:
            # Thêm các lượt tin nhắn trao đổi
            for i in range(5):
                academic_chat_service.add_message(conv_id, "user", f"Tôi đang xây dựng phân hệ số {i+1} về công nghệ microservices")
                academic_chat_service.add_message(conv_id, "assistant", f"Ghi nhận bạn đang làm module số {i+1} với công nghệ microservices")

            # Lấy tin nhắn với limit 16
            history = academic_chat_service.get_messages(conv_id, self.student_a, limit=16)
            self.assertEqual(len(history), 10)
            self.assertIn("phân hệ số 1", history[0]["content"])
            self.assertIn("module số 5", history[-1]["content"])
        finally:
            academic_chat_service.delete_conversation(conv_id, self.student_a)


if __name__ == "__main__":
    unittest.main()

