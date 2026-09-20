import streamlit as st
from frontend import api_client

def render_teacher_view(user: dict):
    teacher_id = user["id"]
    teacher_name = user.get("name", "Giảng viên")

    st.markdown(f"""
        <div class="app-header">
            <div>
                <h1>Cổng thông tin Giảng viên</h1>
                <p>Thầy/Cô: <b>{teacher_name}</b> | Học hàm/học vị: {user.get('academicRank') or 'ThS'} | Bộ môn: {user.get('department') or 'Công nghệ thông tin'}</p>
            </div>
            <div>
                <span class="badge-green" style="font-size: 0.85rem; padding: 0.4rem 1rem;">Giảng viên</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Bảng điều khiển",
        "Đề tài hướng dẫn",
        "Tạo đề tài mới",
        "Duyệt đề xuất",
        "Đánh giá & Tóm tắt báo cáo",
        "Xuất Excel"
    ])

    topics = api_client.get_topics(teacher_id=teacher_id)
    reports = api_client.get_reports(teacher_id=teacher_id)
    proposals = api_client.get_proposals(teacher_id=teacher_id)

    # -------------------------------------------------------------
    # TAB 1: BẢNG ĐIỀU KHIỂN
    # -------------------------------------------------------------
    with tab1:
        st.subheader("Tổng quan hoạt động hướng dẫn")
        
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Tổng số đề tài", len(topics))
        with c2:
            total_students = sum(t.get("currentStudents", 0) for t in topics)
            st.metric("Sinh viên đang hướng dẫn", total_students)
        with c3:
            st.metric("Báo cáo đã nộp", len(reports))
        with c4:
            pending_proposals = len([p for p in proposals if p.get("status") == "Chờ duyệt"])
            st.metric("Đề xuất chờ duyệt", pending_proposals)

        st.markdown("---")
        st.markdown("### Đề xuất đề tài mới cần duyệt")
        pending_list = [p for p in proposals if p.get("status") == "Chờ duyệt"]
        if not pending_list:
            st.info("Hiện không có đề xuất nào đang chờ duyệt.")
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
    # TAB 2: QUẢN LÝ ĐỀ TÀI HƯỚNG DẪN
    # -------------------------------------------------------------
    with tab2:
        st.subheader("Danh sách đề tài của Giảng viên")
        if not topics:
            st.info("Thầy/Cô chưa tạo đề tài nào. Vui lòng chuyển sang tab 'Tạo đề tài mới'.")
        else:
            for t in topics:
                with st.container(border=True):
                    head_col, action_col = st.columns([3.5, 1])
                    with head_col:
                        st.markdown(f"### {t.get('title')}")
                        st.caption(f"Mã đề tài: `{t.get('id')}` | Chuyên ngành: `{t.get('department')}` | Học kỳ: `{t.get('semester')}`")
                        if t.get("description"):
                            st.write(t.get("description"))

                        # Registered students list
                        students = t.get("students", [])
                        if students:
                            st.markdown("**Sinh viên đăng ký thực hiện:**")
                            for s in students:
                                st.markdown(f"- **{s.get('name')}** ({s.get('username')}) - Lớp: `{s.get('classId') or 'Chưa rõ'}` - Email: `{s.get('email')}`")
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
    # TAB 3: TẠO ĐỀ TÀI MỚI KÈM KIỂM TRA TURNITIN
    # -------------------------------------------------------------
    with tab3:
        st.subheader("Tạo đề tài tốt nghiệp / niên luận mới")
        st.caption("Hệ thống tích hợp thuật toán quét trùng lặp Turnitin giúp đảm bảo tính mới của đề tài nghiên cứu.")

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
    # TAB 4: DUYỆT ĐỀ XUẤT
    # -------------------------------------------------------------
    with tab4:
        st.subheader("Quản lý danh sách đề xuất đề tài từ sinh viên")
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
    # TAB 5: CHẤM ĐIỂM & ĐÁNH GIÁ BÁO CÁO (KÈM TÓM TẮT AI GỌN GÀNG)
    # -------------------------------------------------------------
    with tab5:
        st.subheader("Đánh giá báo cáo đồ án & Tóm tắt thông minh AI")
        st.caption("Bản tóm tắt do AI phân tích và trình bày gọn gàng (10-15 dòng) chỉ hiển thị riêng cho Giảng viên hướng dẫn nhận báo cáo phục vụ thẩm định và chấm điểm.")

        if not reports:
            st.info("Hiện chưa có sinh viên nào nộp báo cáo.")
        else:
            for rep in reports:
                with st.container(border=True):
                    header_col, action_btn_col = st.columns([3, 1.5])
                    with header_col:
                        st.markdown(f"### {rep.get('fileName') or 'Báo cáo đồ án'}")
                        st.markdown(f"**Đề tài**: {rep.get('topicTitle')}")
                        st.caption(f"Sinh viên nộp: **{rep.get('studentName')}** (MSSV: {rep.get('studentId')}) | Thời gian nộp: {rep.get('createdAt')}")
                    
                    with action_btn_col:
                        # Download button for original Word/PDF/ODT document
                        raw_bytes = api_client.download_report_bytes(rep["id"])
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
                        
                        if raw_bytes:
                            st.download_button(
                                label=f"Tải / Mở file gốc ({file_ext.upper()})",
                                data=raw_bytes,
                                file_name=rep.get("fileName") or f"report_{rep['id']}.{file_ext}",
                                mime=mime_type,
                                icon=":material/download:",
                                key=f"dl_rep_{rep['id']}",
                                use_container_width=True
                            )
                        
                        # Re-summarize button
                        if st.button("Tạo lại tóm tắt AI", key=f"resum_{rep['id']}", icon=":material/auto_awesome:", use_container_width=True):
                            with st.spinner("Đang sử dụng mô hình AI phân tích và trình bày lại nội dung báo cáo..."):
                                ok, s_res = api_client.summarize_report(rep["id"])
                                if ok:
                                    st.success("Đã cập nhật bản tóm tắt AI mới!")
                                    st.rerun()
                                else:
                                    st.error(f"Lỗi phân tích: {s_res}")

                    # --- PROMINENT AI EXECUTIVE SUMMARY (TEACHER ONLY) ---
                    summary_content = rep.get("summary")
                    if summary_content:
                        st.markdown(f"""
                            <div class="ai-summary-box">
                                <div class="ai-summary-header">
                                    <span class="ai-summary-title">Bản tóm tắt báo cáo đồ án (Bảo mật - Dành riêng cho Giảng viên)</span>
                                    <span class="ai-summary-badge">Bảo mật GV - Tóm tắt AI</span>
                                </div>
                                <div class="ai-summary-body">{summary_content}</div>
                            </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.warning("Báo cáo này chưa có bản tóm tắt AI. Thầy/Cô có thể bấm nút 'Tạo lại tóm tắt AI' ở trên để tiến hành phân tích.")

                    # Expander for full extracted text
                    extracted = rep.get("extracted_text") or ""
                    if extracted:
                        with st.expander("Xem toàn văn trích xuất từ file Word (.docx / PDF)", icon=":material/description:"):
                            st.text_area(
                                "Nội dung trích xuất chi tiết:",
                                value=extracted,
                                height=200,
                                key=f"raw_txt_{rep['id']}",
                                disabled=True
                            )

                    st.markdown("---")
                    # Grading & Feedback controls
                    col_g1, col_g2, col_g3 = st.columns([1, 2.5, 1])
                    with col_g1:
                        current_grade = rep.get("grade")
                        grade_input = st.number_input(
                            "Điểm đánh giá (thang 10):",
                            min_value=0.0,
                            max_value=10.0,
                            step=0.25,
                            value=float(current_grade) if current_grade is not None else 8.0,
                            key=f"gr_{rep['id']}"
                        )
                    with col_g2:
                        comment_input = st.text_input(
                            "Nhận xét của Giảng viên hướng dẫn:",
                            value=rep.get("comments") or "",
                            placeholder="Ghi nhận xét về mục tiêu, tiến độ, công nghệ...",
                            key=f"cm_{rep['id']}"
                        )
                    with col_g3:
                        st.write("<br>", unsafe_allow_html=True)
                        if st.button("Lưu đánh giá", key=f"save_rep_{rep['id']}", icon=":material/save:", type="primary", use_container_width=True):
                            ok, res = api_client.patch_report(rep["id"], grade=grade_input, comments=comment_input)
                            if ok:
                                st.success("Đã lưu điểm và nhận xét thành công!")
                                st.rerun()
                            else:
                                st.error(f"Lỗi: {res}")

    # -------------------------------------------------------------
    # TAB 6: XUẤT EXCEL
    # -------------------------------------------------------------
    with tab6:
        st.subheader("Xuất bảng điểm báo cáo ra file Excel (.xlsx)")
        st.caption("File Excel được tạo bằng openpyxl và pandas với cấu trúc cột chuẩn báo cáo của Khoa/Bộ môn.")

        excel_data = api_client.export_reports_excel_bytes(teacher_id=teacher_id)
        if excel_data:
            st.download_button(
                label="Tải xuống Bảng điểm Excel (.xlsx)",
                data=excel_data,
                file_name=f"BangDiem_GV_{user.get('username')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                icon=":material/download:",
                type="primary"
            )
        else:
            st.warning("Hiện tại chưa có dữ liệu điểm để xuất Excel.")
