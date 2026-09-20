import base64
import streamlit as st
from frontend import api_client

def render_student_view(user: dict):
    student_id = user["id"]
    student_name = user.get("name", "Sinh viên")

    st.markdown(f"""
        <div class="app-header">
            <div>
                <h1>Cổng thông tin Sinh viên</h1>
                <p>Chào mừng <b>{student_name}</b> (MSSV: {user.get('username')}) | Bộ môn: {user.get('department') or 'Chưa cập nhật'}</p>
            </div>
            <div>
                <span class="badge-blue" style="font-size: 0.85rem; padding: 0.4rem 1rem;">Sinh viên</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Đề tài khả dụng",
        "Đề tài của tôi & Báo cáo",
        "Đề xuất đề tài mới",
        "Trợ lý AI (RAG)",
        "Thông báo"
    ])

    # -------------------------------------------------------------
    # TAB 1: ĐỀ TÀI KHẢ DỤNG
    # -------------------------------------------------------------
    with tab1:
        st.subheader("Danh sách đề tài tốt nghiệp / niên luận đang mở")
        
        c1, c2 = st.columns([2, 1])
        with c1:
            search_kw = st.text_input("Tìm kiếm đề tài theo tên hoặc từ khóa...", key="st_search")
        with c2:
            majors = api_client.get_majors()
            maj_options = ["Tất cả chuyên ngành"] + [m["name"] for m in majors]
            selected_maj = st.selectbox("Lọc theo chuyên ngành:", maj_options)

        # Fetch topics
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
            is_registered = student_id in t.get("studentIds", [])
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

                    if is_registered:
                        st.markdown('<span class="badge-green">Đang thực hiện</span>', unsafe_allow_html=True)
                    elif is_full:
                        st.markdown('<span class="badge-amber">Đã đủ số lượng</span>', unsafe_allow_html=True)
                    else:
                        if st.button("Đăng ký", key=f"reg_{t['id']}", icon=":material/how_to_reg:", type="primary", use_container_width=True):
                            with st.spinner("Đang xử lý đăng ký..."):
                                ok, res = api_client.register_topic(t["id"], student_id)
                                if ok:
                                    st.success("Đăng ký đề tài thành công!")
                                    st.rerun()
                                else:
                                    st.error(f"Lỗi: {res}")

    # -------------------------------------------------------------
    # TAB 2: ĐỀ TÀI CỦA TÔI & NỘP BÁO CÁO (KÈM TÓM TẮT AI TỪ .DOCX)
    # -------------------------------------------------------------
    with tab2:
        my_topics = api_client.get_topics(student_id=student_id)
        if not my_topics:
            st.info("Bạn hiện chưa đăng ký đề tài nào. Hãy chuyển sang tab 'Đề tài khả dụng' để chọn đề tài phù hợp!")
        else:
            if len(my_topics) > 1:
                topic_options = {f"{t.get('title')} (Mã: {t.get('id')})": t for t in my_topics}
                selected_label = st.selectbox("Chọn đề tài của bạn để quản lý báo cáo:", list(topic_options.keys()))
                my_topic = topic_options[selected_label]
            else:
                my_topic = my_topics[0]

            st.markdown(f"### {my_topic.get('title')}")
            st.markdown(f"**Giảng viên hướng dẫn**: {my_topic.get('teacherName')} | **Chuyên ngành**: {my_topic.get('department')} | **Học kỳ**: {my_topic.get('semester')}")
            
            if my_topic.get("description"):
                st.info(f"**Mô tả đề tài**: {my_topic.get('description')}")

            # Cancel registration button
            if st.button("Hủy đăng ký đề tài này", key="unreg_btn", icon=":material/cancel:"):
                ok, res = api_client.unregister_topic(my_topic["id"], student_id)
                if ok:
                    st.success("Hủy đăng ký thành công!")
                    st.rerun()
                else:
                    st.error(f"Không thể hủy: {res}")

            st.markdown("---")
            st.markdown("### Nộp báo cáo tiến độ / Đề cương / Luận văn")
            st.caption("Hệ thống hỗ trợ nộp file Word (.docx, .doc), PDF (.pdf) và LibreOffice Writer (.odt). Tệp báo cáo được lưu trữ an toàn và chuyển trực tiếp tới Giảng viên hướng dẫn để thẩm định và chấm điểm.")

            uploaded_file = st.file_uploader(
                "Chọn file báo cáo (Word .docx, PDF .pdf hoặc LibreOffice .odt):",
                type=["docx", "doc", "pdf", "odt", "txt"],
                key="student_upload_file"
            )

            if uploaded_file is not None:
                file_bytes = uploaded_file.read()
                file_base64 = base64.b64encode(file_bytes).decode("utf-8")
                
                # Determine mime type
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
                    if st.button("Xác nhận Nộp báo cáo", icon=":material/upload_file:", type="primary", use_container_width=True):
                        with st.spinner("Đang xử lý tệp tin và kiểm tra Turnitin..."):
                            ok, res = api_client.upload_report(
                                topic_id=my_topic["id"],
                                student_id=student_id,
                                file_name=uploaded_file.name,
                                file_type=up_mime,
                                file_content_base64=file_base64
                            )
                            if ok:
                                st.success("Nộp báo cáo thành công! Tệp tin đã được chuyển tới Giảng viên hướng dẫn để đánh giá.")
                                sim = res.get("similarityScore", 0.0)
                                if sim > 30.0:
                                    st.warning(f"Cảnh báo trùng lặp Turnitin: {sim}%")
                                else:
                                    st.info(f"Điểm tương đồng Turnitin: {sim}% (Đạt tiêu chuẩn)")
                                st.rerun()
                            else:
                                st.error(f"Lỗi tải lên: {res}")

            # Previous submissions
            st.markdown("---")
            st.markdown("### Lịch sử các lần nộp báo cáo & Đánh giá của Giảng viên")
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
                            # Download button for original file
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
    # TAB 3: ĐỀ XUẤT ĐỀ TÀI MỚI
    # -------------------------------------------------------------
    with tab3:
        st.subheader("Đề xuất ý tưởng đề tài mới cho Giảng viên hướng dẫn")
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
        st.markdown("### Danh sách đề xuất bạn đã gửi")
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
    # TAB 4: TRỢ LÝ HỌC TẬP AI (RAG Q&A VỚI QDRANT & LANGCHAIN)
    # -------------------------------------------------------------
    with tab4:
        st.subheader("Trợ lý Học tập AI (LangChain + Qdrant Vector Store)")
        st.caption("Trợ lý AI tự động truy hồi thông tin từ đề cương, báo cáo đã nộp và quy định làm khóa luận để giải đáp thắc mắc cho bạn.")

        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []

        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(f"<div class='chat-user'><b>Bạn</b>: {msg['content']}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='chat-ai'><b>Trợ lý AI</b>: {msg['content']}</div>", unsafe_allow_html=True)

        user_query = st.chat_input("Đặt câu hỏi về đề tài, tài liệu hoặc phương pháp nghiên cứu...")
        if user_query:
            st.session_state.chat_history.append({"role": "user", "content": user_query})
            with st.spinner("Trợ lý AI đang tra cứu trong Qdrant vector database..."):
                resp = api_client.ask_rag_assistant(user_query)
                ai_answer = resp.get("answer", "Không nhận được phản hồi.")
                st.session_state.chat_history.append({"role": "ai", "content": ai_answer})
                st.rerun()

    # -------------------------------------------------------------
    # TAB 5: THÔNG BÁO
    # -------------------------------------------------------------
    with tab5:
        st.subheader("Thông báo hệ thống dành cho bạn")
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
