# HỆ THỐNG QUẢN LÝ ĐỀ TÀI TỐT NGHIỆP (TTTN)

Chức năng Sinh viên mới: [Kiểm tra đề tài tương tự bằng text embedding local](docs/TOPIC_SIMILARITY.md)
— hướng dẫn cấu hình, migration, API và kiểm thử.

Hệ thống được thiết lập và đồng bộ hóa toàn diện dựa trên nền tảng **Python**:
- **Backend (BE)**: Python với **FastAPI** và **Uvicorn**
- **Frontend (FR)**: **Streamlit** (hỗ trợ phân quyền Sinh viên, Giảng viên, Quản trị viên)
- **RAG / AI Engine**: **LangChain** + **Qdrant Python Client** (hỗ trợ embedded vector store không cần Docker và remote Qdrant)
- **Đọc PDF**: **PyMuPDF** (`pymupdf`/`fitz`) kết hợp **pdfplumber**
- **Đọc Word**: **python-docx**
- **Đọc & Ghi Excel**: **openpyxl** và **pandas**
- **Bảo mật & Mã hóa mật khẩu**: **passlib[argon2]** (Argon2id, tự động migrate mật khẩu cũ)
- **Cơ sở dữ liệu (CSDL)**: Hỗ trợ linh hoạt cả **MySQL / MariaDB** (qua file `TTTN_mysql.sql`), **PostgreSQL** (qua `TTTN.sql`), và **SQLite** (`tttn_local.db`).

---

## 🐬 Hướng dẫn sử dụng với MySQL (XAMPP / Laragon / phpMyAdmin)

Nếu bạn muốn chạy hệ thống với **MySQL**:
1. **Khởi động MySQL** trên XAMPP hoặc Laragon (Port `3306`).
2. Mở **phpMyAdmin** (thường ở `http://localhost/phpmyadmin`):
   - Bấm tab **Import** (Nhập).
   - Chọn file [TTTN_mysql.sql](file:///d:/TTTN-main/TTTN_mysql.sql) trong thư mục dự án và bấm **Import / Go**.
   - Database `tttn` và toàn bộ bảng, dữ liệu mẫu sẽ được tạo tự động!
3. Cấu hình file [backend/config.py](file:///d:/TTTN-main/backend/config.py) hoặc tạo file `.env`:
   ```env
   DB_TYPE=mysql
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=
   MYSQL_DATABASE=tttn
   ```
4. Khởi động [start-backend.bat](file:///d:/TTTN-main/start-backend.bat), hệ thống sẽ tự động kết nối tới MySQL:
   `[Database] Successfully connected to MySQL at localhost:3306/tttn!`

---

## 🚀 Khởi động nhanh hệ thống

### Cách 1: Sử dụng file chạy tự động (.bat)
- **Khởi động tất cả (Backend + Frontend)**: Nhấp đúp chạy `start-all.bat`
- **Chỉ chạy Backend (FastAPI)**: Nhấp đúp chạy `start-backend.bat`
- **Chỉ chạy Frontend (Streamlit)**: Nhấp đúp chạy `start-frontend.bat`

### Cách 2: Khởi động bằng dòng lệnh (Terminal)
1. **Khởi động Backend (FastAPI)**:
   ```bash
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   - Swagger UI API Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

2. **Khởi động Frontend (Streamlit)**:
   ```bash
   python -m streamlit run frontend/app.py --server.port 8501
   ```
   - Truy cập giao diện người dùng: [http://localhost:8501](http://localhost:8501)

---

## 🔑 Tài khoản mẫu thử nghiệm (Mật khẩu mặc định: `123`)

| Vai trò | Tên đăng nhập | Mật khẩu | Chức năng chính |
|---|---|---|---|
| **Quản trị viên** | `admin` | `123` | Thống kê, Quản lý tài khoản (Reset MK bằng Argon2), Học kỳ, Khoa, Lớp, Cấu hình hạn đăng ký/bảo trì |
| **Giảng viên** | `gv001` | `123` | Tạo đề tài mới (Quét Turnitin), Duyệt đề xuất từ SV, Chấm điểm báo cáo (xem text bóc tách từ PDF/Docx), Xuất Excel |
| **Giảng viên** | `gv002` | `123` | Quản lý đề tài bộ môn CNTT |
| **Sinh viên** | `B2113333` | `123` | Tra cứu & Đăng ký đề tài, Nộp báo cáo tiến độ (PDF, Word), Xem điểm Turnitin, Đề xuất đề tài, Chatbot AI RAG |
| **Sinh viên** | `B2109432` | `123` | Sinh viên chuyên ngành KHMT |

---

## 📁 Cấu trúc thư mục dự án

```
d:/TTTN-main/
├── TTTN.sql                        # Schema CSDL gốc
├── requirements.txt                # Thư viện Python chuẩn
├── start-all.bat                   # Khởi động toàn bộ hệ thống
├── start-backend.bat               # Khởi động FastAPI
├── start-frontend.bat              # Khởi động Streamlit
│
├── backend/                        # Backend FastAPI
│   ├── main.py                     # Entry point FastAPI, CORS, routers & middleware
│   ├── config.py                   # Cấu hình biến môi trường, CSDL, Qdrant, AI
│   ├── database.py                 # Quản lý CSDL (PostgreSQL + SQLite fallback)
│   ├── security.py                 # Mã hóa passlib[argon2], lockout & migration
│   ├── services/
│   │   ├── doc_parser.py           # Đọc PDF (PyMuPDF, pdfplumber), Word (python-docx)
│   │   ├── turnitin_service.py     # Tính độ tương đồng văn bản & phát hiện trùng lặp
│   │   ├── rag_service.py          # RAG pipeline với LangChain & Qdrant Client
│   │   └── excel_service.py        # Xuất & đọc bảng điểm bằng openpyxl, pandas
│   └── routers/
│       ├── auth.py                 # Đăng nhập & Google OAuth
│       ├── users.py                # Quản lý người dùng, reset password
│       ├── topics.py               # Quản lý đề tài & đăng ký sinh viên
│       ├── reports.py              # Nộp báo cáo, trích xuất text, chấm điểm
│       ├── turnitin.py             # Endpoint kiểm tra Turnitin & RAG
│       ├── proposals.py            # Đề xuất đề tài từ sinh viên
│       ├── grades.py               # Quản lý điểm & đánh giá hội đồng
│       ├── academic.py             # Học kỳ, Khoa, Bộ môn, Lớp học
│       ├── system_config.py        # Cấu hình hạn đăng ký, nộp bài, bảo trì
│       └── notifications.py        # Quản lý thông báo người dùng
│
└── frontend/                       # Frontend Streamlit
    ├── app.py                      # App chính, router giao diện, session state
    ├── styles.py                   # Giao diện hiện đại (CSS tokens, badges, cards)
    ├── api_client.py               # Client kết nối FastAPI Backend
    └── views/
        ├── auth_view.py            # Đăng nhập tài khoản & chọn demo nhanh
        ├── student_view.py         # Phân hệ Sinh viên (Đề tài, Báo cáo, Đề xuất, Chat RAG AI)
        ├── teacher_view.py         # Phân hệ Giảng viên (Quản lý đề tài, Turnitin, Chấm điểm, Xuất Excel)
        └── admin_view.py           # Phân hệ Quản trị (Thống kê, Quản lý User, Cấu hình)
```
