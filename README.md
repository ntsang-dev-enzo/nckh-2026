# 🎓 HỆ THỐNG QUẢN LÝ ĐỀ TÀI & BÁO CÁO TỐT NGHIỆP THÔNG MINH (TTTN / NCKH 2026)

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.14-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%200.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Frontend-Streamlit%201.39+-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Qdrant](https://img.shields.io/badge/Vector%20DB-Qdrant%20Client-DC2626?logo=qdrant&logoColor=white)](https://qdrant.tech/)
[![Ollama](https://img.shields.io/badge/AI%20Engine-Qwen%203%2014B%20(CUDA)-black?logo=ollama&logoColor=white)](https://ollama.com/)
[![Security](https://img.shields.io/badge/Security-Argon2id%20(PHC)-4B5563?logo=gnupg&logoColor=white)](https://www.argon2.com/)
[![Database](https://img.shields.io/badge/Database-MySQL%20%7C%20Postgres%20%7C%20SQLite-4479A1?logo=mysql&logoColor=white)](https://www.mysql.com/)

---

## 📖 1. Giới thiệu tổng quan

**Hệ thống Quản lý Đề tài & Báo cáo Tốt nghiệp Thông minh** là giải pháp phần mềm toàn diện phục vụ quản lý đồ án tốt nghiệp, khóa luận, niên luận và đề tài nghiên cứu khoa học (NCKH) tại các trường đại học, ứng dụng thí điểm tại **Khoa Công nghệ thông tin - Trường Đại học Kỹ thuật - Công nghệ Cần Thơ**.

Hệ thống cung cấp chu trình học vụ khép kín với **3 phân hệ người dùng độc lập** (Sinh viên, Giảng viên, Quản trị viên), tích hợp sâu các công nghệ **Trí tuệ nhân tạo (AI)** và **Xử lý ngôn ngữ tự nhiên (NLP)** tiên tiến:

- 🤖 **AI Tóm tắt đồ án & Box Chat RAG tự động**: Bóc tách tự động nội dung tệp báo cáo PDF/DOCX/ODT và phân tích thành 5 mục cấu trúc chuyên sâu (*Mục tiêu, Quy trình, Chức năng chính, Công nghệ, Kết quả*) bằng mô hình ngôn ngữ lớn **Qwen 3 14B (CUDA GPU Acceleration)** kết hợp hệ thống truy xuất **LangChain + Qdrant Vector Database** phân quyền và cách ly bảo mật tuyệt đối.
- 🔍 **Kiểm tra đề tài tương tự (Topic Similarity Engine)**: Ứng dụng mô hình **Multilingual Sentence Transformer** vector hóa ngữ nghĩa đa chiều (384D) kết hợp xếp hạng khoảng cách **Cosine Similarity** và cơ chế lưu đệm vector (Vector Caching) trong CSDL nhằm ngăn chặn hiện tượng trùng lặp ý tưởng nghiên cứu giữa các sinh viên.
- 🛡️ **Kiểm tra sao chép văn bản báo cáo (Turnitin Engine)**: Phát hiện sao chép tài liệu, đối chiếu chéo cấp độ câu và token ngữ nghĩa tiếng Việt (chuẩn hóa Unicode NFD, lọc stop words, ánh xạ từ đồng nghĩa IT, Jaccard mở rộng có Domain Bonus).
- 💬 **Trợ lý hỏi đáp tài liệu đồ án (RAG Chatbot)**: Ứng dụng mô hình **Retrieval-Augmented Generation** kết hợp cơ sở dữ liệu vector **Qdrant (lập chỉ mục HNSW)** và **LangChain** cho phép sinh viên tra cứu ngữ cảnh trực tiếp từ quy chế đào tạo, biểu mẫu và tài liệu đồ án.
- 🔐 **Bảo mật chuẩn công nghiệp**: Băm mật khẩu bằng thuật toán **Argon2id** (đạt giải quán quân cuộc thi quốc tế PHC), cơ chế nâng cấp mật khẩu ngầm (Transparent Migration), cơ chế khóa tài khoản chống Brute-force (khóa 15 phút sau 5 lần nhập sai), hỗ trợ đăng nhập một chạm qua **Google OAuth 2.0**.
- 📊 **Quản lý học vụ & Xuất báo cáo Excel**: Hỗ trợ đầy đủ nghiệp vụ quản lý Khoa, Bộ môn, Lớp, Học kỳ, phân công đề tài, nộp báo cáo theo giai đoạn, chấm điểm hướng dẫn/hội đồng và xuất bảng điểm trực tiếp ra file Excel `.xlsx` chuẩn học vụ.

---

## 🏛️ 2. Kiến trúc Hệ thống & Sơ đồ Hoạt động

Hệ thống được thiết kế theo kiến trúc phân tầng hiện đại (**Layered Architecture**), phân tách hoàn toàn giữa giao diện người dùng và máy chủ xử lý dữ liệu:

```
┌────────────────────────────────────────────────────────────────────────┐
│                      PRESENTATION LAYER (FRONTEND)                    │
│   Streamlit Web Interface (Reactive State, Pure CSS Design Tokens)     │
│   ┌─────────────────────┬─────────────────────┬────────────────────┐   │
│   │   Sinh viên Portal  │ Giảng viên Portal   │  Quản trị Portal   │   │
│   └─────────────────────┴─────────────────────┴────────────────────┘   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP / RESTful API JSON
┌───────────────────────────────────▼────────────────────────────────────┐
│                    API GATEWAY & APPLICATION BACKEND                   │
│          FastAPI Server (Uvicorn ASGI, Async Event Loop, Pydantic)     │
│   ┌────────────────────────────────────────────────────────────────┐   │
│   │ Routers: /auth, /users, /topics, /proposals, /reports,         │   │
│   │          /turnitin, /grades, /academic, /config, /notifications│   │
│   └────────────────────────────────────────────────────────────────┘   │
└──────────────┬───────────────────────────────┬─────────────────────────┘
               │                               │
┌──────────────▼─────────────┐   ┌─────────────▼─────────────────────────┐
│     AI & NLP SERVICES      │   │          DATA ACCESS LAYER            │
│  - Qwen 3 14B (CUDA)        │   │  - Database Agnostic Engine           │
│  - TextRank (PyTorch CUDA) │   │  - MySQL / MariaDB (PyMySQL)          │
│  - Sentence-BERT 384D      │   │  - PostgreSQL (psycopg2)              │
│  - Turnitin Jaccard & NFD  │   │  - SQLite Nhúng (tttn_local.db)       │
│  - Qdrant Vector DB (HNSW) │   │  - OpenPyXL Report Exporter           │
└────────────────────────────┘   └───────────────────────────────────────┘
```

---

## 🛠️ 3. Toàn bộ Công nghệ Sử dụng (Full Tech Stack)

Hệ thống được xây dựng 100% bằng hệ sinh thái ngôn ngữ **Python**, phân chia rõ ràng thành các tầng công nghệ chuyên biệt:

| Phân tầng | Công nghệ / Thư viện | Phiên bản | Vai trò & Mục đích sử dụng |
|---|---|---|---|
| **Backend Core** | `fastapi` | `>=0.115.0` | Framework RESTful API hiệu năng cao, bất đồng bộ (async), tự động sinh tài liệu OpenAPI / Swagger UI |
| | `uvicorn[standard]` | `>=0.30.0` | Máy chủ ASGI tốc độ cao, hỗ trợ HTTP/1.1 và WebSockets |
| | `pydantic` | `>=2.9.0` | Kiểm thực dữ liệu nghiêm ngặt (data validation & parsing) theo schema type hints |
| | `python-multipart` | `>=0.0.12` | Hỗ trợ tiếp nhận multipart/form-data upload tệp tin báo cáo |
| | `requests` | `>=2.32.0` | Giao tiếp HTTP client kết nối các mô hình AI API và máy chủ Ollama |
| | `python-dotenv` | `>=1.0.1` | Tự động đọc cấu hình môi trường từ file `.env` |
| **Frontend UI** | `streamlit` | `>=1.39.0` | Nền tảng xây dựng Web App dữ liệu tương tác nhanh, reactive session state, đa phân hệ người dùng |
| | `st.html` & CSS Tokens | Pure CSS | Hệ thống giao diện hiện đại với CSS Design Tokens (`frontend/styles.py`, `frontend/admin.css`) |
| **AI & NLP Engine** | `Ollama` | Local Server | Động cơ suy luận cục bộ chạy duy nhất 1 mô hình **Qwen 3 14B** tăng tốc qua **NVIDIA CUDA GPU** (100% On-premise, bảo mật tuyệt đối) |
| | `PyTorch` (`torch`) | Tensor Core | Tăng tốc ma trận đồ thị TextRank trên GPU NVIDIA RTX (Dự phòng thuật toán ngoại tuyến) |
| | `numpy` | `>=1.26.0` | Tính toán đại số tuyến tính, chuẩn hóa ma trận phân phối xác suất PageRank |
| **Vector & Similarity**| `sentence-transformers` | `>=5.1,<6` | Tải và chạy mô hình `paraphrase-multilingual-MiniLM-L12-v2` chuyển đổi văn bản sang vector 384D |
| | `qdrant-client` | `>=1.12.0` | Cơ sở dữ liệu vector Qdrant lưu trữ nhúng cục bộ (`qdrant_storage/`) hoặc remote server |
| | `langchain` | `>=0.3.0` | Framework điều phối pipeline RAG (phân mảnh văn bản, nhúng vector, truy vấn ngữ cảnh) |
| **Document Parsers** | `pymupdf` (`fitz`) | `>=1.24.0` | Thư viện C++ tốc độ cao trích xuất văn bản từ tệp PDF, giải nén stream tài liệu |
| | `pdfplumber` | `>=0.11.0` | Trích xuất dự phòng cho PDF có bố cục phức tạp, bảng biểu |
| | `python-docx` | `>=1.1.0` | Đọc cấu trúc cây XML các tệp tài liệu Microsoft Word (`.docx`) |
| | OpenDocument Parser | Pure Python | Trình phân tích bóc tách XML trích xuất nội dung từ tệp OpenOffice/LibreOffice (`.odt`) |
| | `openpyxl` & `pandas` | `>=3.1.5`, `>=2.2.0` | Đọc và kết xuất dữ liệu bảng điểm, danh sách đề tài ra định dạng Excel (`.xlsx`) |
| **Bảo mật & CSDL** | `passlib[argon2]` | `>=1.7.4` | Thuật toán băm mật khẩu Argon2id chống tấn công vét cạn bằng GPU/ASIC |
| | `argon2-cffi` | `>=23.1.0` | Binding CFFI tốc độ cao của thư viện chuẩn Argon2 |
| | `pymysql` | `>=1.1.0` | Trình điều khiển kết nối MySQL / MariaDB (XAMPP / Laragon) |
| | `psycopg2-binary` | `>=2.9.9` | Trình điều khiển kết nối PostgreSQL |
| | `sqlite3` | Built-in | Cơ sở dữ liệu nhúng offline không cần cấu hình (`tttn_local.db`) |

---

## 📱 4. Chi tiết Toàn bộ Chức năng theo Phân hệ Người dùng

Hệ thống được phân quyền nghiêm ngặt theo 3 nhóm đối tượng sử dụng với các chức năng chi tiết như sau:

### 4.1. Phân hệ Sinh viên (Student Portal)
Sinh viên truy cập và thao tác qua 5 tab chức năng chính:
1. **Đề tài khả dụng**:
   - Tra cứu danh bạ đề tài đang mở trong học kỳ hiện tại, lọc theo Bộ môn / Chuyên ngành, Giảng viên hướng dẫn hoặc từ khóa.
   - Xem chi tiết mô tả, mục tiêu, yêu cầu công nghệ và số lượng sinh viên tối đa của từng đề tài.
   - Đăng ký đồ án trực tuyến với hộp thoại xác nhận (Modal Dialog), tự động chuyển trạng thái `Chờ giảng viên duyệt`.
   - Cơ chế bảo vệ: Mỗi sinh viên chỉ đăng ký 1 đề tài; tự động ẩn các đề tài khác khi đã gửi đăng ký; cho phép hủy đăng ký khi giảng viên chưa duyệt.
2. **Đề tài của tôi & Báo cáo tiến độ**:
   - Theo dõi trạng thái đề tài chính thức (Đã duyệt / Chờ duyệt / Đã hoàn thành).
   - Nộp báo cáo tiến độ theo từng giai đoạn học vụ: hỗ trợ tải lên đa định dạng tệp tin (`.pdf`, `.docx`, `.odt`). Quy trình nộp bất đồng bộ tức thì (Non-blocking Asynchronous Submission): sinh viên nhận phản hồi nộp thành công ngay lập tức (< 0.2s), tệp tin được lưu trữ an toàn, máy chủ tự động kích hoạt luồng AI chạy ngầm để bóc tách văn bản, tóm tắt và lập chỉ mục RAG mà không bắt sinh viên phải chờ đợi.
   - Theo dõi lịch sử các lần nộp bài, xem phản hồi, nhận xét chi tiết của Giảng viên hướng dẫn.
   - Xem điểm đánh giá tiến độ và điểm tổng kết hội đồng bảo vệ.
3. **Đề xuất đề tài mới**:
   - Cho phép sinh viên tự đề xuất ý tưởng nghiên cứu gửi trực tiếp đến Giảng viên mong muốn.
   - Biểu mẫu đề xuất gồm: Tên đề tài, Giảng viên hướng dẫn, Chuyên ngành, Mục tiêu, Mô tả chi tiết và Công nghệ dự kiến.
   - Tích hợp kiểm tra sơ bộ độ trùng lặp ngữ nghĩa với các đề tài cũ trước khi nộp.
4. **Trợ lý AI Học thuật (AI Academic Assistant - Qwen 3 14B & Qdrant RAG)**:
   - Trò chuyện tự nhiên nhiều lượt (Multi-turn conversation), hiểu ngữ cảnh câu hỏi nối tiếp và đại từ thay thế ("cái đó", "phương án hai").
   - Hỗ trợ toàn diện cả **Đồ án tốt nghiệp / Luận văn** và **Thực tập tốt nghiệp** (điều kiện, liên hệ doanh nghiệp, nhật ký thực tập, cấu trúc báo cáo 5 chương).
   - Tra cứu dữ liệu cá nhân theo phân quyền máy chủ Zero-Trust: xem đề tài đã đăng ký, giảng viên hướng dẫn, tiến độ báo cáo đã nộp, nhận xét của GVHD và các mốc thời hạn (deadline).
   - Truy xuất tri thức quy chế từ Qdrant Vector DB kèm trích dẫn văn bản đối chứng minh bạch.
   - Nút liên kết nội bộ 1-click (**Internal Links**): Nhấp vào đề xuất để chuyển ngay sang trang Nộp báo cáo hoặc Đề xuất đề tài mà không mất phiên làm việc.
   - Quản lý đa phiên hội thoại: Tạo cuộc trò chuyện mới, đổi tên, xem lại lịch sử và xóa phiên trò chuyện.
5. **Thông báo**:
   - Nhận thông báo tự động từ Giảng viên hướng dẫn và các thông báo chung từ Quản trị viên/Khoa.

---

### 4.2. Phân hệ Giảng viên (Teacher Portal)
Giảng viên quản trị hoạt động học vụ thông qua 6 tab chuyên biệt:
1. **Bảng điều khiển (Dashboard)**:
   - Thống kê tổng quan nhanh: Tổng số đề tài phụ trách, số sinh viên đang hướng dẫn, số báo cáo đã nộp, số đề xuất chờ duyệt.
   - Khu vực xử lý nhanh: Xem danh sách sinh viên đăng ký đề tài đang chờ phê duyệt (nút bấm Phê duyệt hoặc Từ chối ngay trên bảng).
2. **Đề tài hướng dẫn**:
   - Xem toàn bộ danh mục đề tài do mình phụ trách.
   - Quản lý danh sách sinh viên trực thuộc từng đề tài, xóa sinh viên khỏi đề tài khi cần thiết để nhường chỗ cho sinh viên khác.
3. **Tạo đề tài mới & Kiểm tra trùng lặp thời gian thực**:
   - Khởi tạo đề tài mới với các thông tin: Tiêu đề, Học kỳ, Chuyên ngành, Số lượng sinh viên tối đa, Mô tả, Mục tiêu.
   - **Tích hợp Topic Similarity Engine**: Tự động vector hóa và tính điểm Cosine Similarity với các đề tài đã có trong CSDL; cảnh báo trực quan tỷ lệ % trùng lặp nếu $\ge 0.60$ để Giảng viên điều chỉnh tính mới của đề tài.
4. **Duyệt đề xuất đề tài từ sinh viên**:
   - Tiếp nhận các đề xuất đề tài do sinh viên tự khởi xướng gửi đến Giảng viên.
   - Xem chi tiết nội dung đề xuất và đưa ra quyết định: Phê duyệt (chuyển thành đề tài chính thức) hoặc Từ chối (kèm lý do phản hồi).
5. **Đánh giá & Tóm tắt báo cáo thông minh**:
   - Xem danh sách báo cáo tiến độ do sinh viên nộp kèm tệp gốc và nội dung văn bản bóc tách tự động.
   - **Kích hoạt AI Tóm tắt đồ án & RAG Chat**: Chạy mô hình Qwen 3 14B GPU để tự động sinh thẻ tóm tắt 5 mục (*Mục tiêu, Quy trình, Chức năng, Công nghệ, Kết quả*) và trả lời hỏi đáp thông minh.
   - **Kích hoạt Turnitin Engine**: Quét đối chiếu chéo với toàn bộ kho báo cáo trong hệ thống; hiển thị tỷ lệ trùng lặp (%) và danh sách các câu trùng khớp chi tiết kèm nguồn đối chứng.
   - Nhập điểm tiến độ trực tiếp và ghi chú nhận xét đánh giá sinh viên.
6. **Trợ lý AI Giảng viên (AI Assistant for Supervisors)**:
   - Tra cứu tức thì danh sách sinh viên do chính Giảng viên hướng dẫn, tình hình nộp bài và các báo cáo chưa chấm.
   - Hỗ trợ gợi ý nhận xét chuyên môn, phân tích ưu nhược điểm và xây dựng câu hỏi phản biện bảo vệ đồ án.
   - Quản lý đa phiên hội thoại, hỗ trợ nút điều hướng nhanh đến Bảng điều khiển hoặc Đánh giá báo cáo.
7. **Xuất bảng điểm Excel**:
   - Kết xuất danh sách sinh viên, đề tài và bảng tổng hợp điểm số ra file bảng tính Excel (`.xlsx`) chuẩn định dạng học vụ chỉ với 1 click.

---

### 4.3. Phân hệ Quản trị viên (Admin Portal)
Quản trị viên quản lý toàn bộ hệ thống thông qua 5 phân khu nghiệp vụ:
1. **Tổng quan đào tạo (Overview & Analytics)**:
   - Thống kê chỉ số quy mô: Tổng người dùng, số lượng Giảng viên, số lượng Sinh viên, tổng số Đề tài tốt nghiệp.
   - Biểu đồ thanh phân bố đề tài theo từng chuyên ngành đào tạo (Horizontal Bar Chart).
   - Thống kê kết quả báo cáo: Tổng số bài nộp, Điểm trung bình toàn trường, Tỷ lệ đạt ($\ge 5.0$), Phân bố xếp loại (Xuất sắc, Giỏi, Khá, Trung bình, Không đạt).
2. **Quản lý người dùng (Users Management)**:
   - Danh sách tài khoản người dùng có phân trang và bộ lọc theo vai trò (Admin, Giảng viên, Sinh viên), tìm kiếm theo tên hoặc mã đăng nhập.
   - Thêm mới tài khoản người dùng, phân quyền vai trò.
   - Khóa hoặc Mở khóa tài khoản người dùng (`is_locked`).
   - Đặt lại mật khẩu về mặc định (tự động băm chuẩn Argon2id an toàn).
3. **Quản lý danh mục học vụ (Academic Management)**:
   - Quản lý Học kỳ (Semesters): Thêm mới, kích hoạt học kỳ hiện tại, đóng học kỳ cũ.
   - Quản lý Khoa (Faculties): Thêm mới, chỉnh sửa thông tin Khoa.
   - Quản lý Bộ môn / Chuyên ngành (Departments / Majors): Phân loại theo Khoa.
   - Quản lý Lớp học sinh hoạt (Classes): Gán theo Khoa và Chuyên ngành.
4. **Cấu hình hệ thống (System Configuration)**:
   - Cấu hình thời hạn mở đăng ký đề tài (Ngày bắt đầu - Ngày kết thúc).
   - Cấu hình hạn chót nộp báo cáo các đợt/giai đoạn.
   - Giới hạn số lượng sinh viên tối đa cho một đề tài.
   - Bật / Tắt chế độ bảo trì toàn hệ thống (Maintenance Mode).
5. **Trợ lý AI Quản trị học vụ (Admin AI Assistant)**:
   - Tra cứu nhanh các chỉ số thống kê tổng thể toàn trường bằng ngôn ngữ tự nhiên.
   - Rà soát các đề tài chưa phân công giảng viên hoặc chưa có sinh viên đăng ký.
   - Kiểm tra các mốc thời hạn học vụ và đề xuất điều chỉnh cấu hình.

---

### 4.4. Ma trận Phân quyền Chức năng (RBAC Matrix)

| Chức năng nghiệp vụ | Sinh viên | Giảng viên | Quản trị viên |
|---|:---:|:---:|:---:|
| Đăng nhập / Đổi mật khẩu / Google OAuth | ✅ | ✅ | ✅ |
| Tra cứu danh mục đề tài mở | ✅ | ✅ | ✅ |
| Đăng ký đề tài trực tuyến | ✅ | ❌ | ❌ |
| Đề xuất ý tưởng đề tài mới | ✅ | ❌ | ❌ |
| Nộp báo cáo tiến độ (PDF, Word, ODT) | ✅ | ❌ | ❌ |
| Hỏi đáp quy định với Trợ lý AI (RAG) | ✅ | ✅ | ✅ |
| Khởi tạo & Chỉnh sửa đề tài | ❌ | ✅ | ✅ |
| Kiểm tra trùng lặp đề tài thời gian thực | ✅ (khi đề xuất) | ✅ (khi tạo) | ✅ |
| Phê duyệt sinh viên đăng ký đề tài | ❌ | ✅ | ✅ |
| Phê duyệt đề xuất đề tài của sinh viên | ❌ | ✅ | ✅ |
| Xem văn bản bóc tách từ file báo cáo | ❌ | ✅ | ✅ |
| Chạy quét đạo văn Turnitin báo cáo | ❌ | ✅ | ✅ |
| Kích hoạt AI Tóm tắt đồ án 5 mục | ❌ | ✅ | ✅ |
| Chấm điểm tiến độ & điểm hội đồng | ❌ | ✅ | ❌ |
| Xuất danh sách & Bảng điểm ra Excel | ❌ | ✅ | ✅ |
| Quản lý tài khoản & Khóa/Mở người dùng | ❌ | ❌ | ✅ |
| Quản lý Khoa, Bộ môn, Lớp, Học kỳ | ❌ | ❌ | ✅ |
| Cấu hình thời hạn & Chế độ bảo trì | ❌ | ❌ | ✅ |

---

## 🌐 5. Danh mục RESTful API Endpoints (Backend API)

Toàn bộ các điểm cuối API được xây dựng trên FastAPI, tài liệu Swagger tương tác trực tiếp tại: `http://127.0.0.1:8000/docs`

| Nhóm API Router | Phương thức | Đường dẫn Endpoint | Quyền hạn | Mô tả chức năng |
|---|:---:|---|:---:|---|
| **Xác thực (`auth`)** | `POST` | `/api/auth/login` | Mọi người | Đăng nhập tài khoản, kiểm tra brute-force lockout, trả về token phiên |
| | `POST` | `/api/auth/google` | Mọi người | Đăng nhập một chạm liên kết tài khoản Google OAuth 2.0 |
| | `POST` | `/api/auth/change-password` | Đã đăng nhập | Đổi mật khẩu tài khoản cá nhân |
| **Người dùng (`users`)** | `GET` | `/api/users` | Admin, GV | Lấy danh sách người dùng, lọc theo vai trò và bộ môn |
| | `POST` | `/api/users` | Admin | Khởi tạo tài khoản người dùng mới |
| | `PUT` | `/api/users/{id}` | Admin | Cập nhật thông tin người dùng |
| | `POST` | `/api/users/{id}/reset-password` | Admin | Đặt lại mật khẩu về mặc định (Argon2id) |
| | `POST` | `/api/users/{id}/toggle-lock` | Admin | Khóa hoặc mở khóa tài khoản |
| **Đề tài (`topics`)** | `GET` | `/api/topics` | Đã đăng nhập | Lấy danh sách đề tài (hỗ trợ lọc theo GV, SV, học kỳ, bộ môn) |
| | `POST` | `/api/topics` | GV, Admin | Tạo đề tài mới (tự động vector hóa và lưu cache CSDL) |
| | `PUT` | `/api/topics/{id}` | GV, Admin | Cập nhật thông tin đề tài |
| | `DELETE`| `/api/topics/{id}` | GV, Admin | Xóa đề tài khỏi hệ thống |
| | `POST` | `/api/topics/{id}/register` | Sinh viên | Gửi yêu cầu đăng ký đề tài (trạng thái chờ duyệt) |
| | `POST` | `/api/topics/{id}/approve-registration` | GV, Admin | Duyệt sinh viên vào đề tài chính thức |
| | `POST` | `/api/topics/{id}/reject-registration` | GV, Admin | Từ chối yêu cầu đăng ký của sinh viên |
| | `POST` | `/api/topics/{id}/cancel-registration` | Sinh viên | Hủy yêu cầu đăng ký đề tài khi chưa duyệt |
| | `POST` | `/api/topics/similarity-check` | Đã đăng nhập | Tính toán độ tương đồng Cosine giữa đề tài mới và các đề tài cũ |
| **Đề xuất (`proposals`)**| `GET` | `/api/proposals` | Đã đăng nhập | Lấy danh sách đề xuất đề tài |
| | `POST` | `/api/proposals` | Sinh viên | Sinh viên nộp đề xuất đề tài mới gửi Giảng viên |
| | `POST` | `/api/proposals/{id}/review` | GV, Admin | Giảng viên phê duyệt hoặc từ chối đề xuất kèm phản hồi |
| **Báo cáo (`reports`)** | `GET` | `/api/reports` | Đã đăng nhập | Lấy danh sách báo cáo tiến độ đã nộp |
| | `POST` | `/api/topics/{id}/reports/upload` | Sinh viên | Upload báo cáo (Docx/PDF/ODT); phản hồi nộp thành công tức thì và tự động kích hoạt luồng AI tóm tắt ngầm |
| | `GET` | `/api/reports/{id}/content` | GV, Admin | Lấy toàn bộ nội dung văn bản đã bóc tách từ tệp |
| | `POST` | `/api/reports/{id}/ai-summary` | GV, Admin | Kích hoạt AI sinh tóm tắt 5 mục đồ án (Qwen 3.5 CUDA / TextRank) |
| | `GET` | `/api/reports/statistics` | GV, Admin | Thống kê số lượng bài nộp, điểm trung bình và phân loại kết quả |
| **Đạo văn (`turnitin`)** | `POST` | `/api/turnitin/scan` | GV, Admin | Chạy thuật toán quét trùng lặp đối chiếu chéo các báo cáo |
| | `GET` | `/api/turnitin/reports/{id}` | GV, Admin | Xem chi tiết tỷ lệ % trùng lặp và các câu nghi vấn sao chép |
| **Điểm số (`grades`)** | `GET` | `/api/grades` | GV, Admin | Lấy bảng điểm tiến độ và tổng kết theo học kỳ/đề tài |
| | `POST` | `/api/grades` | Giảng viên | Nhập và cập nhật điểm số, nhận xét đánh giá sinh viên |
| | `GET` | `/api/grades/export-excel` | GV, Admin | Xuất bảng điểm và danh sách đề tài ra tệp Excel `.xlsx` |
| **Học vụ (`academic`)** | `GET/POST`| `/api/academic/semesters` | Admin | Quản lý danh mục học kỳ niên khóa |
| | `GET/POST`| `/api/academic/faculties` | Admin | Quản lý danh mục Khoa |
| | `GET/POST`| `/api/academic/departments`| Admin | Quản lý danh mục Bộ môn / Chuyên ngành |
| | `GET/POST`| `/api/academic/classes` | Admin | Quản lý danh mục Lớp sinh hoạt |
| **Cấu hình (`config`)** | `GET/PUT` | `/api/config` | Admin | Tra cứu và cập nhật hạn đăng ký, hạn nộp bài, chế độ bảo trì |
| **Thông báo (`notif`)** | `GET/POST`| `/api/notifications` | Đã đăng nhập | Lấy danh sách thông báo và phát thông báo mới |

---

## 🧠 6. Toàn bộ Thuật toán Cốt lõi & Mô hình Toán học

### 6.1. Thuật toán Tóm tắt Văn bản Trích xuất (TextRank Extractive Summarizer)

Khi hệ thống ở chế độ ngoại tuyến (không có kết nối Ollama/LLM), dịch vụ `backend/services/ai_summary_service.py` kích hoạt thuật toán **TextRank** để tự động tóm tắt tài liệu báo cáo đồ án thành 5 nhóm nội dung chính:

1. **Biểu diễn đồ thị văn bản**:
   Văn bản được tách thành tập hợp các câu $V = \{S_1, S_2, \dots, S_N\}$. Mỗi câu được coi là một đỉnh trong đồ thị vô hướng có trọng số $G = (V, E)$. Trọng số của cạnh nối giữa 2 câu $S_i$ và $S_j$ được tính dựa trên hệ số tương đồng Jaccard giữa tập hợp từ vựng:
   $$W_{ij} = \frac{|T(S_i) \cap T(S_j)|}{|T(S_i) \cup T(S_j)|}$$
   *(Trong đó $T(S_i)$ là tập các từ sau khi chuẩn hóa chữ thường và lọc từ vô nghĩa)*.

2. **Công thức lan truyền xác suất PageRank (Power Iteration)**:
   Điểm trọng số độ quan trọng $S(V_i)$ của câu $V_i$ được tính lặp theo công thức:
   $$S(V_i) = \frac{1 - d}{N} + d \sum_{V_j \in \text{In}(V_i)} \frac{W_{ji}}{\sum_{V_k \in \text{Out}(V_j)} W_{jk}} S(V_j)$$
   - Hệ số suy giảm (damping factor): $d = 0.85$.
   - Xác suất dịch chuyển ngẫu nhiên (teleport probability): $\frac{1-d}{N} = \frac{0.15}{N}$.
   - Tối ưu hóa ma trận: Hệ thống biểu diễn đồ thị dưới dạng ma trận chuyển tiếp ngẫu nhiên (Stochastic Transition Matrix) $M$. Quá trình lặp hội tụ được thực hiện qua phép nhân ma trận trên **PyTorch CUDA Tensor** (hoặc NumPy):
     $$\vec{S}^{(t+1)} = \vec{T}_{\text{teleport}} + 0.85 \cdot (M^T \vec{S}^{(t)})$$
     với số vòng lặp cố định $t = 20$ vòng.

3. **Phân bổ Ứng viên Toàn cục (Global Candidate Affinity Scoring)**:
   Để tránh việc các câu bị gán sai mục hoặc trùng lặp giữa các mục, hệ thống tính toán điểm tương thích toàn cục cho câu $S_i$ đối với từng mục $D_k \in \{\text{Mục tiêu}, \text{Phương pháp}, \text{Chức năng}, \text{Công nghệ}, \text{Kết quả}\}$:
   $$\text{Affinity}(S_i, D_k) = 3.0 \times \text{KeywordMatches}(S_i, \text{Keywords}_k) + 1.5 \times S(S_i) + \text{PositionalBias}(S_i, D_k)$$
   - $\text{PositionalBias}$: Điểm ưu tiên vị trí câu trong tài liệu (ví dụ: mục tiêu thường nằm ở $30\%$ đầu văn bản; kết luận, đánh giá nằm ở $35\%$ cuối văn bản).
   - Câu có điểm tương thích cao nhất trên toàn cục sẽ được cấp phát cho nhóm tương ứng; các câu có độ trùng lặp từ vựng $> 55\%$ với câu đã chọn sẽ bị loại bỏ (De-duplication).

---

### 6.2. Thuật toán Đo độ tương đồng đề tài (Cosine Vector Similarity)

Tính năng kiểm tra đề tài tương tự (`backend/services/topic_similarity_service.py`) hoạt động độc lập nhằm bảo đảm mỗi đề tài đăng ký có tính mới:

```
[Tiêu đề + Mô tả đề tài] 
           │
           ▼
[sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2)]
           │
           ▼
    Vector nhúng d = 384
           │
           ▼
  Chuẩn hóa L2-norm:  u_hat = u / ||u||
           │
           ▼
  Tích vô hướng:  cos(theta) = u_hat . v_hat
           │
           ▼
  So sánh ngưỡng (Threshold >= 0.60) ──► Cảnh báo trùng lặp ý tưởng
```

1. **Không gian vector nhúng ngữ nghĩa (Dense Semantic Embeddings)**:
   Văn bản kết hợp `[Tiêu đề] + [Mô tả]` được đưa qua mạng nơ-ron Transformer để trích xuất vector đặc trưng trong không gian thực $\mathbb{R}^{384}$.
2. **Chuẩn hóa vector đơn vị (Unit Vector Normalization)**:
   $$\hat{u} = \frac{\vec{u}}{\|\vec{u}\|_2} = \frac{\vec{u}}{\sqrt{\sum_{i=1}^{384} u_i^2}}$$
3. **Độ tương đồng Cosin (Cosine Similarity Score)**:
   Vì cả vector truy vấn $\hat{u}$ và vector lưu trong CSDL $\hat{v}$ đều đã được chuẩn hóa độ dài về 1 ($\|\hat{u}\|_2 = \|\hat{v}\|_2 = 1$), độ tương đồng Cosin chính là tích vô hướng trực tiếp giữa 2 vector:
   $$\text{Similarity}(\vec{u}, \vec{v}) = \cos(\theta) = \hat{u} \cdot \hat{v} = \sum_{i=1}^{384} \hat{u}_i \hat{v}_i$$
   Giá trị nằm trong khoảng $[-1.0, 1.0]$. Nếu $\text{Similarity} \ge 0.60$ (ngưỡng cấu hình), đề tài sẽ bị gắn cờ cảnh báo có nguy cơ trùng lặp nội dung.
4. **Bộ nhớ đệm Vector Caching**:
   Mỗi vector embedding sau khi tính toán được lưu trữ trực tiếp dưới dạng chuỗi JSON trong bảng CSDL, giúp loại bỏ việc tính toán lại cho các đề tài cũ, đạt tốc độ so khớp $O(1)$ cho mỗi cặp đề tài.

---

### 6.3. Thuật toán Kiểm tra Trùng lặp Báo cáo (Turnitin Jaccard & Semantic Token Matching)

Dịch vụ `backend/services/turnitin_service.py` phát hiện sao chép văn bản giữa các tài liệu sinh viên nộp:

1. **Chuẩn hóa chuỗi và khử dấu Tiếng Việt (Diacritics Stripping)**:
   Chuyển đổi chuỗi tiếng Việt có dấu về bảng mã ASCII không dấu bằng thuật toán Unicode NFD, bóc tách toàn bộ dấu thanh (`Mn` combining marks) và chuyển đổi ký tự `đ/Đ` $\rightarrow$ `d/D`.
2. **Ánh xạ từ đồng nghĩa miền tin học (Semantic Token Canonicalization)**:
   Các thuật ngữ đồng nghĩa được quy chuẩn về token duy nhất để chống qua mặt thuật toán:
   - `website`, `web` $\rightarrow$ `web`
   - `ungdung`, `app`, `phanmem` $\rightarrow$ `ungdung`
   - `csdl`, `database`, `db` $\rightarrow$ `database`
   - `fontend`, `frontend`, `giaodien` $\rightarrow$ `frontend`
3. **Chỉ số Jaccard mở rộng kết hợp thưởng miền chuyên ngành (Domain Bonus)**:
   $$J(A, B) = \frac{|T_A \cap T_B|}{|T_A \cup T_B|} \times 100\%$$
   $$\text{FinalScore} = \min\left(100.0, \; J(A, B) + \text{Bonus}_{\text{domain}}\right)$$
   *(Trong đó $\text{Bonus}_{\text{domain}} = 8\%$ nếu có từ 2 khái niệm chuyên ngành cốt lõi cùng xuất hiện).*
4. **Phát hiện câu trùng lặp chi tiết (Sentence-level Plagiarism Detection)**:
   Văn bản được tách thành danh sách các câu đơn có độ dài $> 15$ ký tự. Mỗi câu $s \in A$ được coi là bị sao chép từ tài liệu $B$ nếu tỷ lệ trùng khớp token:
   $$\frac{|T_s \cap T_B|}{|T_s|} \ge 0.60 \quad (60\%)$$
   Các câu này sẽ được trích xuất làm bằng chứng đối chất cho Giảng viên.

---

### 6.4. Mô hình Hỏi đáp Tài liệu RAG (Retrieval-Augmented Generation)

Quy trình RAG (`backend/services/rag_service.py`) hỗ trợ sinh viên và giảng viên hỏi đáp ngữ cảnh trực tiếp trên tài liệu hướng dẫn và đề tài:

```
[Tài liệu văn bản / Báo cáo]
           │
           ▼
[RecursiveCharacterTextSplitter (chunk_size=500, overlap=50)]
           │
           ▼
[Sinh Vector Embedding] ──► [Lập chỉ mục HNSW trên Qdrant DB]
                                       │
[Câu hỏi của người dùng] ─────────────┤ (Truy vấn Top-K Cosine)
                                       ▼
                       [Ngữ cảnh phù hợp nhất (Context)]
                                       │
                                       ▼
                         [Prompt Injection vào LLM]
                                       │
                                       ▼
                        [Câu trả lời chính xác có dẫn chứng]
```

1. **Phân mảnh đệ quy (Recursive Text Chunking)**: Văn bản dài được chia nhỏ theo ranh giới câu và đoạn văn (`chunk_size=500`, `chunk_overlap=50`) bảo toàn ngữ cảnh ngữ nghĩa.
2. **Lập chỉ mục vector HNSW (Hierarchical Navigable Small World)**: CSDL vector Qdrant lập chỉ mục đồ thị phân tầng giúp tốc độ tìm kiếm láng giềng gần nhất (k-NN search) đạt độ phức tạp thời gian xấp xỉ $O(\log N)$.
3. **Bơm ngữ cảnh có kiểm soát (Grounding Prompting)**: Hệ thống ghép nối $K$ đoạn trích xuất có điểm tương đồng cao nhất vào prompt gửi đến LLM, ép buộc mô hình chỉ trả lời dựa trên sự thật của tài liệu.

---

### 6.5. Thuật toán Mã hóa Bảo mật Mật khẩu Argon2id

Hệ thống bảo vệ tài khoản người dùng bằng thuật toán băm mật khẩu **Argon2id** (`backend/security.py`):
- **Cơ chế lai (Hybrid Algorithm)**: Kết hợp giữa Argon2d (chống tấn công GPU time-memory trade-off) và Argon2i (chống tấn công thấu kênh phụ side-channel).
- **Bộ nhớ khó vét cạn (Memory-hard Cost)**: Yêu cầu không gian bộ nhớ RAM lớn trong quá trình tính toán mã băm, làm tê liệt khả năng phá khóa hàng loạt bằng chip chuyên dụng FPGA hoặc ASIC.
- **Cơ chế tự động nâng cấp mật khẩu (Transparent Migration)**: Khi người dùng sử dụng mật khẩu cũ (dạng văn bản gốc hoặc mã băm cũ) đăng nhập thành công, hệ thống tự động băm lại mật khẩu thành chuỗi Argon2id mới (`$argon2id$...`) và lưu vào CSDL mà không gây gián đoạn trải nghiệm người dùng.
- **Cơ chế chống Brute-Force (Lockout Policy)**: Ghi nhận số lần đăng nhập thất bại liên tiếp (`failed_attempts`). Nếu vượt quá 5 lần, tài khoản tự động bị khóa tạm thời trong 15 phút (`lockout_until`).

---

## 📂 7. Cấu trúc Thư mục Dự án

```
d:/nckh-2026/
├── requirements.txt                # Danh sách toàn bộ 22 thư viện phụ thuộc của dự án
├── TTTN_mysql.sql                  # Toàn bộ Schema CSDL MySQL/MariaDB & dữ liệu mẫu
├── TTTN.sql                        # Toàn bộ Schema CSDL PostgreSQL & dữ liệu mẫu
├── tttn_local.db                   # CSDL SQLite dự phòng ngoại tuyến (Zero-config)
├── migrate.py                      # Script Python tự động tạo database & nhập schema
├── migrate.bat                     # File 1-click kích hoạt migration CSDL trên Windows
├── thuyet_minh_de_tai_nckh_2026.txt # Hồ sơ thuyết minh đề tài NCKH đầy đủ theo mẫu
│
├── start-all.bat                   # 1-click khởi chạy toàn bộ hệ thống (Ollama AI + Backend + Frontend)
├── setup-ollama.bat                # 1-click tự động cài đặt Ollama qua winget & tải mô hình Qwen 3 14B
├── start-ollama.bat                # 1-click khởi chạy riêng máy chủ Ollama AI Server (Port 11434)
├── start-backend.bat               # 1-click khởi chạy riêng Backend FastAPI (Port 8000)
├── start-frontend.bat              # 1-click khởi chạy riêng Frontend Streamlit (Port 8501)
├── start-all.sh                    # Script khởi chạy toàn bộ trên Linux / macOS
├── start-backend.sh                # Script khởi chạy Backend trên Linux / macOS
├── start-frontend.sh               # Script khởi chạy Frontend trên Linux / macOS
│
├── qdrant_storage/                 # Thư mục lưu trữ cơ sở dữ liệu vector Qdrant nhúng
├── uploads/                        # Thư mục lưu trữ các tệp báo cáo PDF/Word được tải lên
├── tests/                          # Bộ kiểm thử tự động (Unit Tests)
│   ├── test_report_summary.py      # Kiểm thử trích xuất và tóm tắt AI báo cáo
│   └── ...
│
├── backend/                        # TOÀN BỘ MÃ NGUỒN BACKEND (FASTAPI)
│   ├── main.py                     # Khởi tạo FastAPI App, cấu hình CORS, mount static routes
│   ├── config.py                   # Quản lý toàn bộ biến môi trường, API keys, cấu hình CSDL
│   ├── database.py                 # Bộ điều hợp kết nối đa CSDL (MySQL, Postgres, SQLite)
│   ├── security.py                 # Băm Argon2id, kiểm tra lockout, Google OAuth xác thực
│   │
│   ├── services/                   # CÁC DỊCH VỤ XỬ LÝ DỮ LIỆU & AI
│   │   ├── ai_summary_service.py   # Tóm tắt đồ án & RAG Chat: Qwen 3 14B (CUDA) + TextRank Engine
│   │   ├── topic_similarity_service.py # Tìm kiếm đề tài tương tự (Cosine Vector Similarity)
│   │   ├── topic_embedding_service.py  # Trích xuất vector MiniLM-L12-v2 (sentence-transformers)
│   │   ├── rag_service.py          # Pipeline RAG hỏi đáp tài liệu đồ án với Qdrant Vector
│   │   ├── turnitin_service.py     # Phát hiện đạo văn, so khớp Jaccard và câu trùng lặp
│   │   ├── doc_parser.py           # Bóc tách văn bản: PDF (PyMuPDF), DOCX (docx), ODT
│   │   └── excel_service.py        # Đọc & xuất bảng điểm, danh sách đề tài bằng openpyxl
│   │
│   ├── routers/                    # CÁC ĐIỂM CUỐI RESTFUL API (ENDPOINTS)
│   │   ├── auth.py                 # Đăng nhập, làm mới phiên, đăng nhập Google OAuth
│   │   ├── users.py                # Quản lý người dùng, phân quyền, đặt lại mật khẩu
│   │   ├── topics.py               # Quản lý đề tài tốt nghiệp, đăng ký, duyệt đề tài
│   │   ├── reports.py              # Upload báo cáo, bóc tách text, trigger tóm tắt AI
│   │   ├── turnitin.py             # Kích hoạt quét trùng lặp báo cáo
│   │   ├── proposals.py            # Đề xuất đề tài từ sinh viên tới giảng viên
│   │   ├── grades.py               # Chấm điểm báo cáo, tổng kết điểm hội đồng
│   │   ├── academic.py             # Quản lý Học kỳ, Khoa, Bộ môn, Lớp học
│   │   ├── system_config.py        # Cấu hình hạn nộp bài, thời gian mở đăng ký, bảo trì
│   │   └── notifications.py        # Gửi và hiển thị thông báo nội bộ
│   │
│   ├── repositories/               # Lớp truy vấn dữ liệu CSDL (Data Access Layer)
│   └── schemas/                    # Pydantic Schemas định nghĩa Request/Response Models
│
└── frontend/                       # TOÀN BỘ MÃ NGUỒN GIAO DIỆN (STREAMLIT)
    ├── app.py                      # File thực thi chính, định tuyến view theo phân quyền
    ├── api_client.py               # Thư viện gọi RESTful API sang Backend FastAPI
    ├── auth_session.py             # Quản lý trạng thái phiên đăng nhập (Session State)
    ├── styles.py                   # Hệ thống CSS Design Tokens, responsive themes
    ├── summary_formatter.py        # Render HTML thẻ tóm tắt AI đồ án chuẩn giao diện
    ├── admin_components.py         # Component chuyên dụng cho trang Quản trị viên
    ├── admin.css                   # Định kiểu giao diện phân hệ Quản trị viên
    │
    └── views/                      # CÁC PHÂN HỆ GIAO DIỆN NGƯỜI DÙNG
        ├── auth_view.py            # Màn hình đăng nhập & tiện ích chọn nhanh tài khoản demo
        ├── student_view.py         # Phân hệ Sinh viên (Đăng ký, Báo cáo, Đề xuất, Chat RAG AI)
        ├── teacher_view.py         # Phân hệ Giảng viên (Quản lý đề tài, Chấm điểm, Quét Turnitin)
        └── admin_view.py           # Phân hệ Quản trị (Thống kê, Quản lý User, Cấu hình hệ thống)
```

---

## ⚡ 8. Hướng dẫn Cài đặt & Chuẩn bị Môi trường

### 8.1. Yêu cầu hệ thống (Prerequisites)
- **Hệ điều hành**: Windows 10/11, macOS hoặc Linux (Ubuntu 20.04+).
- **Python**: Phiên bản từ **3.10 trở lên** (khuyến nghị Python 3.10, 3.11, 3.12 hoặc 3.14).
- **Hệ quản trị CSDL** (chọn 1 trong 3):
  - **MySQL / MariaDB** (khuyến nghị qua XAMPP, Laragon hoặc MySQL Server độc lập port 3306).
  - **PostgreSQL** (Port 5432).
  - **SQLite** (Mặc định có sẵn trong Python, không cần cài đặt thêm).
- **GPU (Tùy chọn)**: Card đồ họa NVIDIA với CUDA 11.8+ / 12.0+ nếu muốn chạy cục bộ Ollama Qwen 3 14B tốc độ cao.

---

### 8.2. Các bước cài đặt chi tiết

#### Bước 1: Mở Terminal tại thư mục dự án và tạo môi trường ảo (Virtualenv)
```bash
# Di chuyển vào thư mục dự án
cd d:/nckh-2026

# Tạo môi trường ảo
python -m venv .venv

# Kích hoạt môi trường ảo:
# Trên Windows (Command Prompt hoặc PowerShell):
.venv\Scripts\activate

# Trên Linux / macOS:
source .venv/bin/activate
```

#### Bước 2: Cài đặt toàn bộ các thư viện phụ thuộc
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### Bước 3: Cấu hình biến môi trường (`.env`)
Tạo một file `.env` tại thư mục gốc của dự án (cùng cấp với `requirements.txt`). Mẫu nội dung `.env`:

```env
# ----------------------------------------------------
# CẤU HÌNH CƠ SỞ DỮ LIỆU (DATABASE CONFIG)
# ----------------------------------------------------
# Chế độ CSDL: 'mysql', 'postgres', hoặc 'sqlite'
DB_TYPE=mysql

# Thông số kết nối MySQL (XAMPP / Laragon)
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=
MYSQL_DATABASE=nckh

# Thông số kết nối PostgreSQL (khi DB_TYPE=postgres)
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=your_password
DB_NAME=tttn

# ----------------------------------------------------
# BẢO MẬT & XÁC THỰC GOOGLE OAUTH
# ----------------------------------------------------
SECRET_KEY=tttn-super-secure-secret-key-2026
GOOGLE_CLIENT_ID=762943846201-2d2ag34l0svm39fugij5e3bl2g979v31.apps.googleusercontent.com
ENABLE_CTU_EMAIL_DOMAIN_RESTRICTION=false

# ----------------------------------------------------
# MÔ HÌNH TRÍ TUỆ NHÂN TẠO (AI LOCAL CONFIG)
# ----------------------------------------------------
# Địa chỉ máy chủ Ollama chạy duy nhất mô hình Qwen 3 14B cục bộ (GPU CUDA, 100% Local)
OLLAMA_HOST=http://127.0.0.1:11434
QWEN_MODEL_NAME=qwen3:14b

# ----------------------------------------------------
# CẤU HÌNH KIỂM TRA ĐỀ TÀI TƯƠNG TỰ (TOPIC SIMILARITY)
# ----------------------------------------------------
TOPIC_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
TOPIC_SIMILARITY_TOP_K=5
TOPIC_SIMILARITY_THRESHOLD=0.60
```

#### Bước 4: Khởi tạo và Đồng bộ Cơ sở Dữ liệu (Database Migration)
Trước khi chạy ứng dụng lần đầu tiên, hãy thực hiện migration để tạo database và nhập dữ liệu mẫu:

- **Cách nhanh trên Windows**: Nhấp đúp chuột vào file [migrate.bat](file:///d:/nckh-2026/migrate.bat).
- **Hoặc chạy bằng lệnh Python**:
  ```bash
  python migrate.py
  ```
  Hệ thống sẽ tự động tạo cơ sở dữ liệu `nckh` (hoặc `tttn`), khởi tạo toàn bộ 15 bảng nghiệp vụ và nạp sẵn dữ liệu người dùng mẫu!

---

## 🚀 9. Cách Khởi Chạy Chương Trình

Hệ thống cung cấp hai phương thức khởi chạy: tự động bằng script hoặc thủ công bằng dòng lệnh.

### Cách 1: Khởi chạy Tự động bằng Script 1-Click (Khuyến nghị)

#### Trên hệ điều hành Windows:
- **Tự động cài đặt Ollama & tải mô hình Qwen 3 14B (chỉ cần chạy 1 lần)**:
  Nhấp đúp chuột vào file [setup-ollama.bat](file:///d:/nckh-2026/setup-ollama.bat) (tự động cài đặt Ollama qua `winget` và tải mô hình `qwen3:14b`).
- **Khởi chạy toàn bộ hệ thống (Ollama AI + Backend + Frontend)**:
  Nhấp đúp chuột vào file [start-all.bat](file:///d:/nckh-2026/start-all.bat) (tự động phát hiện và khởi động ngầm Ollama Qwen 3 14B trên port 11434, Backend FastAPI trên port 8000 và Frontend Streamlit trên port 8501).
- **Khởi chạy riêng Máy chủ AI Local (Ollama)**:
  Nhấp đúp chuột vào file [start-ollama.bat](file:///d:/nckh-2026/start-ollama.bat).
- **Khởi chạy riêng Backend (FastAPI)**:
  Nhấp đúp chuột vào file [start-backend.bat](file:///d:/nckh-2026/start-backend.bat).
- **Khởi chạy riêng Frontend (Streamlit)**:
  Nhấp đúp chuột vào file [start-frontend.bat](file:///d:/nckh-2026/start-frontend.bat).

#### Trên hệ điều hành Linux / macOS:
Cấp quyền thực thi và chạy script shell:
```bash
chmod +x start-all.sh start-backend.sh start-frontend.sh

# Chạy toàn bộ hệ thống:
./start-all.sh
```

---

### Cách 2: Khởi chạy Thủ công qua Terminal (CLI)

Mở 2 cửa sổ dòng lệnh riêng biệt:

#### Cửa sổ 1: Khởi động Backend FastAPI
```bash
# Kích hoạt venv nếu có
.venv\Scripts\activate

# Khởi động máy chủ Uvicorn
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
- **Tài liệu Swagger UI tương tác**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Tài liệu ReDoc chi tiết**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

#### Cửa sổ 2: Khởi động Frontend Streamlit
```bash
# Kích hoạt venv nếu có
.venv\Scripts\activate

# Khởi động máy chủ giao diện Streamlit
python -m streamlit run frontend/app.py --server.port 8501
```
- **Địa chỉ truy cập giao diện người dùng**: [http://localhost:8501](http://localhost:8501)

---

## 🔑 10. Danh sách Tài khoản Mẫu Thử nghiệm

Tất cả các tài khoản demo dưới đây đều có mật khẩu mặc định là: **`123`**  
*(Hệ thống đã tích hợp sẵn nút bấm **"Chọn nhanh tài khoản demo"** ngay tại màn hình đăng nhập).*

| Vai trò người dùng | Tên đăng nhập | Mật khẩu | Quyền hạn & Chức năng chính |
|---|---|---|---|
| **Quản trị viên (Admin)** | `admin` | `123` | - Xem bảng điều khiển thống kê tổng quan toàn trường.<br>- Quản lý tài khoản, thêm mới, khóa, đặt lại mật khẩu (Argon2id).<br>- Cấu hình học kỳ, khoa, bộ môn, lớp học chuyên ngành.<br>- Cấu hình thời hạn nộp bài, thời hạn đăng ký, bật/tắt chế độ bảo trì. |
| **Giảng viên (Teacher)** | `gv001` | `123` | - Khởi tạo đề tài mới (tích hợp kiểm tra trùng lặp Turnitin đề tài).<br>- Phê duyệt hoặc từ chối đề xuất đề tài từ sinh viên.<br>- Quản lý báo cáo tiến độ, xem văn bản bóc tách từ PDF/Word.<br>- Xem bản **Tóm tắt đồ án AI** và chấm điểm trực tuyến.<br>- Xuất danh sách sinh viên và bảng điểm ra file Excel. |
| **Giảng viên (Teacher)** | `gv002` | `123` | - Giảng viên bộ môn Kỹ thuật phần mềm / Trí tuệ nhân tạo. |
| **Sinh viên (Student)** | `B2113333` | `123` | - Tra cứu danh bạ đề tài, kiểm tra độ tương đồng đề tài mới.<br>- Đăng ký đề tài tốt nghiệp trực tuyến.<br>- Nộp báo cáo tiến độ (upload file Word, PDF, ODT).<br>- Xem điểm thi, xem nhận xét và đánh giá của Giảng viên.<br>- Trò chuyện với **Chatbot AI RAG** để hỏi đáp tài liệu đồ án. |
| **Sinh viên (Student)** | `B2109432` | `123` | - Sinh viên ngành Khoa học máy tính. |

---

## 🧪 11. Hướng dẫn Chạy Kiểm thử Tự động (Unit Tests)

Dự án đi kèm bộ kiểm thử đơn vị tự động để kiểm tra tính đúng đắn của bộ bóc tách tài liệu, tóm tắt AI và tính toán tương đồng:

```bash
# Chạy toàn bộ các bài kiểm thử:
python -m unittest discover tests

# Chạy riêng bài kiểm thử tóm tắt báo cáo AI:
python -m unittest tests/test_report_summary.py
```

Kết quả kiểm thử chuẩn:
```text
test_clean_emojis (tests.test_report_summary.TestReportSummary) ... ok
test_detect_compute_device (tests.test_report_summary.TestReportSummary) ... ok
test_fallback_to_textrank_when_no_llm (tests.test_report_summary.TestReportSummary) ... ok
test_format_ai_summary_card_html (tests.test_report_summary.TestReportSummary) ... ok
test_format_ai_summary_card_legacy_text (tests.test_report_summary.TestReportSummary) ... ok
test_generate_ai_summary_returns_non_empty (tests.test_report_summary.TestReportSummary) ... ok
test_parse_summary_into_sections (tests.test_report_summary.TestReportSummary) ... ok
test_textrank_extracts_structured_sections (tests.test_report_summary.TestReportSummary) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.052s

OK
```

---

## 👥 12. Nhóm Tác giả & Nghiên cứu Khoa học
- **Đề tài**: Nghiên cứu và Xây dựng Hệ sinh thái Quản lý Đồ án Tốt nghiệp & Hỗ trợ Thẩm định Báo cáo Ứng dụng Trí tuệ Nhân tạo.
- **Đơn vị thực hiện**: Khoa Công nghệ thông tin - Trường Đại học Kỹ thuật - Công nghệ Cần Thơ.
- **Năm thực hiện**: 2026.
- **Mã nguồn dự án**: [GitHub Repository](https://github.com/ntsang-dev-enzo/nckh-2026)
