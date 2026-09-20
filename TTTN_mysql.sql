-- =======================================================
-- FILE CƠ SỞ DỮ LIỆU TTTN CHO MYSQL / MARIADB (XAMPP / LARAGON)
-- =======================================================

CREATE DATABASE IF NOT EXISTS tttn CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tttn;

-- 1. Bảng Bộ môn (Chuyên ngành)
CREATE TABLE IF NOT EXISTS majors (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT
);

-- 2. Bảng Khoa (Faculty)
CREATE TABLE IF NOT EXISTS faculties (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

-- 3. Bảng Lớp học
CREATE TABLE IF NOT EXISTS classes (
    id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    faculty_id VARCHAR(20),
    major_id VARCHAR(20),
    academic_year VARCHAR(20),
    FOREIGN KEY (faculty_id) REFERENCES faculties(id) ON DELETE SET NULL,
    FOREIGN KEY (major_id) REFERENCES majors(id) ON DELETE SET NULL
);

-- 4. Bảng Người dùng
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(50) PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    role VARCHAR(20) NOT NULL, -- 'admin', 'teacher', 'student'
    major_id VARCHAR(20),
    class_id VARCHAR(20),
    faculty_id VARCHAR(20),
    faculty VARCHAR(100),
    academic_rank VARCHAR(100),
    failed_attempts INT DEFAULT 0,
    lockout_until DATETIME NULL,
    FOREIGN KEY (major_id) REFERENCES majors(id) ON DELETE SET NULL,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE SET NULL,
    FOREIGN KEY (faculty_id) REFERENCES faculties(id) ON DELETE SET NULL
);

-- 5. Bảng Học kỳ
CREATE TABLE IF NOT EXISTS semesters (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL -- 'Đang diễn ra', 'Đã kết thúc', 'Đã lưu trữ'
);

-- 6. Bảng Đề tài
CREATE TABLE IF NOT EXISTS topics (
    id VARCHAR(50) PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    teacher_id VARCHAR(50),
    topic_embedding LONGTEXT NULL,
    status VARCHAR(20) DEFAULT 'approved',
    semester_id VARCHAR(50),
    semester VARCHAR(100),
    max_students INT DEFAULT 1,
    student_id VARCHAR(50),
    department VARCHAR(100),
    date VARCHAR(20),
    file_content LONGTEXT,
    similarity_score DECIMAL(5,2) DEFAULT 0,
    type VARCHAR(50),
    tasks JSON,
    FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE SET NULL
);

-- 7. Bảng Đề tài - Sinh viên (quan hệ nhiều - nhiều)
CREATE TABLE IF NOT EXISTS topic_students (
    topic_id VARCHAR(50) NOT NULL,
    student_id VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (topic_id, student_id),
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 8. Bảng Đề xuất đề tài
CREATE TABLE IF NOT EXISTS proposals (
    id VARCHAR(50) PRIMARY KEY,
    student_id VARCHAR(50),
    teacher_id VARCHAR(50),
    topic_title TEXT NOT NULL,
    description TEXT,
    status VARCHAR(20) DEFAULT 'Chờ duyệt',
    date VARCHAR(20),
    type VARCHAR(50),
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 9. Bảng Hội đồng
CREATE TABLE IF NOT EXISTS councils (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    semester VARCHAR(100),
    president_id VARCHAR(50),
    secretary_id VARCHAR(50),
    member_id VARCHAR(50),
    student_count INT DEFAULT 0,
    FOREIGN KEY (president_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (secretary_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (member_id) REFERENCES users(id) ON DELETE SET NULL
);

-- 10. Bảng Điểm
CREATE TABLE IF NOT EXISTS grades (
    id VARCHAR(50) PRIMARY KEY,
    student_id VARCHAR(50),
    student_name VARCHAR(100),
    topic_id VARCHAR(50),
    advisor_score DECIMAL(5,2),
    reviewer_score DECIMAL(5,2),
    council_score DECIMAL(5,2),
    final_score DECIMAL(5,2),
    status VARCHAR(20),
    comments TEXT,
    advisor_comment TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE
);

-- 11. Bảng Cấu hình hệ thống
CREATE TABLE IF NOT EXISTS system_config (
    id VARCHAR(20) PRIMARY KEY,
    start_date DATE,
    register_deadline DATE,
    progress_deadline DATE,
    submit_deadline DATE,
    max_topics_per_student INT DEFAULT 1,
    max_topics_per_teacher INT DEFAULT 5,
    academic_rank VARCHAR(50),
    max_students_per_topic INT DEFAULT 2,
    max_students_thac_si INT DEFAULT 0,
    max_students_tien_si INT DEFAULT 0,
    max_students_pho_giao_su INT DEFAULT 0,
    max_students_giao_su INT DEFAULT 0,
    is_maintenance BOOLEAN DEFAULT FALSE,
    allow_teacher_edit BOOLEAN DEFAULT FALSE,
    auto_lock_registration BOOLEAN DEFAULT TRUE
);

-- 12. Bảng Thông báo
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    type VARCHAR(50) DEFAULT 'info',
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 13. Bảng Báo cáo tiến độ & Luận văn
CREATE TABLE IF NOT EXISTS topic_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    topic_id VARCHAR(50) NOT NULL,
    student_id VARCHAR(50),
    file_name VARCHAR(255),
    file_type VARCHAR(100),
    file_content LONGTEXT,
    extracted_text LONGTEXT,
    summary LONGTEXT,
    grade DECIMAL(5,2),
    comments TEXT,
    status VARCHAR(50) DEFAULT 'uploaded',
    attachments JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
);

-- =======================================================
-- DỮ LIỆU KHỞI TẠO (SEED DATA)
-- =======================================================

-- 1. Chèn Bộ môn và Lớp học
INSERT INTO majors (id, name) VALUES 
('KHMT', 'Khoa học máy tính'),
('CNTT', 'Công nghệ thông tin'),
('KTPM', 'Kỹ thuật phần mềm'),
('HTTT', 'Hệ thống thông tin')
ON DUPLICATE KEY UPDATE name=VALUES(name);

INSERT INTO classes (id, name) VALUES 
('DI21V7A1', 'DI21V7A1'),
('DI21V7A2', 'DI21V7A2'),
('DI21V7A3', 'DI21V7A3')
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 2. Chèn Users
INSERT INTO users (id, username, password, name, email, role, major_id, class_id, faculty_id, faculty, academic_rank) VALUES
('1', 'admin', '123', 'Quản trị viên hệ thống', 'qtht@gmail.com', 'admin', NULL, NULL, NULL, NULL, NULL),
('E4zlD0sJomI', 'gv001', '123', 'Trần Văn A', 'tranvana@gmail.com', 'teacher', 'KHMT', NULL, NULL, NULL, NULL),
('ef0iD-Qcwn8', 'gv002', '123', 'Trần Văn B', 'tranvanb@gmail.com', 'teacher', 'CNTT', NULL, NULL, NULL, NULL),
('7WF5HHVFbLE', 'gv003', '123', 'Trần Văn C', 'tranvanc@gmail.com', 'teacher', 'KTPM', NULL, NULL, NULL, NULL),
('I_3rtjqBC7X', 'gv004', '123', 'Trần Văn D', 'tranvand@gmail.com', 'teacher', 'HTTT', NULL, NULL, NULL, NULL),
('B2109432', 'B2109432', '123', 'Nguyễn Thị E', 'nhaeh@gmail.com', 'student', 'KHMT', 'DI21V7A1', NULL, NULL, NULL),
('B2109433', 'B2109433', '123', 'Trần Văn F', 'tvfh@gmail.com', 'student', 'CNTT', 'DI21V7A2', NULL, NULL, NULL),
('B2109434', 'B2109434', '123', 'Lê Thị G', 'ltgh@gmail.com', 'student', 'KTPM', 'DI21V7A3', NULL, NULL, NULL),
('B2109435', 'B2109435', '123', 'Phạm Văn H', 'pvh@gmail.com', 'student', 'HTTT', 'DI21V7A1', NULL, NULL, NULL),
('B2113333', 'B2113333', '123', 'Thái Gia Bảo', 'baob2113333@student.ctu.edu.vn', 'student', 'KTPM', 'DI21V7A1', NULL, NULL, NULL)
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 3. Chèn Học kỳ
INSERT INTO semesters (id, name, status) VALUES
('1', 'Học kỳ 1: 2024 - 2025', 'Đã kết thúc'),
('2', 'Học kỳ 2: 2024 - 2025', 'Đã lưu trữ'),
('3', 'Học kỳ 3: 2024 - 2025', 'Đang diễn ra'),
('4', 'Học kỳ 1: 2025 - 2026', 'Đã kết thúc'),
('5', 'Học kỳ 2: 2025 - 2026', 'Đã lưu trữ')
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 4. Chèn Đề tài (topics)
INSERT INTO topics (id, title, teacher_id, status, semester, max_students, department, date, student_id) VALUES
('b271', 'Hệ thống Quản lý đề tài tốt nghiệp', 'E4zlD0sJomI', 'approved', 'Học kỳ 1: 2024 - 2025', 1, NULL, NULL, NULL),
('cd2d', 'Hệ thống Quản lý đề tài', 'E4zlD0sJomI', 'approved', 'Học kỳ 1: 2026 - 2027', 1, 'Công nghệ thông tin', '27/02/2025', NULL),
('cf33', 'Hệ thống đk luận văn', 'E4zlD0sJomI', 'approved', 'Học kỳ 3: 2024 - 2025', 3, NULL, '28/02/2025', NULL),
('baef', 'Hệ thống Quản lý đề tài abc', 'E4zlD0sJomI', 'approved', 'Học kỳ 3: 2024 - 2025', 1, NULL, '28/02/2025', NULL),
('d222', 'Tìm hiểu ReactJs', 'E4zlD0sJomI', 'pending', 'Học kỳ 3: 2024 - 2025', 3, NULL, '01/03/2025', 'B2113333'),
('adad', 'Xây dựng api bằng nodeJs', 'I_3rtjqBC7X', 'pending', 'Học kỳ 3: 2024 - 2025', 3, NULL, '01/03/2025', 'B2113333'),
('e3ef', 'Xây dựng website bán hàng', 'E4zlD0sJomI', 'approved', 'Học kỳ 3: 2024 - 2025', 1, NULL, '04/03/2025', NULL),
('7070', 'Quản lý điểm', '7WF5HHVFbLE', 'pending', 'Học kỳ 3: 2024 - 2025', 3, NULL, '06/03/2025', 'B2113333'),
('9d0e', 'abc', 'E4zlD0sJomI', 'approved', 'Học kỳ 3: 2024 - 2025', 1, 'Khoa học máy tính', '07/03/2025', NULL),
('d296', 'Hệ thống đăng ký và quản lý đề tài Niên luận / Luận văn, có kiểm tra việc trùng lắp nội dung văn bản.', '7WF5HHVFbLE', 'approved', 'Học kỳ 3: 2024 - 2025', 3, NULL, '08/03/2025', 'B2113333')
ON DUPLICATE KEY UPDATE title=VALUES(title);

-- Cập nhật topic_students
INSERT INTO topic_students (topic_id, student_id) VALUES
('d222', 'B2113333'),
('adad', 'B2113333'),
('7070', 'B2113333'),
('d296', 'B2113333')
ON DUPLICATE KEY UPDATE student_id=VALUES(student_id);

-- 5. Chèn Cấu hình hệ thống
INSERT INTO system_config (id, start_date, register_deadline, progress_deadline, submit_deadline, max_topics_per_student, max_topics_per_teacher, academic_rank, max_students_per_topic, is_maintenance, allow_teacher_edit, auto_lock_registration) VALUES
('1', '2026-04-06', '2026-05-06', '2026-06-06', '2026-07-06', 1, 5, 'Thạc sĩ', 2, false, false, true),
('2', '2026-06-25', '2026-06-26', '2026-06-27', '2026-06-28', 1, 5, 'Tiến sĩ', 2, false, false, true)
ON DUPLICATE KEY UPDATE register_deadline=VALUES(register_deadline);

-- 6. Chèn Đề xuất
INSERT INTO proposals (id, student_id, teacher_id, topic_title, status, date) VALUES
('b333', 'B2109432', 'E4zlD0sJomI', 'Tìm hiểu VueJS và ứng dụng', 'Chờ duyệt', '15/05/2025'),
('c444', 'B2109433', 'ef0iD-Qcwn8', 'Xây dựng website bán mỹ phẩm', 'Chờ duyệt', '16/05/2025'),
('d555', 'B2109434', '7WF5HHVFbLE', 'Hệ thống điểm danh sinh viên', 'Từ chối', '18/05/2025'),
('e666', 'B2109435', 'I_3rtjqBC7X', 'Phát triển ứng dụng mobile với React Native', 'Chờ duyệt', '23/05/2025')
ON DUPLICATE KEY UPDATE topic_title=VALUES(topic_title);

-- 7. Chèn Điểm
INSERT INTO grades (id, student_id, student_name, topic_id, advisor_score, reviewer_score, council_score, final_score, status) VALUES
('g1', 'B2109432', 'Nguyễn Thị E', 'b271', 8.5, 8.0, 8.5, 8.3, 'Đã qua'),
('g2', 'B2109433', 'Trần Văn F', 'cd2d', 9.0, 8.5, 9.0, 8.8, 'Đã qua')
ON DUPLICATE KEY UPDATE final_score=VALUES(final_score);
