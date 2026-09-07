import streamlit as st
from frontend import api_client

def render_admin_view(user: dict):
    st.markdown(f"""
        <div class="app-header">
            <div>
                <h1>Cổng Quản trị Hệ thống (Admin)</h1>
                <p>Quản trị viên: <b>{user.get('name', 'Admin')}</b> | Hệ thống Quản lý Đề tài Tốt nghiệp</p>
            </div>
            <div>
                <span class="badge-red" style="font-size: 0.9rem; padding: 0.4rem 1rem;">👑 Quản trị viên</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Thống kê Tổng quan",
        "👥 Quản lý Người dùng",
        "🏫 Danh mục Học tập",
        "⚙️ Cấu hình Hệ thống"
    ])

    # -------------------------------------------------------------
    # TAB 1: THỐNG KÊ TỔNG QUAN
    # -------------------------------------------------------------
    with tab1:
        st.subheader("Chỉ số hoạt động toàn hệ thống")
        users = api_client.get_users()
        topics = api_client.get_topics()
        stats = api_client.get_report_statistics()

        teachers_count = len([u for u in users if u.get("role") == "teacher"])
        students_count = len([u for u in users if u.get("role") == "student"])

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Tổng người dùng", len(users))
        with col2:
            st.metric("Giảng viên", teachers_count)
        with col3:
            st.metric("Sinh viên", students_count)
        with col4:
            st.metric("Đề tài tốt nghiệp", len(topics))

        st.markdown("---")
        c_r1, c_r2 = st.columns(2)
        with c_r1:
            st.markdown("### 📈 Thống kê Báo cáo & Điểm số")
            st.write(f"- **Tổng số báo cáo đã nộp**: `{stats.get('totalReports', 0)}`")
            st.write(f"- **Báo cáo đã được chấm điểm**: `{stats.get('gradedReports', 0)}`")
            st.write(f"- **Điểm trung bình toàn khóa**: `{stats.get('averageGrade', 0.0)} / 10`")
        
        with c_r2:
            st.markdown("### 🎓 Đề tài theo Chuyên ngành")
            dept_counts = {}
            for t in topics:
                d = t.get("department") or "Khác"
                dept_counts[d] = dept_counts.get(d, 0) + 1
            st.bar_chart(dept_counts)

    # -------------------------------------------------------------
    # TAB 2: QUẢN LÝ NGƯỜI DÙNG
    # -------------------------------------------------------------
    with tab2:
        st.subheader("Quản lý tài khoản người dùng")
        
        role_filter = st.selectbox("Lọc theo vai trò:", ["Tất cả", "teacher", "student", "admin"])
        filtered_users = users if role_filter == "Tất cả" else [u for u in users if u.get("role") == role_filter]

        st.caption(f"Tổng số: **{len(filtered_users)}** tài khoản.")

        # Create new user modal / expander
        with st.expander("➕ Thêm tài khoản người dùng mới"):
            with st.form("create_user_form"):
                cu_uname = st.text_input("Tên đăng nhập (Username / MSSV / MSGV):")
                cu_pass = st.text_input("Mật khẩu ban đầu (sẽ mã hóa bằng passlib[argon2]):", value="123")
                cu_name = st.text_input("Họ và tên:")
                cu_email = st.text_input("Địa chỉ Email:")
                cu_role = st.selectbox("Vai trò (Role):", ["student", "teacher", "admin"])
                
                majors = api_client.get_majors()
                maj_opts = {m["name"]: m["id"] for m in majors}
                cu_maj = st.selectbox("Chuyên ngành / Bộ môn:", list(maj_opts.keys()) if maj_opts else ["Không"])

                submit_user = st.form_submit_button("Lưu người dùng", type="primary")
                if submit_user:
                    if not cu_uname or not cu_name or not cu_email:
                        st.error("Vui lòng điền đủ thông tin bắt buộc!")
                    else:
                        ok, res = api_client.create_user({
                            "username": cu_uname.strip(),
                            "password": cu_pass,
                            "name": cu_name.strip(),
                            "email": cu_email.strip(),
                            "role": cu_role,
                            "majorId": maj_opts.get(cu_maj)
                        })
                        if ok:
                            st.success("Tạo người dùng thành công!")
                            st.rerun()
                        else:
                            st.error(f"Lỗi: {res}")

        # List users with actions
        for u in filtered_users:
            with st.container(border=True):
                uc1, uc2 = st.columns([3.5, 1.5])
                with uc1:
                    role_badge = "👨‍🏫 Giảng viên" if u.get('role') == 'teacher' else ("🎓 Sinh viên" if u.get('role') == 'student' else "👑 Admin")
                    st.markdown(f"**{u.get('name')}** (`{u.get('username')}`) - {role_badge}")
                    st.caption(f"Email: `{u.get('email')}` | Bộ môn: `{u.get('majorName') or 'Chưa phân'}` | Lớp: `{u.get('classId') or 'N/A'}`")
                with uc2:
                    b_rst, b_del = st.columns(2)
                    with b_rst:
                        if st.button("🔑 Reset", key=f"rst_{u['id']}", help="Reset mật khẩu về '123' mã hóa Argon2"):
                            ok, res = api_client.reset_password(u["id"], "123")
                            if ok:
                                st.success("Mật khẩu đã reset về '123'!")
                            else:
                                st.error("Lỗi reset")
                    with b_del:
                        if u.get("username") != "admin":
                            if st.button("🗑️ Xóa", key=f"del_u_{u['id']}"):
                                ok, res = api_client.delete_user(u["id"])
                                if ok:
                                    st.success("Đã xóa tài khoản!")
                                    st.rerun()

    # -------------------------------------------------------------
    # TAB 3: DANH MỤC HỌC TẬP
    # -------------------------------------------------------------
    with tab3:
        st.subheader("Quản lý Danh mục Học tập & Đào tạo")
        d_sem, d_fac, d_maj, d_cls = st.tabs(["📅 Học kỳ", "🏛️ Khoa", "🔬 Bộ môn (Chuyên ngành)", "🏫 Lớp học"])

        with d_sem:
            semesters = api_client.get_semesters()
            st.markdown("#### Danh sách Học kỳ")
            for s in semesters:
                col_s1, col_s2 = st.columns([3, 1])
                with col_s1:
                    st.write(f"**{s.get('name')}** - Trạng thái: `{s.get('status')}`")
                with col_s2:
                    if st.button("Xóa", key=f"del_sem_{s['id']}"):
                        api_client.delete_semester(s["id"])
                        st.rerun()

            with st.form("add_sem"):
                n_sem_name = st.text_input("Tên học kỳ mới:", placeholder="Ví dụ: Học kỳ 1: 2026 - 2027")
                n_sem_stat = st.selectbox("Trạng thái:", ["Đang diễn ra", "Đã kết thúc", "Đã lưu trữ"])
                if st.form_submit_button("Thêm học kỳ"):
                    if n_sem_name:
                        api_client.create_semester({"name": n_sem_name, "status": n_sem_stat})
                        st.rerun()

        with d_fac:
            faculties = api_client.get_faculties()
            for f in faculties:
                st.write(f"- **{f.get('name')}** (Mã: `{f.get('id')}`)")
            with st.form("add_fac"):
                f_id = st.text_input("Mã Khoa:")
                f_name = st.text_input("Tên Khoa:")
                if st.form_submit_button("Thêm Khoa"):
                    if f_id and f_name:
                        api_client.create_faculty({"id": f_id, "name": f_name})
                        st.rerun()

        with d_maj:
            majors = api_client.get_majors()
            for m in majors:
                st.write(f"- **{m.get('name')}** (Mã: `{m.get('id')}`)")
            with st.form("add_maj"):
                m_id = st.text_input("Mã Bộ môn / Chuyên ngành:")
                m_name = st.text_input("Tên Bộ môn / Chuyên ngành:")
                if st.form_submit_button("Thêm Bộ môn"):
                    if m_id and m_name:
                        api_client.create_major({"id": m_id, "name": m_name})
                        st.rerun()

        with d_cls:
            classes = api_client.get_classes()
            for c in classes:
                st.write(f"- Lớp **{c.get('name')}** (Mã: `{c.get('id')}`)")

    # -------------------------------------------------------------
    # TAB 4: CẤU HÌNH HỆ THỐNG
    # -------------------------------------------------------------
    with tab4:
        st.subheader("Cấu hình thời hạn & quy chế tốt nghiệp")
        cfg = api_client.get_system_config() or {}
        cfg_id = cfg.get("id", "1")

        with st.form("sys_cfg_form"):
            c_reg_dl = st.text_input("Hạn chót Đăng ký đề tài (YYYY-MM-DD):", value=str(cfg.get("register_deadline") or "2026-06-30"))
            c_sub_dl = st.text_input("Hạn chót Nộp báo cáo / Luận văn (YYYY-MM-DD):", value=str(cfg.get("submit_deadline") or "2026-07-30"))
            
            c_max_st_top = st.number_input("Số lượng sinh viên tối đa / 1 đề tài:", min_value=1, max_value=5, value=int(cfg.get("max_students_per_topic") or 2))
            c_max_top_st = st.number_input("Số đề tài tối đa sinh viên được đăng ký:", min_value=1, max_value=3, value=int(cfg.get("max_topics_per_student") or 1))
            
            c_maint = st.checkbox("🚧 Bật chế độ bảo trì hệ thống (Tạm khóa đăng nhập thông thường)", value=bool(cfg.get("is_maintenance")))

            save_cfg = st.form_submit_button("💾 Lưu Cấu hình Hệ thống", type="primary")
            if save_cfg:
                ok, res = api_client.update_system_config(cfg_id, {
                    "register_deadline": c_reg_dl,
                    "submit_deadline": c_sub_dl,
                    "max_students_per_topic": c_max_st_top,
                    "max_topics_per_student": c_max_top_st,
                    "is_maintenance": c_maint
                })
                if ok:
                    st.success("Đã cập nhật cấu hình hệ thống thành công!")
                    st.rerun()
                else:
                    st.error(f"Lỗi: {res}")
