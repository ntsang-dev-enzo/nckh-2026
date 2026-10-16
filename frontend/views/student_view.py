import base64
import streamlit as st
from frontend import api_client
from frontend.admin_components import (
    STUDENT_SECTIONS,
    render_student_sidebar,
    apply_student_section_visibility,
    page_header,
    section_header,
    empty_state,
)


def render_student_view(user: dict):
    student_id = user["id"]

    # Session section handling with fallback & pending support
    if "_pending_student_tab" in st.session_state:
        st.session_state["student_section"] = st.session_state.pop("_pending_student_tab")
    elif "student_section" not in st.session_state or st.session_state["student_section"] not in STUDENT_SECTIONS:
        st.session_state["student_section"] = STUDENT_SECTIONS[0]

    # Synchronize legacy student_tabs key if used by any component
    st.session_state["student_tabs"] = st.session_state["student_section"]

    # Initialise upload counter used to reset the file_uploader widget key after submit
    if "_upload_counter" not in st.session_state:
        st.session_state["_upload_counter"] = 0

    # Check student's current registered topic
    my_registered_topics = api_client.get_topics(student_id=student_id)
    current_registered_topic = my_registered_topics[0] if my_registered_topics else None
    student_reg_status = None
    if current_registered_topic:
        for s in current_registered_topic.get("students", []):
            if str(s.get("id")) == str(student_id):
                student_reg_status = s.get("status") or "pending"
                break
        if not student_reg_status:
            student_reg_status = "pending"

    # Confirmation Modal Dialog for Topic Registration
    @st.dialog("Xác nhận đăng ký đồ án")
    def show_confirm_registration_dialog(target_topic: dict):
        st.markdown(f"### {target_topic.get('title')}")
        st.markdown(f"**Giảng viên hướng dẫn**: {target_topic.get('teacherName') or 'Chưa chỉ định'}")
        st.markdown(f"**Chuyên ngành**: `{target_topic.get('department') or 'Chung'}` | **Học kỳ**: `{target_topic.get('semester') or 'Mặc định'}` | **Loại**: `{target_topic.get('type') or 'Luận văn'}`")
        if target_topic.get("description"):
            st.caption(f"Mô tả: {target_topic.get('description')}")

        st.warning("""
            **Lưu ý quan trọng trước khi đăng ký:**
            - Mỗi sinh viên chỉ được chọn **tối đa 1 đồ án**.
            - Sau khi đăng ký, yêu cầu sẽ ở trạng thái **Chờ giảng viên duyệt** và hệ thống sẽ **ẩn tất cả các đồ án khác**.
            - Bạn có thể hủy chọn **trước khi** giảng viên duyệt. Nếu giảng viên **đã duyệt**, chỉ giảng viên mới có quyền xóa tên bạn khỏi đề tài để chọn lại.
        """)

        col_act1, col_act2 = st.columns([1.5, 1])
        with col_act1:
            if st.button("Xác nhận Đăng ký", key=f"dlg_confirm_{target_topic['id']}", icon=":material/check_circle:", type="primary", use_container_width=True):
                with st.spinner("Đang gửi yêu cầu đăng ký..."):
                    ok, res = api_client.register_topic(target_topic["id"], student_id)
                    if ok:
                        st.success("Đã gửi yêu cầu đăng ký đồ án thành công! Vui lòng chờ Giảng viên duyệt.")
                        st.rerun()
                    else:
                        st.error(f"Lỗi: {res}")
        with col_act2:
            if st.button("Hủy bỏ", key="dlg_cancel_btn", icon=":material/close:", use_container_width=True):
                st.rerun()

    with st.container(key="student_workspace"):
        navigation_column, content_column = st.columns([1, 4], gap="large")
        with navigation_column:
            render_student_sidebar(user)
        with content_column:
            apply_student_section_visibility()
            with st.container(key="student_page_available_topics"):
                _render_available_topics(student_id, current_registered_topic, student_reg_status, show_confirm_registration_dialog)
            with st.container(key="student_page_my_topic"):
                _render_my_topic(student_id, current_registered_topic, student_reg_status)
            with st.container(key="student_page_propose_topic"):
                _render_propose_topic(student_id)
            with st.container(key="student_page_rag_assistant"):
                _render_rag_assistant()
            with st.container(key="student_page_notifications"):
                _render_notifications(student_id)


# -------------------------------------------------------------
# SECTION 1: ĐỀ TÀI KHẢ DỤNG / ĐỀ TÀI ĐÃ CHỌN
# -------------------------------------------------------------
def _render_available_topics(student_id, current_registered_topic, student_reg_status, show_confirm_registration_dialog):
    page_header(
        "Đề tài khả dụng",
        "Tra cứu danh mục đề tài tốt nghiệp / niên luận đang mở và đăng ký thực hiện.",
        eyebrow="TTTN PORTAL / PHÂN HỆ SINH VIÊN",
        header_label="Không gian Sinh viên",
    )

    if current_registered_topic:
        if student_reg_status == "pending":
            st.markdown("""
                <div style="background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%); border: 1px solid #fde68a; border-radius: 14px; padding: 1.3rem 1.6rem; margin-bottom: 1.5rem; box-shadow: 0 4px 14px -2px rgba(217, 119, 6, 0.08);">
                    <div style="display: flex; align-items: center; gap: 10px; font-weight: 750; font-size: 1.05rem; color: #b45309; margin-bottom: 0.45rem;">
                        <span style="display: inline-grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: #fef3c7; border: 1px solid #fcd34d;">⏳</span>
                        <span>ĐỒ ÁN ĐANG CHỜ GIẢNG VIÊN HƯỚNG DẪN DUYỆT</span>
                    </div>
                    <div style="font-size: 0.93rem; color: #475569; line-height: 1.6; padding-left: 38px;">
                        Bạn đã gửi yêu cầu đăng ký đồ án dưới đây. Theo quy chế đào tạo, <b>mỗi sinh viên chỉ được chọn tối đa 1 đồ án</b> nên hệ thống đã tạm thời ẩn các đề tài khác.<br>
                        <span style="color: #b45309; font-weight: 500;">💡 Bạn có thể bấm nút "Hủy yêu cầu" bên dưới để chọn đề tài khác trước khi Giảng viên duyệt.</span>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
                <div style="background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%); border: 1px solid #bbf7d0; border-radius: 14px; padding: 1.3rem 1.6rem; margin-bottom: 1.5rem; box-shadow: 0 4px 14px -2px rgba(22, 163, 74, 0.08);">
                    <div style="display: flex; align-items: center; gap: 10px; font-weight: 750; font-size: 1.05rem; color: #15803d; margin-bottom: 0.45rem;">
                        <span style="display: inline-grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: #dcfce7; border: 1px solid #86efac;">✅</span>
                        <span>ĐỒ ÁN ĐÃ ĐƯỢC GIẢNG VIÊN DUYỆT CHÍNH THỨC</span>
                    </div>
                    <div style="font-size: 0.93rem; color: #475569; line-height: 1.6; padding-left: 38px;">
                        Bạn đã được Giảng viên hướng dẫn phê duyệt chính thức thực hiện đề tài. Toàn bộ các đề tài khác trên hệ thống đã được ẩn.<br>
                        <span style="color: #15803d; font-weight: 500;">📌 Lưu ý: Vì đề tài đã được duyệt, bạn không thể tự ý hủy. Nếu có nguyện vọng thay đổi đề tài, vui lòng liên hệ trực tiếp Giảng viên hướng dẫn.</span>
                    </div>
                </div>
            """, unsafe_allow_html=True)

        with st.container(border=True):
            col_info, col_btn = st.columns([3.5, 1.3])
            with col_info:
                st.markdown(f"### {current_registered_topic.get('title')}")
                st.markdown(f"**Giảng viên hướng dẫn**: {current_registered_topic.get('teacherName') or 'Chưa chỉ định'}")
                st.markdown(f"**Chuyên ngành**: `{current_registered_topic.get('department') or 'Chung'}` | **Học kỳ**: `{current_registered_topic.get('semester') or 'Mặc định'}` | **Loại**: `{current_registered_topic.get('type') or 'Luận văn'}`")
                if current_registered_topic.get("description"):
                    st.info(f"**Mô tả đề tài**: {current_registered_topic.get('description')}")
            
            with col_btn:
                current_count = current_registered_topic.get("currentStudents", 0)
                max_count = current_registered_topic.get("maxStudents", 1)
                st.metric("Số lượng đăng ký", f"{current_count} / {max_count}")

                if student_reg_status == "pending":
                    st.markdown('<span class="badge-amber" style="font-size: 0.9rem; padding: 0.4rem 0.8rem;">⏳ Chờ giảng viên duyệt</span>', unsafe_allow_html=True)
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button("Hủy yêu cầu chọn đồ án", key="cancel_reg_tab1_btn", icon=":material/cancel:", type="secondary", use_container_width=True):
                        with st.spinner("Đang xử lý hủy yêu cầu..."):
                            ok, res = api_client.unregister_topic(current_registered_topic["id"], student_id, role="student")
                            if ok:
                                st.success("Đã hủy yêu cầu đăng ký đồ án thành công. Toàn bộ danh sách đề tài đã mở lại!")
                                st.rerun()
                            else:
                                st.error(f"Lỗi: {res}")
                else:
                    st.markdown('<span class="badge-green" style="font-size: 0.9rem; padding: 0.4rem 0.8rem;">✅ Đã duyệt chính thức</span>', unsafe_allow_html=True)
                    st.caption("Muốn đổi đề tài? Vui lòng liên hệ Giảng viên để xóa tên.")

    else:
        section_header("Danh sách đề tài đang mở", "Mỗi sinh viên chỉ được chọn 1 đồ án. Bấm 'Đăng ký' để gửi yêu cầu tới Giảng viên.")
        
        c1, c2 = st.columns([2, 1])
        with c1:
            search_kw = st.text_input("Tìm kiếm đề tài theo tên hoặc từ khóa...", key="st_search")
        with c2:
            majors = api_client.get_majors()
            maj_options = ["Tất cả chuyên ngành"] + [m["name"] for m in majors]
            selected_maj = st.selectbox("Lọc theo chuyên ngành:", maj_options)

        # Fetch approved topics
        all_topics = api_client.get_topics(status="approved")
        
        # Filter
        filtered = []
        for t in all_topics:
            if selected_maj != "Tất cả chuyên ngành" and t.get("department") != selected_maj:
                continue
            if search_kw:
                kw = search_kw.lower()
                if kw not in (t.get("title") or "").lower() and kw not in (t.get("description") or "").lower():
                    continue
            filtered.append(t)

        st.caption(f"Tìm thấy **{len(filtered)}** đề tài phù hợp.")

        for t in filtered:
            is_full = t.get("currentStudents", 0) >= t.get("maxStudents", 1)

            with st.container(border=True):
                col_info, col_btn = st.columns([3.5, 1.2])
                with col_info:
                    st.markdown(f"#### {t.get('title')}")
                    st.markdown(f"**Giảng viên hướng dẫn**: {t.get('teacherName') or 'Chưa chỉ định'}")
                    st.markdown(f"**Chuyên ngành**: `{t.get('department') or 'Chung'}` | **Học kỳ**: `{t.get('semester') or 'Mặc định'}` | **Loại**: `{t.get('type') or 'Luận văn'}`")
                    if t.get("description"):
                        with st.expander("Xem mô tả chi tiết đề tài", icon=":material/info:"):
                            st.write(t.get("description"))
                
                with col_btn:
                    current_count = t.get("currentStudents", 0)
                    max_count = t.get("maxStudents", 1)
                    st.metric("Số lượng đăng ký", f"{current_count} / {max_count}")

                    if is_full:
                        st.markdown('<span class="badge-amber">Đã đủ số lượng</span>', unsafe_allow_html=True)
                    else:
                        if st.button("Đăng ký", key=f"reg_{t['id']}", icon=":material/how_to_reg:", type="primary", use_container_width=True):
                            show_confirm_registration_dialog(t)


# -------------------------------------------------------------
# SECTION 2: ĐỀ TÀI CỦA TÔI & NỘP BÁO CÁO
# -------------------------------------------------------------
def _render_my_topic(student_id, current_registered_topic, student_reg_status):
    page_header(
        "Đề tài của tôi & Báo cáo",
        "Theo dõi thông tin đề tài đã đăng ký, nộp tệp báo cáo tiến độ và xem nhận xét chấm điểm.",
        eyebrow="TTTN PORTAL / PHÂN HỆ SINH VIÊN",
        header_label="Không gian Sinh viên",
    )

    if not current_registered_topic:
        st.info("Bạn hiện chưa đăng ký đề tài nào. Hãy chuyển sang mục 'Đề tài khả dụng' để chọn đề tài phù hợp!")
    else:
        my_topic = current_registered_topic
        st.markdown(f"### {my_topic.get('title')}")
        st.markdown(f"**Giảng viên hướng dẫn**: {my_topic.get('teacherName')} | **Chuyên ngành**: {my_topic.get('department')} | **Học kỳ**: {my_topic.get('semester')}")
        
        if my_topic.get("description"):
            st.info(f"**Mô tả đề tài**: {my_topic.get('description')}")

        # Status and cancellation behavior
        if student_reg_status == "pending":
            st.warning("Trạng thái hiện tại: **Chờ giảng viên duyệt**. Bạn có thể hủy yêu cầu này nếu muốn đổi đề tài khác.")
            if st.button("Hủy yêu cầu đăng ký đề tài này", key="unreg_btn", icon=":material/cancel:", type="secondary"):
                with st.spinner("Đang hủy yêu cầu..."):
                    ok, res = api_client.unregister_topic(my_topic["id"], student_id, role="student")
                    if ok:
                        st.success("Hủy yêu cầu đăng ký thành công. Bạn có thể chọn đề tài khác!")
                        st.rerun()
                    else:
                        st.error(f"Không thể hủy: {res}")
        else:
            st.success("Trạng thái hiện tại: **Đã được giảng viên duyệt chính thức**. Nếu muốn thay đổi đề tài, vui lòng liên hệ Giảng viên hướng dẫn để được xóa tên.")

        st.markdown("---")
        section_header("Nộp báo cáo tiến độ / Đề cương / Luận văn", "Hệ thống hỗ trợ nộp file Word (.docx, .doc), PDF (.pdf) và LibreOffice (.odt). Tệp báo cáo được lưu trữ và tự động chuyển đến Giảng viên.")

        upload_key = f"student_upload_file_{st.session_state['_upload_counter']}"
        uploaded_file = st.file_uploader(
            "Chọn file báo cáo (Word .docx, PDF .pdf hoặc LibreOffice .odt):",
            type=["docx", "doc", "pdf", "odt", "txt"],
            key=upload_key
        )

        if uploaded_file is not None:
            file_bytes = uploaded_file.read()
            file_base64 = base64.b64encode(file_bytes).decode("utf-8")
            
            up_name_lower = uploaded_file.name.lower()
            if up_name_lower.endswith(".docx"):
                up_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            elif up_name_lower.endswith(".doc"):
                up_mime = "application/msword"
            elif up_name_lower.endswith(".odt"):
                up_mime = "application/vnd.oasis.opendocument.text"
            elif up_name_lower.endswith(".pdf"):
                up_mime = "application/pdf"
            else:
                up_mime = uploaded_file.type or "application/octet-stream"

            col_up1, col_up2 = st.columns([2, 1])
            with col_up1:
                st.write(f"Tập tin: `{uploaded_file.name}` ({round(len(file_bytes)/1024, 1)} KB)")
            with col_up2:
                if st.button("Xác nhận Nộp báo cáo", key=f"upload_btn_{st.session_state['_upload_counter']}", icon=":material/upload_file:", type="primary", use_container_width=True):
                    with st.spinner("Đang tải lên và lưu trữ tệp báo cáo..."):
                        ok, res = api_client.upload_report(
                            topic_id=my_topic["id"],
                            student_id=student_id,
                            file_name=uploaded_file.name,
                            file_type=up_mime,
                            file_content_base64=file_base64
                        )
                        if ok:
                            st.session_state["_upload_counter"] += 1
                            st.session_state["_pending_student_tab"] = "Đề tài của tôi & Báo cáo"
                            st.session_state["_upload_msg"] = ("success", f"Nộp báo cáo thành công! Tệp tin '{uploaded_file.name}' đã được lưu trữ an toàn. Máy chủ đang tự động kích hoạt AI phân tích và tóm tắt ngầm.")
                            st.rerun()
                        else:
                            st.error(f"Lỗi tải lên: {res}")

        if "_upload_msg" in st.session_state and st.session_state["_upload_msg"]:
            msg_type, msg_text = st.session_state.pop("_upload_msg")
            if msg_type == "success":
                st.success(msg_text)
            else:
                st.warning(msg_text)

        st.markdown("---")
        section_header("Lịch sử các lần nộp báo cáo & Đánh giá của Giảng viên")
        reports = api_client.get_reports(topic_id=my_topic["id"], student_id=student_id)
        if not reports:
            st.write("Chưa có báo cáo nào được nộp cho đề tài này.")
        else:
            for rep in reports:
                with st.container(border=True):
                    r_top1, r_top2 = st.columns([3, 1])
                    with r_top1:
                        st.markdown(f"#### {rep.get('fileName') or 'Báo cáo đồ án'}")
                        st.caption(f"Thời gian nộp: {rep.get('createdAt')}")
                    with r_top2:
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
                                label=f"Tải file gốc ({file_ext.upper()})",
                                data=raw_bytes,
                                file_name=rep.get("fileName") or f"report_{rep['id']}.{file_ext}",
                                mime=mime_type,
                                icon=":material/download:",
                                key=f"st_dl_{rep['id']}",
                                use_container_width=True
                            )

                    col_feedback, col_score = st.columns([2.5, 1.5])
                    with col_feedback:
                        if rep.get("comments"):
                            st.markdown(f"**Nhận xét của Giảng viên**: *{rep.get('comments')}*")
                        else:
                            st.caption("Giảng viên chưa có nhận xét phản hồi.")
                    with col_score:
                        grade_val = rep.get("grade")
                        if grade_val is not None:
                            st.metric("Điểm đánh giá", f"{grade_val}/10")
                        else:
                            st.markdown('<span class="badge-amber">Chưa chấm điểm</span>', unsafe_allow_html=True)


# -------------------------------------------------------------
# SECTION 3: ĐỀ XUẤT ĐỀ TÀI MỚI
# -------------------------------------------------------------
def _render_propose_topic(student_id):
    page_header(
        "Đề xuất đề tài mới",
        "Đề xuất ý tưởng nghiên cứu mới gửi tới Giảng viên hướng dẫn kèm kiểm tra trùng lặp đề tài.",
        eyebrow="TTTN PORTAL / PHÂN HỆ SINH VIÊN",
        header_label="Không gian Sinh viên",
    )

    teachers = api_client.get_users(role="teacher")
    teacher_dict = {f"{t['name']} ({t['email']})": t["id"] for t in teachers}

    with st.form("propose_form"):
        p_teacher = st.selectbox("Chọn Giảng viên hướng dẫn mong muốn:", list(teacher_dict.keys()) if teacher_dict else ["Không có giảng viên"])
        p_title = st.text_input("Tên đề tài đề xuất:", placeholder="Nhập tên đề tài của bạn...")
        p_desc = st.text_area("Mô tả mục tiêu, bài toán và công nghệ dự kiến:", placeholder="Trình bày chi tiết...")
        check_similar = st.form_submit_button("Kiểm tra đề tài tương tự", icon=":material/search:")
        if check_similar:
            if not p_title.strip() or not p_desc.strip():
                st.warning("Vui lòng nhập tên và mô tả đề tài để kiểm tra.")
            else:
                with st.spinner("Đang so sánh nội dung với các đề tài hiện có..."):
                    similar_ok, similar_result = api_client.find_similar_topics(p_title, p_desc)
                if not similar_ok:
                    st.warning(similar_result)
                else:
                    st.markdown("#### Đề tài có nội dung tương tự")
                    st.caption(
                        "Mức độ tương đồng chỉ hỗ trợ tham khảo, không phải kết luận đạo văn "
                        "hoặc điều kiện từ chối đề xuất. Bạn vẫn quyết định gửi đề xuất."
                    )
                    if similar_result["status"] == "empty_database":
                        st.info("Hệ thống chưa có đề tài để đối chiếu.")
                    elif not similar_result["results"]:
                        st.info("Chưa tìm thấy đề tài vượt ngưỡng tương đồng trong dữ liệu hiện có.")
                    for index, match in enumerate(similar_result["results"], 1):
                        st.write(f"{index}. {match['title']}")
                        st.caption(f"Mức độ tương đồng: {match['similarity_score']:.0%}")
                        if match.get("description"):
                            st.write(match["description"])
                    st.caption(
                        "Kết quả áp dụng cho nội dung tại lần bấm kiểm tra này. "
                        "Nếu sửa tên hoặc mô tả, hãy bấm kiểm tra lại."
                    )
        p_type = st.selectbox("Loại đề tài:", ["Luận văn", "Niên luận", "Đồ án chuyên ngành"])
        
        p_submit = st.form_submit_button("Gửi đề xuất tới Giảng viên", icon=":material/send:", type="primary")

        if p_submit:
            if not p_title.strip() or p_teacher not in teacher_dict:
                st.error("Vui lòng nhập đầy đủ tên đề tài và chọn giảng viên!")
            else:
                teacher_id = teacher_dict[p_teacher]
                ok, res = api_client.create_proposal({
                    "studentId": student_id,
                    "teacherId": teacher_id,
                    "topicTitle": p_title,
                    "description": p_desc,
                    "type": p_type
                })
                if ok:
                    st.success("Đã gửi đề xuất thành công! Vui lòng chờ phản hồi từ giảng viên.")
                    st.rerun()
                else:
                    st.error(f"Lỗi: {res}")

    st.markdown("---")
    section_header("Danh sách đề xuất bạn đã gửi")
    my_proposals = api_client.get_proposals(student_id=student_id)
    if not my_proposals:
        st.caption("Bạn chưa gửi đề xuất nào.")
    else:
        for p in my_proposals:
            with st.container(border=True):
                col_p1, col_p2 = st.columns([3, 1])
                with col_p1:
                    st.markdown(f"**{p.get('topicTitle')}**")
                    st.caption(f"Gửi tới GV: **{p.get('teacherName')}** | Ngày gửi: {p.get('date')}")
                    if p.get("description"):
                        st.write(p.get("description"))
                with col_p2:
                    p_stat = p.get("status")
                    if p_stat == "Đã duyệt":
                        st.markdown('<span class="badge-green">Đã duyệt</span>', unsafe_allow_html=True)
                    elif p_stat == "Từ chối":
                        st.markdown('<span class="badge-red">Từ chối</span>', unsafe_allow_html=True)
                    else:
                        st.markdown('<span class="badge-amber">Chờ duyệt</span>', unsafe_allow_html=True)


# -------------------------------------------------------------
# SECTION 4: TRỢ LÝ HỌC TẬP AI (RAG)
# -------------------------------------------------------------
def _render_rag_assistant():
    page_header(
        "Trợ lý AI học thuật",
        "Tra cứu quy chế đào tạo, hướng dẫn thực hiện đồ án, mốc thời gian và biểu mẫu tốt nghiệp.",
        eyebrow="NCKH PORTAL / TRỢ LÝ AI",
        header_label="Hỗ trợ sinh viên",
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Xử lý câu hỏi được chọn từ các thẻ gợi ý (pending query)
    if "_rag_pending_query" in st.session_state:
        queued_query = st.session_state.pop("_rag_pending_query")
        if queued_query:
            st.session_state.chat_history.append({"role": "user", "content": queued_query})
            with st.spinner("Trợ lý học thuật đang tra cứu quy chế và tài liệu học vụ liên quan..."):
                resp = api_client.ask_rag_assistant(queued_query)
                ai_answer = resp.get("answer") or "Hệ thống tạm thời chưa thể phản hồi. Vui lòng thử lại sau ít phút."
                ai_sources = resp.get("sources") or []
                st.session_state.chat_history.append({
                    "role": "ai",
                    "content": ai_answer,
                    "sources": ai_sources
                })
            st.rerun()

    # 1. Màn hình chào mừng và 4 thẻ gợi ý khi chưa có hội thoại
    if not st.session_state.chat_history:
        with st.container(border=True):
            st.markdown(
                """
                <div style="margin-bottom: 0.5rem;">
                    <div style="font-size: 0.76rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.2rem;">
                        Trung tâm Tra cứu Học vụ &amp; Đồ án
                    </div>
                    <div style="font-size: 1.15rem; font-weight: 750; color: #0f172a; letter-spacing: -0.02em;">
                        Xin chào! Bạn cần hỗ trợ gì về đồ án tốt nghiệp?
                    </div>
                </div>
                <p style="font-size: 0.92rem; color: #334155; line-height: 1.6; margin: 0 0 1rem 0;">
                    Trợ lý học thuật được kết nối trực tiếp với nguồn dữ liệu quy định đào tạo, tiêu chí đánh giá và biểu mẫu báo cáo của Khoa. Bạn có thể nhập câu hỏi trực tiếp vào thanh bên dưới hoặc chọn nhanh các chủ đề thường gặp:
                </p>
                """,
                unsafe_allow_html=True
            )

            st.caption("CÂU HỎI THƯỜNG GẶP:")
            prompts = [
                (
                    "Quy trình đăng ký đề tài",
                    "Điều kiện chọn đề tài, số lượng sinh viên tối đa mỗi nhóm và cách duyệt đăng ký.",
                    "Tôi cần những bước nào để đăng ký đề tài tốt nghiệp?",
                    ":material/assignment:"
                ),
                (
                    "Định dạng & Thời hạn nộp",
                    "Quy cách nộp file Word (.docx), PDF, cấu trúc bài báo cáo và thời hạn mốc tiến độ.",
                    "Báo cáo tiến độ cần nộp theo định dạng nào?",
                    ":material/schedule:"
                ),
                (
                    "Tiêu chí & Barem đánh giá",
                    "Tiêu chí chấm điểm của Giảng viên hướng dẫn và Hội đồng thẩm định tốt nghiệp.",
                    "Tiêu chí đánh giá đề tài gồm những gì?",
                    ":material/fact_check:"
                ),
                (
                    "Biểu mẫu & Hướng dẫn trình bày",
                    "Mẫu đề cương chi tiết, bìa báo cáo chuẩn, trang nhận xét và quy chuẩn căn lề.",
                    "Tôi có thể tìm biểu mẫu báo cáo ở đâu?",
                    ":material/description:"
                ),
            ]

            row1_col1, row1_col2 = st.columns(2)
            with row1_col1:
                p_title, p_desc, p_query, p_icon = prompts[0]
                with st.container(border=True):
                    st.markdown(f"**{p_title}**")
                    st.caption(p_desc)
                    if st.button("Hỏi câu này", key="rag_q1_btn", icon=p_icon, use_container_width=True, type="secondary"):
                        st.session_state["_rag_pending_query"] = p_query
                        st.rerun()

            with row1_col2:
                p_title, p_desc, p_query, p_icon = prompts[1]
                with st.container(border=True):
                    st.markdown(f"**{p_title}**")
                    st.caption(p_desc)
                    if st.button("Hỏi câu này", key="rag_q2_btn", icon=p_icon, use_container_width=True, type="secondary"):
                        st.session_state["_rag_pending_query"] = p_query
                        st.rerun()

            row2_col1, row2_col2 = st.columns(2)
            with row2_col1:
                p_title, p_desc, p_query, p_icon = prompts[2]
                with st.container(border=True):
                    st.markdown(f"**{p_title}**")
                    st.caption(p_desc)
                    if st.button("Hỏi câu này", key="rag_q3_btn", icon=p_icon, use_container_width=True, type="secondary"):
                        st.session_state["_rag_pending_query"] = p_query
                        st.rerun()

            with row2_col2:
                p_title, p_desc, p_query, p_icon = prompts[3]
                with st.container(border=True):
                    st.markdown(f"**{p_title}**")
                    st.caption(p_desc)
                    if st.button("Hỏi câu này", key="rag_q4_btn", icon=p_icon, use_container_width=True, type="secondary"):
                        st.session_state["_rag_pending_query"] = p_query
                        st.rerun()

    # 2. Thanh điều khiển hội thoại khi đã có tin nhắn
    else:
        col_c_info, col_c_action = st.columns([3.8, 1.2])
        with col_c_info:
            user_msg_count = sum(1 for m in st.session_state.chat_history if m.get("role") == "user")
            st.caption(f"Cuộc hội thoại hiện tại ({user_msg_count} câu hỏi đã gửi)")
        with col_c_action:
            if st.button("Làm mới hội thoại", icon=":material/refresh:", key="clear_chat_history_btn", use_container_width=True, type="secondary"):
                st.session_state.chat_history = []
                st.rerun()

    # 3. Hiển thị nội dung tin nhắn và nguồn tài liệu RAG thực tế
    for msg in st.session_state.chat_history:
        role = msg.get("role")
        content = msg.get("content", "")
        
        if role == "user":
            with st.chat_message("user", avatar=":material/person:"):
                st.markdown(content)
        else:
            with st.chat_message("assistant", avatar=":material/school:"):
                st.markdown(content)
                
                # Hiển thị nguồn trích dẫn thực tế nếu có
                sources = msg.get("sources") or []
                if sources:
                    with st.expander(f"Nguồn tài liệu tham khảo ({len(sources)} đoạn trích liên quan)", expanded=False, icon=":material/menu_book:"):
                        for idx, src in enumerate(sources, 1):
                            meta = src.get("metadata") or {}
                            file_title = meta.get("file_name") or src.get("doc_id") or f"Tài liệu #{idx}"
                            score = src.get("score")
                            score_tag = f" &nbsp;•&nbsp; *Độ phù hợp: {round(score * 100)}%*" if score is not None else ""
                            
                            st.markdown(f"**{idx}. {file_title}**{score_tag}")
                            text_snip = (src.get("text") or "").strip()
                            if text_snip:
                                st.caption(f'"{text_snip}"')
                            if idx < len(sources):
                                st.divider()

    # 4. Ô nhập câu hỏi (Chat Input)
    is_active_tab = (st.session_state.get("student_section") == "Trợ lý AI (RAG)")
    if is_active_tab:
        user_input = st.chat_input("Đặt câu hỏi về đề tài, quy chế hoặc tài liệu tốt nghiệp...")
        if user_input:
            st.session_state.chat_history.append({"role": "user", "content": user_input})
            with st.spinner("Trợ lý học thuật đang tra cứu quy chế và tài liệu liên quan..."):
                resp = api_client.ask_rag_assistant(user_input)
                ai_answer = resp.get("answer") or "Hệ thống tạm thời chưa thể phản hồi. Vui lòng thử lại sau ít phút."
                ai_sources = resp.get("sources") or []
                st.session_state.chat_history.append({
                    "role": "ai",
                    "content": ai_answer,
                    "sources": ai_sources
                })
            st.rerun()


# -------------------------------------------------------------
# SECTION 5: THÔNG BÁO
# -------------------------------------------------------------
def _render_notifications(student_id):
    page_header(
        "Thông báo",
        "Thông báo hệ thống và phản hồi từ Giảng viên hướng dẫn dành cho bạn.",
        eyebrow="TTTN PORTAL / PHÂN HỆ SINH VIÊN",
        header_label="Không gian Sinh viên",
    )

    notifs = api_client.get_notifications(student_id)
    if not notifs:
        st.info("Hiện không có thông báo mới nào.")
    else:
        for n in notifs:
            is_read = n.get("is_read")
            with st.container(border=True):
                col_n1, col_n2 = st.columns([4, 1])
                with col_n1:
                    st.markdown(f"**{n.get('title')}**")
                    st.write(n.get("message"))
                    st.caption(f"Thời gian: {str(n.get('created_at'))[:19]}")
                with col_n2:
                    if not is_read:
                        if st.button("Đánh dấu đã đọc", key=f"notif_{n['id']}", icon=":material/done:"):
                            api_client.mark_notification_read(n["id"])
                            st.rerun()
                    else:
                        st.caption("Đã đọc")
