"""Student proposal interactions; all API writes are mocked."""
from contextlib import ExitStack
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from frontend import api_client


class StudentSimilarityUITests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        reads = {
            "get_users": [{"id": "t", "name": "Giảng viên", "email": "teacher@example.test"}],
            "get_topics": [], "get_majors": [], "get_reports": [],
            "get_proposals": [], "get_notifications": [],
        }
        self.api = {
            name: self.stack.enter_context(patch.object(api_client, name, return_value=value))
            for name, value in reads.items()
        }
        self.api["create_proposal"] = self.stack.enter_context(
            patch.object(api_client, "create_proposal", return_value=(True, {}))
        )
        self.api["find_similar_topics"] = self.stack.enter_context(patch.object(
            api_client, "find_similar_topics", return_value=(True, {
                "status": "ok", "results": [{"topic_id": "a", "title": "Hệ thống điểm danh bằng khuôn mặt",
                                            "description": "Tự động ghi nhận sinh viên tham dự.", "similarity_score": 0.89}],
            }),
        ))
        path = Path(__file__).resolve().parents[1] / "frontend" / "app.py"
        self.at = AppTest.from_file(str(path), default_timeout=15)
        self.at.session_state.user = {"id": "s", "name": "Sinh viên", "username": "s", "role": "student"}
        self.at.session_state.role = "student"
        self.at.run()
        self.assert_clean()

    def assert_clean(self):
        self.assertEqual([e.message for e in self.at.exception], [])

    def widget(self, kind, label):
        return next(w for w in getattr(self.at, kind) if w.label == label)

    def fill(self):
        self.widget("text_input", "Tên đề tài đề xuất:").set_value("Điểm danh sinh viên bằng AI")
        self.widget("text_area", "Mô tả mục tiêu, bài toán và công nghệ dự kiến:").set_value(
            "Sử dụng camera nhận diện khuôn mặt để điểm danh sinh viên."
        )

    def click(self, label):
        self.widget("button", label).click().run()
        self.assert_clean()

    def test_check_is_optional_and_does_not_submit(self):
        self.fill()
        self.click("Kiểm tra đề tài tương tự")
        self.api["find_similar_topics"].assert_called_once()
        self.api["create_proposal"].assert_not_called()
        self.assertTrue(any("89%" in item.value for item in self.at.caption))
        self.assertTrue(any("không phải kết luận đạo văn" in item.value for item in self.at.caption))
        self.click("📨 Gửi đề xuất tới Giảng viên")
        self.api["create_proposal"].assert_called_once_with({
            "studentId": "s", "teacherId": "t", "topicTitle": "Điểm danh sinh viên bằng AI",
            "description": "Sử dụng camera nhận diện khuôn mặt để điểm danh sinh viên.", "type": "Luận văn",
        })

    def test_submit_without_check_remains_available(self):
        self.fill()
        self.click("📨 Gửi đề xuất tới Giảng viên")
        self.api["find_similar_topics"].assert_not_called()
        self.api["create_proposal"].assert_called_once()

    def test_blank_inputs_do_not_call_api(self):
        self.click("Kiểm tra đề tài tương tự")
        self.api["find_similar_topics"].assert_not_called()
        self.assertTrue(self.at.warning)
        self.widget("text_input", "Tên đề tài đề xuất:").set_value("Đề tài")
        self.click("Kiểm tra đề tài tương tự")
        self.api["find_similar_topics"].assert_not_called()

    def test_api_error_does_not_block_submission(self):
        self.fill()
        self.api["find_similar_topics"].return_value = (False, "Chức năng tạm thời chưa sẵn sàng.")
        self.click("Kiểm tra đề tài tương tự")
        self.assertIn("chưa sẵn sàng", self.at.warning[0].value)
        self.click("📨 Gửi đề xuất tới Giảng viên")
        self.api["create_proposal"].assert_called_once()

    def test_empty_database_and_no_matches_have_distinct_messages(self):
        self.fill()
        for status, expected in (("empty_database", "chưa có đề tài để đối chiếu"), ("no_matches", "vượt ngưỡng")):
            self.api["find_similar_topics"].return_value = (True, {"results": [], "status": status})
            self.click("Kiểm tra đề tài tương tự")
            self.assertTrue(any(expected in item.value for item in self.at.info))

    def test_new_form_action_does_not_reuse_old_result(self):
        self.fill()
        self.click("Kiểm tra đề tài tương tự")
        self.assertTrue(any("89%" in item.value for item in self.at.caption))
        self.widget("text_input", "Tên đề tài đề xuất:").set_value("Một đề tài khác").run()
        self.assertFalse(any("89%" in item.value for item in self.at.caption))
        self.api["find_similar_topics"].assert_called_once()

    def test_no_teacher_can_check_but_cannot_submit(self):
        self.api["get_users"].return_value = []
        self.at.run()
        self.fill()
        self.click("Kiểm tra đề tài tương tự")
        self.api["find_similar_topics"].assert_called_once()
        self.click("📨 Gửi đề xuất tới Giảng viên")
        self.api["create_proposal"].assert_not_called()
        self.assertTrue(self.at.error)


if __name__ == "__main__":
    unittest.main()
