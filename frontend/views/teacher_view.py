import html
import streamlit as st
from frontend import api_client
from frontend.academic_chat_component import render_academic_chat_workspace
from frontend.summary_formatter import render_ai_summary_card
from frontend.styles import apply_report_review_styles
from frontend.admin_components import (
    TEACHER_SECTIONS,
    render_teacher_sidebar,
    apply_teacher_section_visibility,
    page_header,
    section_header,
    empty_state,
)


def render_teacher_view(user: dict):
    teacher_id = user["id"]

    # Session section handling with fallback & pending support
    if "_pending_teacher_tab" in st.session_state:
        st.session_state["teacher_section"] = st.session_state.pop("_pending_teacher_tab")
    elif "teacher_section" not in st.session_state or st.session_state["teacher_section"] not in TEACHER_SECTIONS:
        st.session_state["teacher_section"] = TEACHER_SECTIONS[0]

    # Synchronize legacy teacher_tabs key if used by any component
    st.session_state["teacher_tabs"] = st.session_state["teacher_section"]

    topics = api_client.get_topics(teacher_id=teacher_id)
    reports = api_client.get_reports(teacher_id=teacher_id)
    proposals = api_client.get_proposals(teacher_id=teacher_id)

    with st.container(key="teacher_workspace"):
        navigation_column, content_column = st.columns([1, 4], gap="large")
        with navigation_column:
            render_teacher_sidebar(user)
        with content_column:
            apply_teacher_section_visibility()
            with st.container(key="teacher_page_dashboard"):
                _render_dashboard(teacher_id, topics, reports, proposals)
            with st.container(key="teacher_page_topics"):
                _render_topics(teacher_id, topics)
            with st.container(key="teacher_page_create_topic"):
                _render_create_topic(teacher_id)
            with st.container(key="teacher_page_proposals"):
                _render_proposals(proposals)
            with st.container(key="teacher_page_reports"):
                _render_reports(reports, user)
            with st.container(key="teacher_page_rag_assistant"):
                _render_teacher_rag_assistant(user, topics, reports)
            with st.container(key="teacher_page_export_excel"):
                _render_export_excel(teacher_id, user)


# -------------------------------------------------------------
# SECTION 1: BẢNG ĐIỀU KHIỂN
# -------------------------------------------------------------
def _render_dashboard(teacher_id, topics, reports, proposals):
    page_header(
        "Bảng điều khiển",
        "Tổng quan hoạt động hướng dẫn đồ án và xử lý nhanh các yêu cầu phê duyệt.",
        eyebrow="TTTN PORTAL / PHÂN HỆ GIẢNG VIÊN",
        header_label="Không gian Giảng viên",
    )

    total_students = sum(t.get("currentStudents", 0) for t in topics)
    pending_proposals = len([p for p in proposals if p.get("status") == "Chờ duyệt"])

    with st.container(key="teacher_kpi_strip", border=True):
        section_header("Chỉ số hướng dẫn")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Tổng số đề tài", len(topics))
        with c2:
            st.metric("Sinh viên đang hướng dẫn", total_students)
        with c3:
            st.metric("Báo cáo đã nộp", len(reports))
        with c4:
            st.metric("Đề xuất chờ duyệt", pending_proposals)

    # Pending topic registrations by students
    pending_registrations = []
    for t in topics:
        for s in t.get("students", []):
            if s.get("status") == "pending":
                pending_registrations.append({"topic": t, "student": s})

    st.markdown("---")
    section_header("Yêu cầu đăng ký đồ án chờ phê duyệt", "Sinh viên đã gửi đăng ký thực hiện đề tài do Thầy/Cô phụ trách.")
    if not pending_registrations:
        st.info("Hiện không có sinh viên nào đang chờ phê duyệt đăng ký đồ án.")
    else:
        for pr in pending_registrations:
            pt = pr["topic"]
            ps = pr["student"]
            with st.container(border=True):
                col_p1, col_p2 = st.columns([3.5, 1.5])
                with col_p1:
                    st.markdown(f"**Đề tài: {pt.get('title')}**")
                    st.write(f"Sinh viên: **{ps.get('name')}** (MSSV: `{ps.get('username')}`) - Lớp: `{ps.get('classId') or 'Chưa rõ'}`")
                    st.caption(f"Email: {ps.get('email')}")
                with col_p2:
                    b_ok, b_rej = st.columns(2)
                    with b_ok:
                        if st.button("Duyệt", key=f"dash_app_st_{pt['id']}_{ps['id']}", icon=":material/check:", type="primary", use_container_width=True):
                            ok, res = api_client.approve_topic_student(pt["id"], ps["id"])
                            if ok:
                                st.success("Đã phê duyệt sinh viên thực hiện đồ án!")
                                st.rerun()
                            else:
                                st.error(f"Lỗi: {res}")
                    with b_rej:
                        if st.button("Từ chối", key=f"dash_rej_st_{pt['id']}_{ps['id']}", icon=":material/close:", use_container_width=True):
                            ok, res = api_client.remove_topic_student(pt["id"], ps["id"])
                            if ok:
                                st.warning("Đã từ chối yêu cầu đăng ký!")
                                st.rerun()
                            else:
                                st.error(f"Lỗi: {res}")

    st.markdown("---")
    section_header("Đề xuất đề tài mới từ sinh viên cần duyệt", "Ý tưởng nghiên cứu do sinh viên khởi xướng gửi đến Thầy/Cô.")
    pending_list = [p for p in proposals if p.get("status") == "Chờ duyệt"]
    if not pending_list:
        st.info("Hiện không có đề xuất mới nào đang chờ duyệt.")
    else:
        for p in pending_list:
            with st.container(border=True):
                col_p1, col_p2 = st.columns([3.5, 1.5])
                with col_p1:
                    st.markdown(f"**{p.get('topicTitle')}**")
                    st.write(f"Sinh viên: **{p.get('studentName')}** ({p.get('studentUsername')}) | Ngày gửi: {p.get('date')}")
                    st.caption(p.get("description") or "Không có mô tả")
                with col_p2:
                    b_ok, b_rej = st.columns(2)
                    with b_ok:
                        if st.button("Duyệt", key=f"dash_app_{p['id']}", icon=":material/check:", type="primary"):
                            api_client.update_proposal_status(p["id"], "Đã duyệt")
                            st.success("Đã phê duyệt đề xuất!")
                            st.rerun()
                    with b_rej:
                        if st.button("Từ chối", key=f"dash_rej_{p['id']}", icon=":material/close:"):
                            api_client.update_proposal_status(p["id"], "Từ chối")
                            st.warning("Đã từ chối đề xuất")
                            st.rerun()


# -------------------------------------------------------------
# SECTION 2: QUẢN LÝ ĐỀ TÀI HƯỚNG DẪN
# -------------------------------------------------------------
def _render_topics(teacher_id, topics):
    page_header(
        "Đề tài hướng dẫn",
        "Quản lý danh sách đề tài và theo dõi sinh viên đăng ký thực hiện.",
        eyebrow="TTTN PORTAL / PHÂN HỆ GIẢNG VIÊN",
        header_label="Không gian Giảng viên",
    )

    if not topics:
        st.info("Thầy/Cô chưa tạo đề tài nào. Vui lòng chuyển sang mục 'Tạo đề tài mới'.")
    else:
        for t in topics:
            with st.container(border=True):
                head_col, action_col = st.columns([3.5, 1])
                with head_col:
                    st.markdown(f"### {t.get('title')}")
                    st.caption(f"Mã đề tài: `{t.get('id')}` | Chuyên ngành: `{t.get('department')}` | Học kỳ: `{t.get('semester')}`")
                    if t.get("description"):
                        st.write(t.get("description"))

                    # Registered students list with status & management
                    students = t.get("students", [])
                    if students:
                        st.markdown("**Danh sách sinh viên đăng ký thực hiện:**")
                        for s in students:
                            st_status = s.get("status") or "pending"
                            with st.container(border=True):
                                col_sinfo, col_sact = st.columns([3, 2.2])
                                with col_sinfo:
                                    st.markdown(f"**{s.get('name')}** (`{s.get('username')}`)")
                                    st.caption(f"Lớp: `{s.get('classId') or 'Chưa rõ'}` | Email: `{s.get('email')}`")
                                Carpentry_status = st_status
                                with col_sact:
                                    if Carpentry_status == "pending":
                                        st.markdown('<span class="badge-amber">⏳ Chờ duyệt</span>', unsafe_allow_html=True)
                                        b1, b2 = st.columns(2)
                                        with b1:
                                            if st.button("Duyệt", key=f"top_app_{t['id']}_{s['id']}", icon=":material/check:", type="primary", use_container_width=True):
                                                ok, res = api_client.approve_topic_student(t["id"], s["id"])
                                                if ok:
                                                    st.success("Đã phê duyệt sinh viên thực hiện đề tài!")
                                                    st.rerun()
                                                else:
                                                    st.error(f"Lỗi: {res}")
                                        with b2:
                                            if st.button("Từ chối", key=f"top_rej_{t['id']}_{s['id']}", icon=":material/close:", use_container_width=True):
                                                ok, res = api_client.remove_topic_student(t["id"], s["id"])
                                                if ok:
                                                    st.warning("Đã từ chối yêu cầu của sinh viên!")
                                                    st.rerun()
                                                else:
                                                    st.error(f"Lỗi: {res}")
                                    else:
                                        st.markdown('<span class="badge-green">✅ Đã duyệt chính thức</span>', unsafe_allow_html=True)
                                        if st.button("Xóa tên khỏi đề tài", key=f"top_del_st_{t['id']}_{s['id']}", icon=":material/person_remove:", type="secondary", use_container_width=True):
                                            ok, res = api_client.remove_topic_student(t["id"], s["id"])
                                            if ok:
                                                st.success(f"Đã xóa tên sinh viên {s.get('name')} khỏi đề tài. Sinh viên này có thể đăng ký đề tài khác!")
                                                st.rerun()
                                            else:
                                                st.error(f"Lỗi: {res}")
                    else:
                        st.caption("Chưa có sinh viên đăng ký.")

                with action_col:
                    st.metric("Sinh viên", f"{t.get('currentStudents')}/{t.get('maxStudents')}")
                    if st.button("Xóa đề tài", key=f"del_top_{t['id']}", icon=":material/delete:"):
                        ok, res = api_client.delete_topic(t["id"])
                        if ok:
                            st.success("Đã xóa đề tài!")
                            st.rerun()
                        else:
                            st.error(f"Lỗi: {res}")


# -------------------------------------------------------------
# SECTION 3: TẠO ĐỀ TÀI MỚI KÈM KIỂM TRA TURNITIN
# -------------------------------------------------------------
def _render_create_topic(teacher_id):
    page_header(
        "Tạo đề tài mới",
        "Khởi tạo đề tài tốt nghiệp / niên luận mới kèm kiểm tra tính mới Turnitin trong cơ sở dữ liệu.",
        eyebrow="TTTN PORTAL / PHÂN HỆ GIẢNG VIÊN",
        header_label="Không gian Giảng viên",
    )

    majors = api_client.get_majors()
    semesters = api_client.get_semesters()
    
    maj_names = [m["name"] for m in majors] if majors else ["Khoa học máy tính", "Công nghệ thông tin"]
    sem_names = [s["name"] for s in semesters] if semesters else ["Học kỳ 1: 2025 - 2026", "Học kỳ 2: 2025 - 2026"]

    with st.form("create_topic_form"):
        t_title = st.text_input("Tên đề tài:", placeholder="Ví dụ: Xây dựng hệ thống RAG hỗ trợ tra cứu văn bản pháp luật...")
        t_desc = st.text_area("Mục tiêu và mô tả chi tiết đề tài:", placeholder="Mô tả các yêu cầu kỹ thuật, chức năng...")
        
        c_dept, c_sem, c_max = st.columns(3)
        with c_dept:
            t_dept = st.selectbox("Chuyên ngành / Bộ môn:", maj_names)
        with c_sem:
            t_sem = st.selectbox("Học kỳ áp dụng:", sem_names)
        with c_max:
            t_max = st.number_input("Số lượng sinh viên tối đa:", min_value=1, max_value=5, value=2)

        t_type = st.selectbox("Loại đề tài:", ["Luận văn tốt nghiệp", "Niên luận", "Khóa luận tốt nghiệp"])

        # Check similarity button
        check_clicked = st.form_submit_button("Kiểm tra trùng lặp Turnitin trước khi tạo", icon=":material/search:")
        submit_create = st.form_submit_button("Xác nhận Tạo đề tài", icon=":material/add:", type="primary")

        if check_clicked:
            if not t_title:
                st.warning("Vui lòng nhập tên đề tài để kiểm tra.")
            else:
                with st.spinner("Đang quét nội dung với toàn bộ cơ sở dữ liệu đề tài..."):
                    sim_res = api_client.check_turnitin(title=t_title, description=t_desc)
                    score = sim_res.get("similarityScore", 0.0)
                    if score > 40.0:
                        st.error(f"Phát hiện tỷ lệ trùng lặp cao: {score}%! Khuyến nghị điều chỉnh lại mục tiêu nghiên cứu.")
                    elif score > 20.0:
                        st.warning(f"Tỷ lệ trùng lặp mức độ vừa: {score}%.")
                    else:
                        st.success(f"Đề tài đạt chuẩn tính mới! Tỷ lệ tương đồng chỉ {score}%.")
                    
                    if sim_res.get("highestMatch"):
                        st.info(f"Đề tài tương đồng nhất trong CSDL: **{sim_res['highestMatch'].get('title')}** ({sim_res['highestMatch'].get('score')}%)")

        if submit_create:
            if not t_title:
                st.error("Tên đề tài không được để trống!")
            else:
                with st.spinner("Đang lưu đề tài mới..."):
                    ok, res = api_client.create_topic({
                        "title": t_title,
                        "description": t_desc,
                        "teacherId": teacher_id,
                        "department": t_dept,
                        "semester": t_sem,
                        "maxStudents": int(t_max),
                        "type": t_type,
                        "status": "approved"
                    })
                    if ok:
                        st.success("Tạo đề tài thành công!")
                        st.rerun()
                    else:
                        st.error(f"Lỗi: {res}")


# -------------------------------------------------------------
# SECTION 4: DUYỆT ĐỀ XUẤT
# -------------------------------------------------------------
def _render_proposals(proposals):
    page_header(
        "Duyệt đề xuất",
        "Tiếp nhận và phê duyệt ý tưởng đề tài nghiên cứu do sinh viên gửi tới Thầy/Cô.",
        eyebrow="TTTN PORTAL / PHÂN HỆ GIẢNG VIÊN",
        header_label="Không gian Giảng viên",
    )

    if not proposals:
        st.info("Chưa có đề xuất nào được gửi tới Thầy/Cô.")
    else:
        for p in proposals:
            with st.container(border=True):
                col_p1, col_p2 = st.columns([3, 1.5])
                with col_p1:
                    st.markdown(f"#### {p.get('topicTitle')}")
                    st.write(f"Sinh viên: **{p.get('studentName')}** ({p.get('studentUsername')}) | Loại: `{p.get('type')}`")
                    st.caption(f"Ngày gửi: {p.get('date')}")
                    if p.get("description"):
                        st.write(p.get("description"))
                with col_p2:
                    p_stat = p.get("status")
                    if p_stat == "Đã duyệt":
                        st.markdown('<span class="badge-green">Đã phê duyệt</span>', unsafe_allow_html=True)
                    elif p_stat == "Từ chối":
                        st.markdown('<span class="badge-red">Đã từ chối</span>', unsafe_allow_html=True)
                    else:
                        st.markdown('<span class="badge-amber">Chờ duyệt</span>', unsafe_allow_html=True)
                        b_yes, b_no = st.columns(2)
                        with b_yes:
                            if st.button("Duyệt", key=f"app_btn_{p['id']}", icon=":material/check:", type="primary"):
                                api_client.update_proposal_status(p["id"], "Đã duyệt")
                                st.success("Đã duyệt đề xuất thành đề tài chính thức!")
                                st.rerun()
                        with b_no:
                            if st.button("Từ chối", key=f"rej_btn_{p['id']}", icon=":material/close:"):
                                api_client.update_proposal_status(p["id"], "Từ chối")
                                st.warning("Đã từ chối đề xuất")
                                st.rerun()


# -------------------------------------------------------------
# SECTION 5: ĐÁNH GIÁ & TÓM TẮT BÁO CÁO (KÈM AI)
# -------------------------------------------------------------
def _render_reports(reports, user: dict = None):
    if user is None:
        user = st.session_state.get("user") or {}
    apply_report_review_styles()
    page_header(
        "Đánh giá & Tóm tắt báo cáo",
        "Thẩm định báo cáo tiến độ đồ án, xem tóm tắt thông minh AI 5 mục và nhập điểm đánh giá theo từng sinh viên.",
        eyebrow="TTTN PORTAL / PHÂN HỆ GIẢNG VIÊN",
        header_label="Không gian Giảng viên",
    )

    if not reports:
        empty_state(
            "Chưa có báo cáo nào được nộp",
            "Hiện tại chưa có sinh viên nào nộp báo cáo đồ án cho các đề tài do Thầy/Cô hướng dẫn."
        )
        return

    # ── 1. KPI strip ──────────────────────────────────────────────────────────
    total_reps = len(reports)
    graded_reps = sum(1 for r in reports if r.get("grade") is not None)
    pending_reps = total_reps - graded_reps
    completion_rate = f"{round((graded_reps / total_reps) * 100)}%" if total_reps > 0 else "0%"

    with st.container(key="rep_kpi_row"):
        kc1, kc2, kc3, kc4 = st.columns(4)
        with kc1:
            st.metric("Tổng bài nộp", total_reps)
        with kc2:
            st.metric("Chờ đánh giá", pending_reps)
        with kc3:
            st.metric("Đã chấm điểm", graded_reps)
        with kc4:
            st.metric("Tỷ lệ hoàn thành", completion_rate)

    # ── 2. Bộ lọc + chọn báo cáo (một khu vực thống nhất) ────────────────────
    all_semesters = sorted(list({r.get("semester") or "Chưa phân kỳ" for r in reports}))
    all_types     = sorted(list({r.get("topicType") or "Khóa luận tốt nghiệp" for r in reports}))

    with st.container(key="rep_selector_panel"):
        # ── 2a. Bộ lọc (3 trường + sắp xếp) ───────────────────────────────
        with st.container(key="rep_filter_row"):
            st.markdown('<p class="rsp-label">Bộ lọc</p>', unsafe_allow_html=True)
            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                filter_sem = st.selectbox(
                    "Học kỳ",
                    options=["Tất cả học kỳ"] + all_semesters,
                    index=0,
                    key="teacher_rep_filter_sem",
                )
            with fc2:
                filter_type = st.selectbox(
                    "Phân loại đồ án",
                    options=["Tất cả phân loại"] + all_types,
                    index=0,
                    key="teacher_rep_filter_type",
                )
            with fc3:
                filter_status = st.selectbox(
                    "Tình trạng chấm",
                    options=["Tất cả tình trạng", "Chờ đánh giá", "Đã chấm điểm"],
                    index=0,
                    key="teacher_rep_filter_status",
                )

            fs1, fs2 = st.columns([3, 3])
            with fs1:
                order_mode = st.selectbox(
                    "Thứ tự bài nộp",
                    options=["Mới nhất trước", "Cũ nhất trước"],
                    index=0,
                    key="teacher_rep_order_mode",
                )
            with fs2:
                pass

        # ── 3. Áp dụng bộ lọc cơ sở ───────────────────────────────────────
        base_list = list(reports)
        if filter_sem != "Tất cả học kỳ":
            base_list = [r for r in base_list if (r.get("semester") or "Chưa phân kỳ") == filter_sem]
        if filter_type != "Tất cả phân loại":
            base_list = [r for r in base_list if (r.get("topicType") or "Khóa luận tốt nghiệp") == filter_type]
        if filter_status == "Chờ đánh giá":
            base_list = [r for r in base_list if r.get("grade") is None]
        elif filter_status == "Đã chấm điểm":
            base_list = [r for r in base_list if r.get("grade") is not None]

        if not base_list:
            st.info("Không có báo cáo nào phù hợp với điều kiện lọc học kỳ/tình trạng.")
            return

        # ── 2b. Bộ chọn phân cấp: Đề tài → Sinh viên → Báo cáo (Dòng 2) ──
        st.markdown('<div class="rsp-divider"></div>', unsafe_allow_html=True)
        st.markdown('<p class="rsp-label">Chọn theo phân cấp: Đề tài → Sinh viên → Bài báo cáo</p>', unsafe_allow_html=True)

        # 1. Danh sách Đề tài
        topic_map = {}
        for r in base_list:
            tid = str(r.get("topicId") or r.get("topic_id") or "other")
            title = r.get("topicTitle") or r.get("topic_title") or "Đề tài chưa đặt tên"
            if tid not in topic_map:
                topic_map[tid] = {"title": title, "count": 0}
            topic_map[tid]["count"] += 1

        topic_options = ["Tất cả đề tài"] + list(topic_map.keys())
        def _topic_label(tid):
            if tid == "Tất cả đề tài":
                return f"Tất cả đề tài ({len(base_list)} bài nộp)"
            info = topic_map.get(tid, {})
            return f"[{tid}] {info.get('title', '')} ({info.get('count', 0)} bài)"

        col_top, col_stu = st.columns([1.2, 1])
        with col_top:
            selected_topic_opt = st.selectbox(
                "1. Chọn Đề tài",
                options=topic_options,
                format_func=_topic_label,
                key="teacher_cascade_topic",
            )

        # Lọc theo Đề tài
        if selected_topic_opt == "Tất cả đề tài":
            topic_filtered_list = base_list
        else:
            topic_filtered_list = [r for r in base_list if str(r.get("topicId") or r.get("topic_id")) == selected_topic_opt]

        # 2. Danh sách Sinh viên trong đề tài
        student_map = {}
        for r in topic_filtered_list:
            sid = str(r.get("studentId") or r.get("student_id") or "unknown")
            sname = r.get("studentName") or r.get("student_name") or "Sinh viên"
            if sid not in student_map:
                student_map[sid] = {"name": sname, "count": 0}
            student_map[sid]["count"] += 1

        student_options = ["Tất cả sinh viên"] + list(student_map.keys())
        def _student_label(sid):
            if sid == "Tất cả sinh viên":
                return f"Tất cả sinh viên ({len(student_map)} bạn)"
            sinfo = student_map.get(sid, {})
            return f"{sinfo.get('name')} ({sid}) — {sinfo.get('count')} bài nộp"

        with col_stu:
            selected_student_opt = st.selectbox(
                "2. Chọn Sinh viên",
                options=student_options,
                format_func=_student_label,
                key="teacher_cascade_student",
            )

        # Lọc theo Sinh viên
        if selected_student_opt == "Tất cả sinh viên":
            active_list = topic_filtered_list
        else:
            active_list = [r for r in topic_filtered_list if str(r.get("studentId") or r.get("student_id")) == selected_student_opt]

        # Sắp xếp danh sách bài nộp theo trạng thái được chọn (Mới nhất / Cũ nhất)
        is_reverse = (order_mode == "Mới nhất trước")
        active_list.sort(key=lambda r: str(r.get("createdAt") or r.get("created_at") or r.get("id")), reverse=is_reverse)

        if not active_list:
            st.info("Không tìm thấy báo cáo nào của sinh viên này.")
            return

        # ── 4. Session state cho bài được chọn ──────────────────────────────
        saved_scroll = st.session_state.pop("_scroll_to_report", None)
        if saved_scroll and saved_scroll.startswith("rep_card_"):
            try:
                st.session_state["_selected_report_id"] = int(saved_scroll.replace("rep_card_", ""))
            except (ValueError, TypeError):
                pass

        current_selected_id = st.session_state.get("_selected_report_id")
        active_ids = [r["id"] for r in active_list]

        if current_selected_id not in active_ids:
            current_selected_id = active_ids[0]
            st.session_state["_selected_report_id"] = current_selected_id

        report_dict  = {r["id"]: r for r in active_list}
        current_index = active_ids.index(current_selected_id)

        def _format_report_option(rid):
            item = report_dict.get(rid)
            if not item:
                return f"#{rid}"

            g_val = item.get("grade")
            stat_label = f"Đã chấm {g_val}đ" if g_val is not None else "Chờ chấm"

            f_name = item.get("fileName") or item.get("file_name") or "Báo cáo"
            f_lower = f_name.lower()
            if f_lower.endswith(".pdf"):
                file_type_label = "PDF"
            elif f_lower.endswith((".docx", ".doc")):
                file_type_label = "Word"
            else:
                file_type_label = "ODT"

            # Hiển thị đầy đủ: HH:MM DD/MM/YYYY
            raw_time = str(item.get("createdAt") or item.get("created_at") or "")
            time_display = ""
            if len(raw_time) >= 16:
                parts = raw_time.replace("T", " ").split(" ")
                date_part = parts[0]
                time_part = parts[1][:5]
                d_tokens = date_part.split("-")
                if len(d_tokens) == 3:
                    time_display = f"{time_part}  {d_tokens[2]}/{d_tokens[1]}/{d_tokens[0]}"
                else:
                    time_display = f"{time_part} {date_part}"
            elif raw_time:
                time_display = raw_time[:10]

            st_name = item.get("studentName") or item.get("student_name") or "Sinh viên"
            st_id   = item.get("studentId")   or item.get("student_id")   or ""

            # Rank trong active_list (theo thứ tự hiện tại — đã sort)
            try:
                rank = active_ids.index(rid) + 1
            except ValueError:
                rank = "?"

            if selected_student_opt != "Tất cả sinh viên":
                # Đã chọn 1 SV → hiển thị gọn, ưu tiên: STT · Loại file: tên file · giờ · trạng thái
                return f"Bài {rank}  [{stat_label}]  {file_type_label}: {f_name}  —  {time_display}"
            else:
                return f"Bài {rank}  [{stat_label}]  {st_name} ({st_id})  —  {file_type_label}: {f_name}  —  {time_display}"

        # ── 2c. Chọn bài báo cáo cụ thể (Dòng 3) ───────────────────────────
        st.markdown('<div class="rsp-divider"></div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="rsp-nav-header">'
            f'<span class="rsp-nav-label">3. Chọn Bài báo cáo cần thẩm định</span>'
            f'<span class="rsp-nav-badge">Bài {current_index + 1} / {len(active_ids)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
        with st.container(key="rep_nav_row"):
            nc1, nc2, nc3 = st.columns([7.2, 1.4, 1.4])
            with nc1:
                selected_rid = st.selectbox(
                    "Chọn báo cáo cụ thể",
                    options=active_ids,
                    index=current_index,
                    format_func=_format_report_option,
                    key="teacher_selected_report_selectbox",
                    label_visibility="collapsed",
                )
                if selected_rid != current_selected_id:
                    st.session_state["_selected_report_id"] = selected_rid
                    current_selected_id = selected_rid
            with nc2:
                if st.button(
                    "◀ Bài trước",
                    key="rep_btn_prev",
                    use_container_width=True,
                    disabled=(current_index == 0),
                ):
                    st.session_state["_selected_report_id"] = active_ids[current_index - 1]
                    st.rerun()
            with nc3:
                if st.button(
                    "Bài sau ▶",
                    key="rep_btn_next",
                    use_container_width=True,
                    disabled=(current_index == len(active_ids) - 1),
                ):
                    st.session_state["_selected_report_id"] = active_ids[current_index + 1]
                    st.rerun()

    # ── 4b. Khu vực Giảng viên tự upload file để AI tóm tắt ─────────────────
    with st.container(key="rep_teacher_upload"):
        with st.expander(
            "📂 Tải file lên để AI phân tích & tóm tắt (DOCX / PDF / ODT)",
            expanded=st.session_state.get("_teacher_upload_expanded", False),
            icon=":material/upload_file:",
        ):
            st.markdown(
                '<p class="rtu-desc">'
                "Thầy/Cô có thể tải lên bất kỳ báo cáo nào (không nhất thiết từ sinh viên đã đăng ký) "
                "để AI đọc, trích xuất và sinh bản tóm tắt 5 mục. "
                "Tệp sẽ được lưu riêng và không ảnh hưởng đến danh sách bài nộp của sinh viên."
                "</p>",
                unsafe_allow_html=True,
            )

            u_col1, u_col2 = st.columns([3, 1.6])
            with u_col1:
                uploaded_file = st.file_uploader(
                    "Chọn tệp báo cáo",
                    type=["docx", "doc", "pdf", "odt"],
                    key="teacher_self_upload_file",
                    label_visibility="collapsed",
                    help="Hỗ trợ: Word (.docx, .doc), PDF (.pdf), OpenDocument (.odt) — tối đa 50 MB",
                )
            with u_col2:
                note_input = st.text_input(
                    "Ghi chú (tuỳ chọn)",
                    placeholder="VD: Báo cáo giữa kỳ nhóm 3...",
                    key="teacher_self_upload_note",
                    label_visibility="visible",
                )

            btn_col, status_col = st.columns([1, 3])
            with btn_col:
                do_upload = st.button(
                    "Phân tích ngay",
                    key="teacher_self_upload_btn",
                    icon=":material/auto_awesome:",
                    type="primary",
                    use_container_width=True,
                    disabled=(uploaded_file is None),
                )
            with status_col:
                if uploaded_file is None:
                    st.markdown(
                        '<p class="rtu-hint">← Chọn tệp để bật nút phân tích</p>',
                        unsafe_allow_html=True,
                    )

            if do_upload and uploaded_file is not None:
                import base64
                raw_bytes = uploaded_file.read()
                b64_content = base64.b64encode(raw_bytes).decode("utf-8")

                # Xác định MIME type từ tên file
                f_lower = uploaded_file.name.lower()
                if f_lower.endswith(".pdf"):
                    mime = "application/pdf"
                elif f_lower.endswith(".odt"):
                    mime = "application/vnd.oasis.opendocument.text"
                else:
                    mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

                with st.spinner(
                    f"AI đang đọc và phân tích **{uploaded_file.name}** — "
                    "quá trình này mất khoảng 30–90 giây tuỳ độ dài tài liệu..."
                ):
                    ok, result = api_client.teacher_upload_for_summary(
                        teacher_id=str(user.get("id", "")),
                        file_name=uploaded_file.name,
                        file_type=mime,
                        file_content_base64=b64_content,
                        note=note_input or "",
                        sync=True,   # chờ AI trả kết quả ngay trong session này
                    )

                if ok:
                    summary_text = result.get("summary", "").strip()
                    report_id    = result.get("reportId")
                    st.session_state["_teacher_upload_expanded"] = True
                    st.session_state[f"_teacher_upload_result_{report_id}"] = {
                        "file_name": uploaded_file.name,
                        "summary": summary_text,
                        "report_id": report_id,
                    }
                    st.rerun()
                else:
                    st.error(f"Lỗi khi tải lên: {result}")

            # Hiển thị kết quả tóm tắt nếu vừa upload xong
            upload_result_key = next(
                (k for k in st.session_state if k.startswith("_teacher_upload_result_")),
                None,
            )
            if upload_result_key:
                res_data = st.session_state[upload_result_key]
                st.success(f"Đã phân tích xong: **{res_data['file_name']}**")
                if res_data.get("summary"):
                    render_ai_summary_card(
                        raw_summary=res_data["summary"],
                        file_name=res_data["file_name"],
                        report_id=res_data.get("report_id"),
                    )
                else:
                    st.info(
                        "AI chưa sinh được tóm tắt cho tệp này (có thể tệp trống hoặc bị mã hoá). "
                        "Thử tệp khác hoặc dùng file Word chứa văn bản thực."
                    )
                if st.button(
                    "Xoá kết quả",
                    key="clear_teacher_upload_result",
                    icon=":material/close:",
                ):
                    st.session_state.pop(upload_result_key, None)
                    st.session_state["_teacher_upload_expanded"] = False
                    st.rerun()

    # ── 5. Chi tiết báo cáo ───────────────────────────────────────────────────
    rep = report_dict[current_selected_id]

    with st.container(key="rep_detail_card", border=True):
        st.markdown(f'<div id="rep_card_{rep["id"]}"></div>', unsafe_allow_html=True)

        # Flash message
        if f"_rep_msg_{rep['id']}" in st.session_state:
            m_type, m_text = st.session_state.pop(f"_rep_msg_{rep['id']}")
            if m_type == "success":
                st.success(m_text)
            elif m_type == "info":
                st.info(m_text)
            else:
                st.error(m_text)

        # ── 5a. Header báo cáo ────────────────────────────────────────────────
        rep_type = rep.get("topicType") or "Khóa luận tốt nghiệp"
        rep_sem  = rep.get("semester")  or "Chưa phân kỳ"
        if rep.get("grade") is not None:
            badge_status = f'<span class="badge-green">Đã chấm: {rep.get("grade")}/10</span>'
        else:
            badge_status = '<span class="badge-amber">Chờ đánh giá</span>'

        info_col, actions_col = st.columns([4, 1.15])
        with info_col:
            st.markdown(
                f'<div class="rd-header">'
                # chips
                f'<div class="rd-chips">'
                f'<span class="badge-blue">{html.escape(rep_type)}</span>'
                f'<span class="badge-slate">{html.escape(rep_sem)}</span>'
                f'{badge_status}'
                f'</div>'
                # title
                f'<h3 class="rd-title">{html.escape(rep.get("topicTitle") or "Đề tài đồ án")}</h3>'
                # meta row
                f'<div class="rd-meta">'
                f'<span><strong>{html.escape(rep.get("studentName") or "")}</strong>'
                f'&ensp;·&ensp;MSSV&nbsp;<code>{html.escape(str(rep.get("studentId") or ""))}</code>'
                f'</span>'
                f'<span class="rd-meta-sep">|</span>'
                f'<span class="rd-meta-file">{html.escape(rep.get("fileName") or "Báo cáo")}</span>'
                f'<span class="rd-meta-sep">|</span>'
                f'<span>Nộp&nbsp;{html.escape(str(rep.get("createdAt") or ""))}</span>'
                f'</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        with actions_col:
            # determine file type for download
            raw_name_l = str(rep.get("fileName", "")).lower()
            if raw_name_l.endswith(".docx") or raw_name_l.endswith(".doc"):
                file_ext = "docx"
                mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            elif raw_name_l.endswith(".odt"):
                file_ext = "odt"
                mime_type = "application/vnd.oasis.opendocument.text"
            else:
                file_ext = "pdf"
                mime_type = "application/pdf"

            raw_bytes = api_client.download_report_bytes(rep["id"])
            if raw_bytes:
                st.download_button(
                    label=f"Tải tệp gốc ({file_ext.upper()})",
                    data=raw_bytes,
                    file_name=rep.get("fileName") or f"report_{rep['id']}.{file_ext}",
                    mime=mime_type,
                    icon=":material/download:",
                    key=f"dl_rep_{rep['id']}",
                    use_container_width=True,
                )
            if st.button(
                "Tạo lại tóm tắt",
                key=f"resum_{rep['id']}",
                icon=":material/refresh:",
                use_container_width=True,
            ):
                with st.spinner("Đang phân tích và trình bày lại nội dung báo cáo..."):
                    ok, s_res = api_client.summarize_report(rep["id"])
                    if ok:
                        st.session_state["_pending_teacher_tab"] = "Đánh giá & Tóm tắt báo cáo"
                        st.session_state["_selected_report_id"] = rep["id"]
                        st.session_state[f"_rep_msg_{rep['id']}"] = ("success", "Đã cập nhật bản tóm tắt mới!")
                        st.rerun()
                    else:
                        st.error(f"Lỗi phân tích: {s_res}")

        # ── 5b. AI Summary ────────────────────────────────────────────────────
        summary_content = (rep.get("summary") or "").strip()
        if summary_content:
            render_ai_summary_card(
                raw_summary=summary_content,
                file_name=rep.get("fileName") or "Báo cáo đồ án",
                report_id=rep.get("id"),
            )
        else:
            no_sum_col, refresh_col = st.columns([5, 1])
            with no_sum_col:
                st.info(
                    "Hệ thống đang phân tích và sinh tóm tắt báo cáo. "
                    "Thầy/Cô có thể nhấn **Làm mới** hoặc **Tạo lại tóm tắt** để xem kết quả."
                )
            with refresh_col:
                if st.button("Làm mới", icon=":material/sync:", key=f"ref_bg_sum_{rep['id']}", use_container_width=True):
                    st.session_state["_pending_teacher_tab"] = "Đánh giá & Tóm tắt báo cáo"
                    st.session_state["_selected_report_id"] = rep["id"]
                    st.session_state[f"_rep_msg_{rep['id']}"] = ("info", "Đã làm mới dữ liệu báo cáo!")
                    st.rerun()

        # ── 5c. Toàn văn trích xuất (optional) ───────────────────────────────
        extracted = rep.get("extracted_text") or ""
        if extracted:
            with st.expander("Xem toàn văn trích xuất từ file (.docx / PDF)", icon=":material/description:"):
                st.text_area(
                    "Nội dung trích xuất chi tiết:",
                    value=extracted,
                    height=200,
                    key=f"raw_txt_{rep['id']}",
                    disabled=True,
                )

        st.divider()

        # ── 5d. Chấm điểm & nhận xét ─────────────────────────────────────────
        section_header("Chấm điểm báo cáo", "Nhập điểm số và nhận xét phản hồi cho sinh viên.")
        gc1, gc2, gc3 = st.columns([1.1, 3, 1.1])
        with gc1:
            current_grade = rep.get("grade")
            grade_input = st.number_input(
                "Điểm (thang 10):",
                min_value=0.0, max_value=10.0, step=0.25,
                value=float(current_grade) if current_grade is not None else 8.0,
                key=f"gr_{rep['id']}",
            )
        with gc2:
            comment_input = st.text_input(
                "Nhận xét:",
                value=rep.get("comments") or "",
                placeholder="Ghi nhận xét về mục tiêu, tiến độ, công nghệ...",
                key=f"cm_{rep['id']}",
            )
        with gc3:
            st.markdown('<div class="rd-save-push"></div>', unsafe_allow_html=True)
            if st.button(
                "Lưu đánh giá",
                key=f"save_rep_{rep['id']}",
                icon=":material/save:",
                type="primary",
                use_container_width=True,
            ):
                ok, res = api_client.patch_report(rep["id"], grade=grade_input, comments=comment_input)
                if ok:
                    st.session_state["_pending_teacher_tab"] = "Đánh giá & Tóm tắt báo cáo"
                    st.session_state["_selected_report_id"] = rep["id"]
                    st.session_state[f"_rep_msg_{rep['id']}"] = (
                        "success",
                        f"Đã lưu đánh giá (Điểm: {grade_input}/10) cho sinh viên {rep.get('studentName')} thành công!",
                    )
                    st.rerun()
                else:
                    st.error(f"Lỗi: {res}")


# -------------------------------------------------------------
# SECTION 6: XUẤT EXCEL
# -------------------------------------------------------------
def _render_export_excel(teacher_id, user):
    page_header(
        "Xuất Excel",
        "Kết xuất danh sách sinh viên và bảng điểm báo cáo chuẩn định dạng của Khoa/Bộ môn.",
        eyebrow="TTTN PORTAL / PHÂN HỆ GIẢNG VIÊN",
        header_label="Không gian Giảng viên",
    )

    semesters = api_client.get_semesters()
    sem_options = ["Tất cả học kỳ"] + [s["name"] for s in semesters] if semesters else ["Tất cả học kỳ"]

    with st.container(border=True):
        st.write("Bảng điểm Excel được định dạng chuẩn học vụ (Mã đề tài, Tên đề tài, Phân loại đồ án, Sinh viên, Giảng viên, Học kỳ, Điểm và Nhận xét).")
        c_sem, _ = st.columns([2, 2])
        with c_sem:
            chosen_sem = st.selectbox("Chọn học kỳ cần xuất bảng điểm:", sem_options, key="export_excel_sem_select")
        
        target_sem = None if chosen_sem == "Tất cả học kỳ" else chosen_sem
        excel_data = api_client.export_reports_excel_bytes(teacher_id=teacher_id, semester=target_sem)
        if excel_data:
            sem_tag = f"_{chosen_sem.replace(' ', '_').replace(':', '')}" if target_sem else ""
            st.download_button(
                label="Tải xuống Bảng điểm Excel (.xlsx)",
                data=excel_data,
                file_name=f"BangDiem_GV_{user.get('username')}{sem_tag}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                icon=":material/download:",
                type="primary"
            )
        else:
            st.warning("Hiện tại chưa có dữ liệu báo cáo phù hợp để xuất Excel.")


# -------------------------------------------------------------
# SECTION 7: TRỢ LÝ AI (RAG) - PHÂN HỆ GIẢNG VIÊN
# -------------------------------------------------------------
def _render_teacher_rag_assistant(user, topics, reports):
    render_academic_chat_workspace(user, role="teacher")

