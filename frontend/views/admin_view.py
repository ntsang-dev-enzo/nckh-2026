"""Admin presentation; existing API contracts and management actions are preserved."""
from collections import Counter

import streamlit as st
from frontend import api_client
from frontend.academic_chat_component import render_academic_chat_workspace
from frontend.admin_components import (
    ROLE_LABELS, SECTIONS, apply_admin_section_visibility, data_table, empty_state, page_header, section_header,
    render_admin_sidebar,
)


def render_admin_view(user: dict):
    # Preserve the original reads and mounted widgets across section navigation.
    users = api_client.get_users()
    topics = api_client.get_topics()
    stats = api_client.get_report_statistics()
    majors = api_client.get_majors()
    semesters = api_client.get_semesters()
    faculties = api_client.get_faculties()
    classes = api_client.get_classes()
    cfg = api_client.get_system_config() or {}
    if "_pending_admin_tab" in st.session_state:
        st.session_state["admin_section"] = st.session_state.pop("_pending_admin_tab")
    elif "admin_section" not in st.session_state or st.session_state["admin_section"] not in SECTIONS:
        st.session_state["admin_section"] = SECTIONS[0]
    st.session_state["admin_tabs"] = st.session_state["admin_section"]
    with st.container(key="admin_workspace"):

        navigation_column, content_column = st.columns([1, 4], gap="large")
        with navigation_column:
            render_admin_sidebar(user)
        with content_column:
            apply_admin_section_visibility()
            with st.container(key="admin_page_overview"):
                _render_overview(users, topics, stats)
            with st.container(key="admin_page_users"):
                _render_users(users, majors)
            with st.container(key="admin_page_academic"):
                _render_academic(semesters, faculties, majors, classes)
            with st.container(key="admin_page_config"):
                _render_config(cfg)
            with st.container(key="admin_page_rag_assistant"):
                render_academic_chat_workspace(user, role="admin")

def _render_overview(users, topics, stats):
    page_header("Tổng quan đào tạo", "Theo dõi người dùng, đề tài và kết quả báo cáo trên toàn hệ thống.")
    metrics = (
        ("Tổng người dùng", len(users)),
        ("Giảng viên", sum(u.get("role") == "teacher" for u in users)),
        ("Sinh viên", sum(u.get("role") == "student" for u in users)),
        ("Đề tài tốt nghiệp", len(topics)),
    )
    with st.container(key="admin_kpi_strip", border=True):
        section_header("Quy mô hệ thống")
        for column, (label, value) in zip(st.columns([1.3, 1, 1, 1.3]), metrics):
            with column:
                st.metric(label, value)
    st.caption("Số lượng theo danh sách hiện có trong hệ thống.")
    chart_column, report_column = st.columns([3, 2], gap="medium")
    with chart_column, st.container(key="admin_chart_panel", border=True):
        section_header("Đề tài theo chuyên ngành", "Phân bố số lượng đề tài trong toàn bộ danh sách.")
        counts = Counter(t.get("department") or "Khác" for t in topics)
        if counts:
            chart_data = [
                {"Chuyên ngành": name, "Số đề tài": count}
                for name, count in counts.most_common()
            ]
            st.bar_chart(
                chart_data, x="Chuyên ngành", y="Số đề tài",
                horizontal=True, color="#1e3a8a", height=max(240, len(counts) * 40),
                use_container_width=True,
            )
            st.caption("Nhóm Khác bao gồm đề tài chưa có thông tin chuyên ngành.")
        else:
            empty_state("Chưa có dữ liệu đề tài", "Biểu đồ sẽ xuất hiện khi danh sách đề tài có dữ liệu.")
    with report_column, st.container(key="admin_report_panel", border=True):
        section_header("Báo cáo & kết quả", "Tổng hợp báo cáo đã nộp và điểm đánh giá.")
        if stats:
            data_table([
                {"Chỉ số": "Báo cáo đã nộp", "Giá trị": str(stats.get("totalReports", 0))},
                {"Chỉ số": "Báo cáo đã chấm điểm", "Giá trị": str(stats.get("gradedReports", 0))},
                {"Chỉ số": "Điểm trung bình", "Giá trị": f"{stats.get('averageGrade', 0.0)} / 10"},
            ])
            if not stats.get("gradedReports"):
                st.caption("Chưa có báo cáo được chấm điểm để đánh giá điểm trung bình.")
        else:
            empty_state("Chưa có thống kê báo cáo", "Hiện chưa nhận được dữ liệu thống kê từ hệ thống.")


def _render_users(users, majors):
    page_header("Quản lý người dùng", "Tra cứu tài khoản, thêm người dùng và quản lý thông tin truy cập.")
    with st.expander("Thêm tài khoản", icon=":material/person_add:"):
        with st.form("create_user_form"):
            section_header("Thông tin tài khoản", "Tên đăng nhập, họ tên và email là các trường bắt buộc.")
            left, right = st.columns(2)
            with left:
                cu_uname = st.text_input("Tên đăng nhập *", help="Username, mã số sinh viên hoặc mã số giảng viên.")
                cu_name = st.text_input("Họ và tên *")
                cu_role = st.selectbox("Vai trò", ["student", "teacher", "admin"], format_func=lambda role: ROLE_LABELS[role])
            with right:
                cu_pass = st.text_input("Mật khẩu ban đầu", value="123", type="password")
                cu_email = st.text_input("Email *")
                maj_opts = {m["name"]: m["id"] for m in majors}
                cu_maj = st.selectbox("Chuyên ngành / Bộ môn", list(maj_opts) if maj_opts else ["Không"])
            if st.form_submit_button("Lưu người dùng", type="primary"):
                if not cu_uname or not cu_name or not cu_email:
                    st.error("Vui lòng điền đủ thông tin bắt buộc!")
                else:
                    ok, res = api_client.create_user({
                        "username": cu_uname.strip(), "password": cu_pass,
                        "name": cu_name.strip(), "email": cu_email.strip(),
                        "role": cu_role, "majorId": maj_opts.get(cu_maj),
                    })
                    if ok:
                        st.success("Tạo người dùng thành công!")
                        st.rerun()
                    else:
                        st.error(f"Lỗi: {res}")
    with st.container(key="admin_users_toolbar"):
        count_column, filter_column = st.columns([3, 2], vertical_alignment="bottom")
        with filter_column:
            role_filter = st.selectbox(
                "Lọc theo vai trò", ["Tất cả", "teacher", "student", "admin"],
                format_func=lambda role: ROLE_LABELS.get(role, role),
            )
        filtered_users = users if role_filter == "Tất cả" else [u for u in users if u.get("role") == role_filter]
        with count_column:
            section_header("Danh sách tài khoản")
            st.caption(f"{len(filtered_users)} tài khoản trong danh sách · {len(users)} tài khoản toàn hệ thống")
    if not filtered_users:
        empty_state("Không có tài khoản để hiển thị", "Chọn vai trò khác hoặc thêm tài khoản bằng biểu mẫu phía trên.")
        return
    list_column, actions_column = st.columns([3, 1.25], gap="medium")
    with list_column:
        data_table([
            {
                "Họ và tên": u.get("name"), "Tên đăng nhập": u.get("username"),
                "Vai trò": ROLE_LABELS.get(u.get("role"), u.get("role")),
                "Email": u.get("email"), "Bộ môn": u.get("majorName") or "Chưa phân",
                "Lớp": u.get("classId") or "—",
            }
            for u in filtered_users
        ])
    with actions_column, st.container(key="admin_account_actions", border=True):
        section_header("Thao tác tài khoản", "Chọn tài khoản cần đặt lại mật khẩu hoặc xóa.")
        user_by_id = {u["id"]: u for u in filtered_users}
        selected_id = st.selectbox(
            "Tài khoản", list(user_by_id), key="admin_selected_user",
            format_func=lambda uid: f"{user_by_id[uid].get('name')} · {user_by_id[uid].get('username')}",
        )
        u = user_by_id[selected_id]
        if st.button("Đặt lại mật khẩu", key=f"rst_{u['id']}", icon=":material/key:", help="Đặt lại mật khẩu của tài khoản đã chọn về 123."):
            ok, res = api_client.reset_password(u["id"], "123")
            if ok:
                st.success("Mật khẩu đã được đặt lại về '123'!")
            else:
                st.error(f"Không thể đặt lại mật khẩu: {res}")
        if u.get("username") != "admin":
            if st.button("Xóa tài khoản", key=f"del_u_{u['id']}", icon=":material/delete:"):
                ok, res = api_client.delete_user(u["id"])
                if ok:
                    st.success("Đã xóa tài khoản!")
                    st.rerun()
                else:
                    st.error(f"Không thể xóa tài khoản: {res}")


def _render_academic(semesters, faculties, majors, classes):
    page_header("Danh mục đào tạo", "Quản lý học kỳ và danh mục khoa, bộ môn, lớp học của hệ thống.")
    semester_tab, faculty_tab, major_tab, class_tab = st.tabs(["Học kỳ", "Khoa", "Bộ môn / Chuyên ngành", "Lớp học"])
    with semester_tab:
        section_header("Danh sách học kỳ", f"{len(semesters)} học kỳ")
        if semesters:
            data_table([{"Học kỳ": s.get("name"), "Trạng thái": s.get("status")} for s in semesters])
            with st.expander("Xóa học kỳ"):
                semester_by_id = {s["id"]: s for s in semesters}
                selected_id = st.selectbox("Học kỳ cần xóa", list(semester_by_id), format_func=lambda sid: semester_by_id[sid].get("name"))
                if st.button("Xóa học kỳ", key=f"del_sem_{selected_id}", icon=":material/delete:"):
                    api_client.delete_semester(selected_id)
                    st.rerun()
        else:
            empty_state("Chưa có học kỳ", "Thêm học kỳ bằng biểu mẫu bên dưới.")
        with st.form("add_sem"):
            section_header("Thêm học kỳ")
            left, right = st.columns([2, 1])
            with left:
                n_sem_name = st.text_input("Tên học kỳ mới", placeholder="Ví dụ: Học kỳ 1: 2026 - 2027")
            with right:
                n_sem_stat = st.selectbox("Trạng thái", ["Đang diễn ra", "Đã kết thúc", "Đã lưu trữ"])
            if st.form_submit_button("Thêm học kỳ", type="primary"):
                if n_sem_name:
                    api_client.create_semester({"name": n_sem_name, "status": n_sem_stat})
                    st.rerun()
    with faculty_tab:
        section_header("Danh sách khoa", f"{len(faculties)} khoa")
        if faculties:
            data_table([{"Mã khoa": f.get("id"), "Tên khoa": f.get("name")} for f in faculties])
        else:
            empty_state("Chưa có khoa", "Thêm khoa bằng biểu mẫu bên dưới.")
        with st.form("add_fac"):
            section_header("Thêm khoa")
            left, right = st.columns([1, 2])
            with left:
                f_id = st.text_input("Mã khoa")
            with right:
                f_name = st.text_input("Tên khoa")
            if st.form_submit_button("Thêm khoa", type="primary"):
                if f_id and f_name:
                    api_client.create_faculty({"id": f_id, "name": f_name})
                    st.rerun()
    with major_tab:
        section_header("Danh sách bộ môn / chuyên ngành", f"{len(majors)} bộ môn / chuyên ngành")
        if majors:
            data_table([{"Mã bộ môn": m.get("id"), "Tên bộ môn / Chuyên ngành": m.get("name")} for m in majors])
        else:
            empty_state("Chưa có bộ môn", "Thêm bộ môn hoặc chuyên ngành bằng biểu mẫu bên dưới.")
        with st.form("add_maj"):
            section_header("Thêm bộ môn / chuyên ngành")
            left, right = st.columns([1, 2])
            with left:
                m_id = st.text_input("Mã bộ môn / Chuyên ngành")
            with right:
                m_name = st.text_input("Tên bộ môn / Chuyên ngành")
            if st.form_submit_button("Thêm bộ môn", type="primary"):
                if m_id and m_name:
                    api_client.create_major({"id": m_id, "name": m_name})
                    st.rerun()
    with class_tab:
        section_header("Danh sách lớp học", f"{len(classes)} lớp học")
        if classes:
            data_table([{"Mã lớp": c.get("id"), "Tên lớp": c.get("name")} for c in classes])
        else:
            empty_state("Chưa có lớp học", "Danh sách sẽ xuất hiện khi hệ thống có dữ liệu lớp học.")


def _render_config(cfg):
    page_header("Cấu hình hệ thống", "Thiết lập thời hạn và quy định đăng ký đề tài tốt nghiệp.")
    cfg_id = cfg.get("id", "1")
    with st.form("sys_cfg_form"):
        settings_column, maintenance_column = st.columns([2, 1], gap="medium")
        with settings_column:
            with st.container(key="admin_config_deadlines", border=True):
                section_header("Thời hạn", "Nhập ngày theo định dạng YYYY-MM-DD.")
                left, right = st.columns(2)
                with left:
                    c_reg_dl = st.text_input("Hạn đăng ký đề tài", value=str(cfg.get("register_deadline") or "2026-06-30"))
                with right:
                    c_sub_dl = st.text_input("Hạn nộp báo cáo / Luận văn", value=str(cfg.get("submit_deadline") or "2026-07-30"))
            with st.container(key="admin_config_limits", border=True):
                section_header("Giới hạn đăng ký")
                left, right = st.columns(2)
                with left:
                    c_max_st_top = st.number_input("Sinh viên tối đa trên một đề tài", min_value=1, max_value=5, value=int(cfg.get("max_students_per_topic") or 2))
                with right:
                    c_max_top_st = st.number_input("Đề tài tối đa mỗi sinh viên", min_value=1, max_value=3, value=int(cfg.get("max_topics_per_student") or 1))
        with maintenance_column, st.container(key="admin_config_maintenance", border=True):
            section_header("Bảo trì hệ thống", "Khi bật, hệ thống tạm khóa đăng nhập theo cấu hình bảo trì hiện tại.")
            c_maint = st.checkbox("Bật chế độ bảo trì", value=bool(cfg.get("is_maintenance")))
            if cfg.get("is_maintenance"):
                st.warning("Chế độ bảo trì đang được bật trong cấu hình đã lưu.")
        st.divider()
        if st.form_submit_button("Lưu cấu hình", type="primary"):
            ok, res = api_client.update_system_config(cfg_id, {
                "register_deadline": c_reg_dl, "submit_deadline": c_sub_dl,
                "max_students_per_topic": c_max_st_top,
                "max_topics_per_student": c_max_top_st, "is_maintenance": c_maint,
            })
            if ok:
                st.success("Đã cập nhật cấu hình hệ thống thành công!")
                st.rerun()
            else:
                st.error(f"Lỗi: {res}")
