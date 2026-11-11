import io
import re
import base64
import unittest
import docx
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.doc_parser import (
    extract_text_from_docx,
    extract_text_from_pdf,
    extract_text_from_odt,
    extract_text_from_upload,
)
from backend.services.ai_summary_service import (
    generate_report_summary,
    detect_compute_device,
    clean_emojis,
)
from backend.database import db

EMOJI_REGEX = re.compile(r"[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf]")

class TestReportSummary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def _create_sample_docx(self) -> bytes:
        """Helper to create a realistic mock project report in docx format."""
        doc = docx.Document()
        doc.add_heading("BÁO CÁO ĐỒ ÁN TỐT NGHIỆP", level=0)
        doc.add_heading("CHƯƠNG 1: TỔNG QUAN VÀ MỤC TIÊU ĐỀ TÀI", level=1)
        doc.add_paragraph(
            "Mục tiêu đề tài là xây dựng hệ thống tự động hóa quy trình quản lý đề tài tốt nghiệp cho sinh viên và giảng viên. "
            "Đề tài giải quyết bài toán tra cứu thông tin đề tài, kiểm soát tính mới, và hỗ trợ nộp báo cáo trực tuyến."
        )
        doc.add_heading("CHƯƠNG 2: NỘI DUNG VÀ QUY TRÌNH THỰC HIỆN", level=1)
        doc.add_paragraph(
            "Nội dung thực hiện bao gồm khảo sát quy trình quản lý đào tạo hiện tại, phân tích yêu cầu nghiệp vụ của các bên liên quan, "
            "thiết kế kiến trúc phân tầng hiện đại và tiến hành lập trình các mô-đun chức năng chính."
        )
        doc.add_heading("CHƯƠNG 3: CÁC CHỨC NĂNG CHÍNH CỦA HỆ THỐNG", level=1)
        doc.add_paragraph(
            "Hệ thống bao gồm các phân hệ chức năng: Phân hệ xác thực đa vai trò sinh viên, giảng viên và quản trị viên; "
            "Phân hệ đăng ký và duyệt đề tài theo hạn định; Phân hệ nộp báo cáo và tự động trích xuất tóm tắt AI."
        )
        doc.add_heading("CHƯƠNG 4: CÔNG NGHỆ VÀ KIẾN TRÚC SỬ DỤNG", level=1)
        doc.add_paragraph(
            "Hệ thống được phát triển dựa trên ngôn ngữ Python với framework FastAPI cho backend, giao diện frontend xây dựng bằng Streamlit. "
            "Cơ sở dữ liệu sử dụng PostgreSQL và SQLite, tích hợp vector database Qdrant và mô hình ngôn ngữ lớn để hỗ trợ tóm tắt tự động."
        )
        table = doc.add_table(rows=1, cols=2)
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = "Thành phần"
        hdr_cells[1].text = "Công nghệ"
        row_cells = table.add_row().cells
        row_cells[0].text = "AI Summarizer"
        row_cells[1].text = "Gemini API / Local AI"

        doc.add_heading("CHƯƠNG 5: KẾT QUẢ ĐẠT ĐƯỢC VÀ ĐÁNH GIÁ", level=1)
        doc.add_paragraph(
            "Kết quả đạt được là hệ thống đã hoàn thiện 100% các chức năng đề ra, hoạt động ổn định và đáp ứng tốt thời gian phản hồi. "
            "Thực nghiệm cho thấy tính năng tóm tắt tự động giúp giảng viên tiết kiệm hơn 70% thời gian nắm bắt nội dung báo cáo."
        )
        stream = io.BytesIO()
        doc.save(stream)
        return stream.getvalue()

    def _create_sample_odt(self) -> bytes:
        """Helper to create a realistic LibreOffice Writer .odt report in-memory."""
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
            content_xml = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0">
 <office:body>
  <office:text>
   <text:h text:outline-level="1">BÁO CÁO ĐỒ ÁN LIBREOFFICE WRITER</text:h>
   <text:h text:outline-level="2">1. Mục tiêu đề tài</text:h>
   <text:p>Mục tiêu là xây dựng hệ thống thông minh hỗ trợ xử lý đa định dạng Word, PDF và LibreOffice Writer ODT.</text:p>
   <text:h text:outline-level="2">2. Nội dung thực hiện</text:h>
   <text:p>Nội dung thực hiện tập trung vào việc chuẩn hóa cấu trúc OpenDocument và bóc tách các phân đoạn văn bản học thuật.</text:p>
   <text:h text:outline-level="2">3. Chức năng chính của hệ thống</text:h>
   <text:p>Chức năng bao gồm quản lý người dùng, nộp báo cáo đồ án, tự động phân tích và tóm tắt nội dung cốt lõi qua AI.</text:p>
   <text:h text:outline-level="2">4. Công nghệ sử dụng</text:h>
   <text:p>Kiến trúc sử dụng Python, FastAPI, Streamlit, mô hình AI ngữ nghĩa cục bộ với khả năng tăng tốc phần cứng GPU và CPU.</text:p>
   <table:table table:name="TechTable">
    <table:table-row>
     <table:table-cell><text:p>Nền tảng</text:p></table:table-cell>
     <table:table-cell><text:p>Đặc tính</text:p></table:table-cell>
    </table:table-row>
    <table:table-row>
     <table:table-cell><text:p>LibreOffice ODT</text:p></table:table-cell>
     <table:table-cell><text:p>Chuẩn OpenDocument hoàn toàn được giải mã</text:p></table:table-cell>
    </table:table-row>
   </table:table>
   <text:h text:outline-level="2">5. Kết quả đạt được</text:h>
   <text:p>Kết quả đạt được độ chính xác 100% khi phân tích cấu trúc tài liệu ODT và tự động tóm tắt thành công.</text:p>
  </office:text>
 </office:body>
</office:document-content>"""
            z.writestr("content.xml", content_xml)
        return buf.getvalue()

    def _create_sample_pdf(self) -> bytes:
        """Helper to create a realistic PDF report in-memory using PyMuPDF."""
        import os
        import pymupdf
        doc = pymupdf.open()
        page = doc.new_page()
        text_content = (
            "BAO CAO DO AN TOT NGHIEP DINH DANG PDF\n\n"
            "CHƯƠNG 1: MỤC TIÊU ĐỀ TÀI\n"
            "Mục tiêu đề tài là nghiên cứu và phát triển phần mềm hỗ trợ số hóa quản lý đồ án tốt nghiệp sinh viên.\n\n"
            "CHƯƠNG 2: NỘI DUNG THỰC HIỆN\n"
            "Nội dung thực hiện gồm khảo sát thực tế, thiết kế sơ đồ cơ sở dữ liệu và triển khai API backend.\n\n"
            "CHƯƠNG 3: CHỨC NĂNG CHÍNH CỦA HỆ THỐNG\n"
            "Chức năng chính gồm nộp báo cáo định dạng PDF, trích xuất dữ liệu tự động và phân tích tóm tắt AI.\n\n"
            "CHƯƠNG 4: CÔNG NGHỆ VÀ KIẾN TRÚC SỬ DỤNG\n"
            "Công nghệ sử dụng Python, PyMuPDF, FastAPI, Streamlit, mô hình học sâu TextRank trên GPU/CPU.\n\n"
            "CHƯƠNG 5: KẾT QUẢ ĐẠT ĐƯỢC\n"
            "Kết quả đạt được là thời gian xử lý nhanh dưới 2 giây và độ chính xác phân loại thông tin đạt trên 95%."
        )
        font_candidates = [
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/tahoma.ttf",
            "/usr/share/fonts/noto/NotoSans-Regular.ttf"
        ]
        chosen_font = next((f for f in font_candidates if os.path.exists(f)), None)
        if chosen_font:
            page.insert_text((50, 72), text_content, fontsize=10, fontfile=chosen_font, fontname="unicode_font")
        else:
            page.insert_text((50, 72), text_content, fontsize=10)
        pdf_bytes = doc.tobytes()
        doc.close()
        return pdf_bytes

    def test_extract_text_from_docx(self):
        docx_bytes = self._create_sample_docx()
        text = extract_text_from_docx(docx_bytes)
        self.assertIn("Mục tiêu đề tài là xây dựng hệ thống", text)
        self.assertIn("FastAPI", text)
        self.assertIn("AI Summarizer", text)
        self.assertIn("## CHƯƠNG 1", text)

    def test_extract_text_from_odt(self):
        odt_bytes = self._create_sample_odt()
        text = extract_text_from_odt(odt_bytes)
        self.assertIn("BÁO CÁO ĐỒ ÁN LIBREOFFICE WRITER", text)
        self.assertIn("LibreOffice ODT", text)
        self.assertIn("Chuẩn OpenDocument", text)
        self.assertIn("## 1. Mục tiêu đề tài", text)

    def test_extract_text_from_pdf(self):
        pdf_bytes = self._create_sample_pdf()
        text = extract_text_from_pdf(pdf_bytes)
        self.assertIn("DINH DANG PDF", text)
        self.assertIn("MỤC TIÊU ĐỀ TÀI", text)
        self.assertIn("PyMuPDF", text)

    def test_universal_extract_from_upload(self):
        # 1. Test DOCX
        docx_text = extract_text_from_upload("report.docx", self._create_sample_docx())
        self.assertIn("Mục tiêu đề tài", docx_text)

        # 2. Test ODT
        odt_text = extract_text_from_upload("report.odt", self._create_sample_odt())
        self.assertIn("LibreOffice Writer", odt_text)

        # 3. Test PDF
        pdf_text = extract_text_from_upload("report.pdf", self._create_sample_pdf())
        self.assertIn("DINH DANG PDF", pdf_text)

    def test_detect_compute_device(self):
        device_type, device_name = detect_compute_device()
        self.assertIn(device_type, ["cuda", "cpu"])
        self.assertIsInstance(device_name, str)
        self.assertGreater(len(device_name), 0)

    def test_generate_report_summary_structure_and_length(self):
        docx_bytes = self._create_sample_docx()
        text = extract_text_from_docx(docx_bytes)
        summary = generate_report_summary(text, "BaoCao_TotNghiep.docx")

        # 1. Structure check (case-insensitive for robust section verification)
        summary_lower = summary.lower()
        self.assertIn("mục tiêu", summary_lower)
        self.assertIn("nội dung", summary_lower)
        self.assertIn("chức năng", summary_lower)
        self.assertIn("công nghệ", summary_lower)
        self.assertIn("kết quả", summary_lower)

        # 2. Line count check: comprehensive detailed summary
        lines = [l for l in summary.split("\n") if l.strip()]
        self.assertGreaterEqual(len(lines), 7, f"Summary lines count is {len(lines)}")

        # 3. ZERO emoji check
        emojis_found = EMOJI_REGEX.findall(summary)
        self.assertEqual(len(emojis_found), 0, f"Found emojis in summary: {emojis_found}")

    def test_generate_summary_for_odt_document(self):
        odt_bytes = self._create_sample_odt()
        text = extract_text_from_odt(odt_bytes)
        summary = generate_report_summary(text, "BaoCao_TotNghiep.odt")

        summary_lower = summary.lower()
        self.assertIn("mục tiêu", summary_lower)
        self.assertIn("nội dung", summary_lower)
        self.assertIn("chức năng", summary_lower)
        self.assertIn("công nghệ", summary_lower)
        self.assertIn("kết quả", summary_lower)
        self.assertEqual(len(EMOJI_REGEX.findall(summary)), 0)

    def test_report_upload_summary_and_download_endpoints(self):
        # 1. Prepare sample topic and student
        topic = db.fetch_one("SELECT id FROM topics LIMIT 1")
        student = db.fetch_one("SELECT id FROM users WHERE role = 'student' LIMIT 1")
        if not topic or not student:
            self.skipTest("No topic or student found in database to run API integration test")

        topic_id = topic["id"]
        student_id = student["id"]

        # Test DOCX upload and download
        docx_bytes = self._create_sample_docx()
        b64_docx = base64.b64encode(docx_bytes).decode("utf-8")
        payload_docx = {
            "studentId": student_id,
            "fileName": "BaoCao_NghiemThu.docx",
            "fileType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "fileContent": b64_docx
        }
        res = self.client.post(f"/api/topics/{topic_id}/reports/upload", json=payload_docx)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        report_id = data.get("reportId")
        self.assertIsNotNone(report_id)
        self.assertIn("summary", data)
        self.assertEqual(len(EMOJI_REGEX.findall(data["summary"])), 0)

        # Download docx
        dl_res = self.client.get(f"/api/reports/{report_id}/download")
        self.assertEqual(dl_res.status_code, 200)
        self.assertEqual(len(dl_res.content), len(docx_bytes))

        # Test LibreOffice ODT upload and download
        odt_bytes = self._create_sample_odt()
        b64_odt = base64.b64encode(odt_bytes).decode("utf-8")
        payload_odt = {
            "studentId": student_id,
            "fileName": "BaoCao_LibreOffice.odt",
            "fileType": "application/vnd.oasis.opendocument.text",
            "fileContent": b64_odt
        }
        res_odt = self.client.post(f"/api/topics/{topic_id}/reports/upload", json=payload_odt)
        self.assertEqual(res_odt.status_code, 200)
        data_odt = res_odt.json()
        odt_report_id = data_odt.get("reportId")
        self.assertIsNotNone(odt_report_id)
        self.assertIn("summary", data_odt)
        self.assertEqual(len(EMOJI_REGEX.findall(data_odt["summary"])), 0)

        # Download ODT
        dl_odt = self.client.get(f"/api/reports/{odt_report_id}/download")
        self.assertEqual(dl_odt.status_code, 200)
        self.assertEqual(len(dl_odt.content), len(odt_bytes))
        self.assertIn("opendocument.text", dl_odt.headers.get("content-type", ""))

        # Test PDF upload and download
        pdf_bytes = self._create_sample_pdf()
        b64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
        payload_pdf = {
            "studentId": student_id,
            "fileName": "BaoCao_TaiLieu.pdf",
            "fileType": "application/pdf",
            "fileContent": b64_pdf
        }
        res_pdf = self.client.post(f"/api/topics/{topic_id}/reports/upload", json=payload_pdf)
        self.assertEqual(res_pdf.status_code, 200)
        data_pdf = res_pdf.json()
        pdf_report_id = data_pdf.get("reportId")
        self.assertIsNotNone(pdf_report_id)
        self.assertIn("summary", data_pdf)
        self.assertEqual(len(EMOJI_REGEX.findall(data_pdf["summary"])), 0)

        # Re-summarize check
        sum_res = self.client.post(f"/api/reports/{odt_report_id}/summarize")
        self.assertEqual(sum_res.status_code, 200)
        self.assertEqual(len(EMOJI_REGEX.findall(sum_res.json().get("summary", ""))), 0)

if __name__ == "__main__":
    unittest.main()

