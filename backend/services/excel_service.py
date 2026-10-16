import io
from typing import List, Dict, Any, Union
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

def build_grade_report_excel(rows: List[Dict[str, Any]]) -> bytes:
    """
    Builds a beautifully styled Excel workbook for grade reports using openpyxl & pandas.
    Columns: STT, Mã đề tài, Tên đề tài, Sinh viên, Giảng viên, Học kỳ, Điểm, Nhận xét, Ngày nộp
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Danh sach diem"

    # Title header
    ws.merge_cells("A1:J1")
    title_cell = ws["A1"]
    title_cell.value = "BẢNG TỔNG HỢP ĐIỂM BÁO CÁO ĐỀ TÀI TỐT NGHIỆP"
    title_cell.font = Font(name="Arial", size=14, bold=True, color="1F497D")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    # Column headers
    headers = [
        ("STT", 8),
        ("Mã đề tài", 18),
        ("Tên đề tài", 42),
        ("Loại đồ án", 22),
        ("Sinh viên", 26),
        ("Giảng viên", 26),
        ("Học kỳ", 22),
        ("Điểm", 12),
        ("Nhận xét", 45),
        ("Ngày nộp", 20)
    ]

    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    ws.row_dimensions[3].height = 28
    for col_idx, (header_text, width) in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.value = header_text
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # Data rows
    alt_fill = PatternFill(start_color="F2F5F9", end_color="F2F5F9", fill_type="solid")

    for i, r in enumerate(rows or []):
        row_num = 4 + i
        ws.row_dimensions[row_num].height = 24
        
        row_data = [
            i + 1,
            r.get("topicId") or r.get("topic_id") or "",
            r.get("topicTitle") or r.get("topic_title") or r.get("title") or "",
            r.get("topicType") or r.get("topic_type") or "Khóa luận tốt nghiệp",
            r.get("studentName") or r.get("student_name") or "",
            r.get("teacherName") or r.get("teacher_name") or "",
            r.get("semester") or "",
            r.get("grade") if r.get("grade") is not None else "",
            r.get("comments") or "",
            str(r.get("createdAt") or r.get("created_at") or "")[:19]
        ]

        is_even = (i % 2 == 1)
        for col_idx, val in enumerate(row_data, 1):
            c = ws.cell(row=row_num, column=col_idx)
            c.value = val
            c.border = thin_border
            if is_even:
                c.fill = alt_fill
            
            # Alignments
            if col_idx in [1, 2, 6, 7, 9]:
                c.alignment = center_align
            else:
                c.alignment = left_align

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()

def parse_excel_to_dataframe(file_bytes_or_path: Union[bytes, str]) -> pd.DataFrame:
    """Parses uploaded Excel file into pandas DataFrame."""
    if isinstance(file_bytes_or_path, bytes):
        stream = io.BytesIO(file_bytes_or_path)
        df = pd.read_excel(stream)
    else:
        df = pd.read_excel(file_bytes_or_path)
    return df
