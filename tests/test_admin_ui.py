"""Admin UI regressions. API writes are mocked; no database is modified.

Run: python -B -m unittest discover -s tests -v
"""
from contextlib import ExitStack
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from frontend import api_client
from frontend.admin_components import SECTIONS


ADMIN = {"id": "a", "username": "admin", "name": "Admin", "email": "admin@example.test", "role": "admin"}
TEACHER = {"id": "t", "username": "teacher", "name": "Teacher", "email": "teacher@example.test", "role": "teacher"}
STUDENT = {"id": "s", "username": "student", "name": "Student", "email": "student@example.test", "role": "student"}
APP = str(Path(__file__).resolve().parents[1] / "frontend" / "app.py")


class AdminUIRegressionTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        reads = {
            "get_users": [ADMIN, TEACHER, STUDENT],
            "get_topics": [{"id": "topic", "department": "CNTT", "title": "Topic", "currentStudents": 0}],
            "get_report_statistics": {"totalReports": 4, "gradedReports": 2, "averageGrade": 7.5},
            "get_majors": [{"id": "it", "name": "CNTT"}],
            "get_semesters": [{"id": "sem", "name": "Học kỳ 1", "status": "Đang diễn ra"}],
            "get_faculties": [{"id": "faculty", "name": "Khoa CNTT"}],
            "get_classes": [{"id": "class", "name": "Lớp CNTT"}],
            "get_system_config": {"id": "config", "register_deadline": "2026-06-01", "submit_deadline": "2026-07-01", "max_students_per_topic": 2, "max_topics_per_student": 1, "is_maintenance": False},
            "get_reports": [], "get_proposals": [], "get_notifications": [],
            "export_reports_excel_bytes": b"",
        }
        self.api = {
            name: self.stack.enter_context(patch.object(api_client, name, return_value=value))
            for name, value in reads.items()
        }
        for name in ("create_user", "reset_password", "delete_user", "create_semester", "delete_semester", "create_faculty", "create_major", "update_system_config"):
            self.api[name] = self.stack.enter_context(patch.object(api_client, name, return_value=(True, {})))
        self.at = AppTest.from_file(APP, default_timeout=15)
        self.at.session_state.user = dict(ADMIN)
        self.at.session_state.role = "admin"
        self.active_section = "Tổng quan"
        self.at.run()
        self.assert_clean()

    def assert_clean(self):
        self.assertEqual([e.message for e in self.at.exception], [])

    def section(self, name):
        # Native tabs are rendered together; scope assertions/actions to their content.
        self.active_section = name
        self.at.run()
        self.assert_clean()
        self.assertEqual(self.scope.label, name)

    @property
    def scope(self):
        return next(tab for tab in self.at.main.tabs if tab.label == self.active_section)

    def widget(self, kind, label):
        return next(w for w in getattr(self.scope, kind) if w.label == label)

    def click(self, label):
        self.widget("button", label).click().run()
        self.assert_clean()

    def test_all_sections_and_live_values(self):
        self.assertTrue(set(SECTIONS).issubset({tab.label for tab in self.at.main.tabs}))
        self.assertEqual([b.label for b in self.at.sidebar.button], ["Đăng xuất"])
        self.assertFalse(self.at.sidebar.tabs)
        self.assertEqual([m.value for m in self.at.metric], ["3", "1", "1", "1"])
        self.assertEqual(self.at.dataframe[0].value.iloc[2]["Giá trị"], "7.5 / 10")
        for section in SECTIONS:
            self.section(section)
        for name in ("create_user", "reset_password", "delete_user", "create_semester", "delete_semester", "create_faculty", "create_major", "update_system_config"):
            self.api[name].assert_not_called()

    def test_user_filter_and_selected_actions(self):
        self.section("Người dùng")
        self.assertFalse(any(b.label == "Xóa tài khoản" for b in self.at.button))
        self.widget("selectbox", "Lọc theo vai trò").set_value("teacher").run()
        self.assertEqual(len(self.scope.dataframe[0].value), 1)
        self.assertEqual(self.scope.dataframe[0].value.iloc[0]["Tên đăng nhập"], "teacher")
        self.click("Đặt lại mật khẩu")
        self.api["reset_password"].assert_called_once_with("t", "123")
        self.click("Xóa tài khoản")
        self.api["delete_user"].assert_called_once_with("t")

    def test_create_user_validation_and_payload(self):
        self.section("Người dùng")
        self.click("Lưu người dùng")
        self.api["create_user"].assert_not_called()
        self.assertTrue(self.at.error)
        for label, value in (("Tên đăng nhập *", " new-user "), ("Họ và tên *", " New User "), ("Email *", " user@example.test "), ("Mật khẩu ban đầu", "unchanged-password")):
            self.widget("text_input", label).set_value(value)
        self.click("Lưu người dùng")
        self.api["create_user"].assert_called_once_with({
            "username": "new-user", "name": "New User", "email": "user@example.test",
            "password": "unchanged-password", "role": "student", "majorId": "it",
        })

    def test_user_api_errors_are_visible(self):
        self.section("Người dùng")
        self.widget("selectbox", "Tài khoản").set_value("s").run()
        for action, method in (("Đặt lại mật khẩu", "reset_password"), ("Xóa tài khoản", "delete_user")):
            self.api[method].return_value = (False, "API failure")
            self.click(action)
            self.assertIn("API failure", self.at.error[0].value)

    def test_academic_payloads_and_delete(self):
        self.section("Danh mục đào tạo")
        self.widget("text_input", "Tên học kỳ mới").set_value("Học kỳ mới")
        self.widget("selectbox", "Trạng thái").set_value("Đã lưu trữ")
        self.click("Thêm học kỳ")
        self.api["create_semester"].assert_called_once_with({"name": "Học kỳ mới", "status": "Đã lưu trữ"})
        self.click("Xóa học kỳ")
        self.api["delete_semester"].assert_called_once_with("sem")
        self.widget("text_input", "Mã khoa").set_value("SCI")
        self.widget("text_input", "Tên khoa").set_value("Khoa học")
        self.click("Thêm khoa")
        self.api["create_faculty"].assert_called_once_with({"id": "SCI", "name": "Khoa học"})
        self.widget("text_input", "Mã bộ môn / Chuyên ngành").set_value("CS")
        self.widget("text_input", "Tên bộ môn / Chuyên ngành").set_value("Máy tính")
        self.click("Thêm bộ môn")
        self.api["create_major"].assert_called_once_with({"id": "CS", "name": "Máy tính"})

    def test_config_payload_and_errors(self):
        self.section("Cấu hình hệ thống")
        self.widget("text_input", "Hạn đăng ký đề tài").set_value("2026-09-30")
        self.widget("text_input", "Hạn nộp báo cáo / Luận văn").set_value("2026-10-30")
        self.widget("number_input", "Sinh viên tối đa trên một đề tài").set_value(3)
        self.widget("number_input", "Đề tài tối đa mỗi sinh viên").set_value(2)
        self.widget("checkbox", "Bật chế độ bảo trì").check()
        self.api["update_system_config"].return_value = (False, "API failure")
        self.click("Lưu cấu hình")
        self.api["update_system_config"].assert_called_once_with("config", {
            "register_deadline": "2026-09-30", "submit_deadline": "2026-10-30",
            "max_students_per_topic": 3, "max_topics_per_student": 2, "is_maintenance": True,
        })
        self.assertIn("API failure", self.at.error[0].value)

    def test_empty_data_in_every_section(self):
        for name in ("get_users", "get_topics", "get_majors", "get_semesters", "get_faculties", "get_classes"):
            self.api[name].return_value = []
        self.api["get_report_statistics"].return_value = {}
        self.api["get_system_config"].return_value = {}
        for section in SECTIONS:
            self.section(section)

    def test_role_switch_and_css_isolation(self):
        for role in ("teacher", "student", "admin"):
            self.at.selectbox(key="role_switcher").set_value(role).run()
            self.assert_clean()
            self.assertEqual(self.at.session_state.role, role)
            self.assertEqual(self.at.session_state.user, ADMIN)
            markup = "\n".join(m.value for m in self.at.markdown)
            if role == "admin":
                self.assertIn("--admin-primary:", markup)
                self.assertNotIn("linear-gradient", markup)
            else:
                self.assertNotIn("--admin-primary:", markup)
                self.assertIn("linear-gradient", markup)

    def test_logout_preserves_original_session_contract(self):
        self.at.session_state.chat_history = [{"role": "user", "content": "test"}]
        next(b for b in self.at.sidebar.button if b.label == "Đăng xuất").click().run()
        self.assert_clean()
        self.assertIsNone(self.at.session_state.user)
        self.assertIsNone(self.at.session_state.role)
        self.assertEqual(self.at.session_state.chat_history, [])
        self.assertFalse(self.at.radio)
        self.assertNotIn("--admin-primary:", "\n".join(m.value for m in self.at.markdown))


if __name__ == "__main__":
    unittest.main()
