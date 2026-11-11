"""
Academic Chat Component - NCKH 2026
====================================
Giao diện Trợ lý AI Học thuật đa phiên (Multi-Conversation Chatbot Interface) dùng chung cho cả 3 vai trò:
- Sinh viên (Student)
- Giảng viên (Teacher)
- Quản trị viên (Admin)

Tính năng nổi bật:
- Quản lý phiên hội thoại: Tạo mới, chọn phiên, đổi tên, xóa.
- Welcome Screen với 4 nút câu hỏi gợi ý phù hợp cho từng vai trò.
- Streaming từng từ (typing effect) thời gian thực qua Ollama Qwen 3 14B.
- Nút bấm điều hướng liên kết nội bộ 1-click (Internal Links) an toàn.
- Khung hiển thị nguồn trích dẫn tài liệu quy chế (Citations).
"""

import time
from typing import Dict, Any, List
import streamlit as st
from frontend import api_client
from frontend.admin_components import page_header


# =============================================================================
# DANH MỤC CÂU HỎI MẪU (WELCOME PROMPTS) CHO TỪNG VAI TRÒ
# =============================================================================

ROLE_PROMPTS = {
    "student": [
        {
            "key": "student_conditions",
            "title": "Điều kiện đăng ký đồ án",
            "desc": "Tìm hiểu điều kiện tín chỉ, thời hạn và quy trình đăng ký đồ án tốt nghiệp.",
            "query": "Em muốn đăng ký đồ án tốt nghiệp thì cần đáp ứng những điều kiện gì?",
            "icon": ":material/school:"
        },
        {
            "key": "student_internship",
            "title": "Quy trình thực tập tốt nghiệp",
            "desc": "Tìm hiểu quy trình đăng ký thực tập, liên hệ công ty và viết nhật ký công việc.",
            "query": "Em muốn đăng ký thực tập tốt nghiệp thì làm sao và nhật ký thực tập cần ghi những gì?",
            "icon": ":material/work:"
        },
        {
            "key": "student_progress",
            "title": "Kiểm tra tiến độ & Đề tài của em",
            "desc": "Tra cứu đề tài đã đăng ký, giảng viên hướng dẫn và trạng thái phê duyệt.",
            "query": "Đề tài của em hiện tại đang ở trạng thái nào và giảng viên hướng dẫn là ai?",
            "icon": ":material/assignment:"
        },
        {
            "key": "student_report_structure",
            "title": "Cấu trúc báo cáo chuẩn 5 chương",
            "desc": "Hướng dẫn viết báo cáo học thuật, phân tích yêu cầu, thiết kế kiến trúc và kiểm thử.",
            "query": "Báo cáo tốt nghiệp chuẩn theo mẫu khoa CNTT gồm những chương nào và trình bày ra sao?",
            "icon": ":material/description:"
        }
    ],
    "teacher": [
        {
            "key": "teacher_students",
            "title": "Danh sách sinh viên hướng dẫn",
            "desc": "Tra cứu danh sách các sinh viên và đề tài do Thầy/Cô trực tiếp hướng dẫn.",
            "query": "Tôi đang hướng dẫn những sinh viên nào và các em đang làm đề tài gì?",
            "icon": ":material/group:"
        },
        {
            "key": "teacher_pending_reviews",
            "title": "Tiến độ & Báo cáo chưa chấm",
            "desc": "Tổng hợp các báo cáo tiến độ mới nộp cần nhận xét hoặc cho điểm.",
            "query": "Có những sinh viên nào đã nộp báo cáo mà tôi chưa nhận xét hoặc chưa chấm điểm?",
            "icon": ":material/fact_check:"
        },
        {
            "key": "teacher_grading_rule",
            "title": "Quy chế chấm điểm & Barem",
            "desc": "Tra cứu quy định chấm điểm của Giảng viên hướng dẫn, phản biện và hội đồng.",
            "query": "Quy chế chấm điểm và tiêu chuẩn đánh giá đồ án tốt nghiệp được quy định như thế nào?",
            "icon": ":material/rule:"
        },
        {
            "key": "teacher_defense_questions",
            "title": "Gợi ý câu hỏi phản biện & Đánh giá",
            "desc": "Hỗ trợ xây dựng câu hỏi đánh giá kiến thức chuyên môn và tính ứng dụng của đề tài.",
            "query": "Hãy gợi ý một số câu hỏi phản biện quan trọng và định hướng đánh giá cho đề tài tốt nghiệp.",
            "icon": ":material/lightbulb:"
        }
    ],
    "admin": [
        {
            "key": "admin_overview",
            "title": "Thống kê tổng quan đào tạo",
            "desc": "Thống kê số lượng sinh viên, giảng viên và tổng số đề tài trong học kỳ.",
            "query": "Thống kê tổng quan số lượng sinh viên, giảng viên và tình hình đề tài trong hệ thống?",
            "icon": ":material/analytics:"
        },
        {
            "key": "admin_unassigned_topics",
            "title": "Đề tài chưa phân công",
            "desc": "Tra cứu các đề tài đang mở nhưng chưa có sinh viên đăng ký hoặc chưa phân công.",
            "query": "Có bao nhiêu đề tài chưa có sinh viên đăng ký trong đợt này?",
            "icon": ":material/warning:"
        },
        {
            "key": "admin_deadlines",
            "title": "Các mốc thời hạn học vụ",
            "desc": "Kiểm tra hạn đăng ký đề tài, hạn nộp tiến độ và nộp báo cáo toàn trường.",
            "query": "Các mốc thời hạn đăng ký đề tài, nộp tiến độ và nộp báo cáo cuối kỳ hiện tại là khi nào?",
            "icon": ":material/schedule:"
        },
        {
            "key": "admin_submissions",
            "title": "Tình hình nộp báo cáo & Tiến độ",
            "desc": "Tổng hợp số lượng báo cáo sinh viên đã nộp lên hệ thống.",
            "query": "Tổng hợp tình hình nộp báo cáo của sinh viên trên toàn hệ thống hiện tại?",
            "icon": ":material/assignment_turned_in:"
        }
    ]
}


def render_academic_chat_workspace(user: Dict[str, Any], role: str):
    """Render toàn bộ không gian làm việc của AI Academic Assistant."""
    user_id = str(user.get("id") or user.get("username"))
    user_name = str(user.get("name") or user_id)

    # 1. Header phân hệ
    header_titles = {
        "student": ("Trợ lý AI Học thuật", "Hỗ trợ Đồ án tốt nghiệp, Thực tập tốt nghiệp, giải đáp quy chế và tra cứu tiến độ cá nhân."),
        "teacher": ("Trợ lý AI Giảng viên", "Hỗ trợ hướng dẫn đề tài, giám sát tiến độ thực tập, gợi ý nhận xét và tra cứu sinh viên."),
        "admin": ("Trợ lý AI Quản trị", "Hỗ trợ tra cứu số liệu thống kê, rà soát tiến độ đào tạo và kiểm tra quy chế học vụ.")
    }
    title, desc = header_titles.get(role, ("Trợ lý AI Học thuật", "Hệ thống hỗ trợ thông minh."))
    page_header(title, desc, eyebrow="AI ACADEMIC ASSISTANT / OLLAMA QWEN 3 14B", header_label="Trợ lý Thông minh")

    # 2. Quản lý danh sách cuộc trò chuyện
    conv_list = api_client.get_chat_conversations(user_id, role)
    state_key_active = f"_active_conv_id_{role}"

    # Đảm bảo có ít nhất 1 cuộc trò chuyện
    if not conv_list:
        new_conv = api_client.create_chat_conversation(user_id, role, "Cuộc trò chuyện mới")
        if new_conv:
            conv_list = [new_conv]
            st.session_state[state_key_active] = new_conv["id"]
    elif state_key_active not in st.session_state or not any(c["id"] == st.session_state[state_key_active] for c in conv_list):
        st.session_state[state_key_active] = conv_list[0]["id"]

    active_conv_id = st.session_state.get(state_key_active)
    active_conv = next((c for c in conv_list if c["id"] == active_conv_id), conv_list[0] if conv_list else None)

    # Thanh công cụ hội thoại (Conversation Bar)
    with st.container(border=True):
        col_c1, col_c2, col_c3, col_c4 = st.columns([3.5, 1.2, 1.2, 1.1])
        with col_c1:
            conv_options = {c["id"]: f"💬 {c['title']} ({str(c.get('updated_at') or '')[:10]})" for c in conv_list}
            selected_id = st.selectbox(
                "Chọn cuộc trò chuyện",
                options=list(conv_options.keys()),
                format_func=lambda x: conv_options.get(x, x),
                index=list(conv_options.keys()).index(active_conv_id) if active_conv_id in conv_options else 0,
                key=f"conv_select_{role}",
                label_visibility="collapsed"
            )
            if selected_id != active_conv_id:
                st.session_state[state_key_active] = selected_id
                st.rerun()

        with col_c2:
            if st.button("+ Hội thoại mới", key=f"new_conv_btn_{role}", icon=":material/add:", use_container_width=True, type="primary"):
                created = api_client.create_chat_conversation(user_id, role, "Cuộc trò chuyện mới")
                if created:
                    st.session_state[state_key_active] = created["id"]
                    st.rerun()

        with col_c3:
            # Đổi tên hội thoại
            with st.popover("Đổi tên", icon=":material/edit:", use_container_width=True):
                st.markdown("**Đổi tiêu đề hội thoại**")
                curr_title = active_conv.get("title", "") if active_conv else ""
                new_title_input = st.text_input("Tiêu đề mới:", value=curr_title, key=f"rename_input_{role}")
                if st.button("Lưu thay đổi", key=f"save_rename_btn_{role}", type="primary"):
                    if new_title_input.strip():
                        api_client.rename_chat_conversation(active_conv_id, user_id, new_title_input.strip())
                        st.success("Đã đổi tên thành công!")
                        st.rerun()

        with col_c4:
            # Xóa hội thoại
            with st.popover("Xóa", icon=":material/delete:", use_container_width=True):
                st.markdown("**Xác nhận xóa hội thoại?**")
                st.caption("Toàn bộ tin nhắn trong cuộc trò chuyện này sẽ bị xóa vĩnh viễn.")
                if st.button("Xác nhận xóa", key=f"confirm_delete_btn_{role}", type="primary"):
                    api_client.delete_chat_conversation(active_conv_id, user_id)
                    st.session_state.pop(state_key_active, None)
                    st.success("Đã xóa cuộc trò chuyện.")
                    st.rerun()

    # 3. Lấy lịch sử tin nhắn của cuộc trò chuyện hiện tại
    messages = api_client.get_chat_messages(active_conv_id, user_id, role) if active_conv_id else []

    # 4. Hiển thị Welcome Screen & Gợi ý câu hỏi nếu chưa có tin nhắn nào
    if not messages:
        with st.container(border=True):
            st.markdown(f"### 👋 Xin chào, **{user_name}**!")
            welcome_msgs = {
                "student": "Tôi là **AI Academic Assistant**, trợ lý học thuật chuyên hỗ trợ sinh viên trong suốt quá trình làm **Đồ án tốt nghiệp** và **Thực tập tốt nghiệp**. Bạn có thể hỏi tôi về quy trình, cách viết báo cáo, công nghệ phần mềm, hoặc tra cứu trực tiếp tiến độ cá nhân của bạn.",
                "teacher": "Tôi là **AI Academic Assistant**, trợ lý hỗ trợ Giảng viên hướng dẫn. Tôi có thể giúp Thầy/Cô tra cứu nhanh danh sách sinh viên được phân công, các báo cáo mới nộp chưa nhận xét, quy chế chấm điểm hoặc hỗ trợ gợi ý nhận xét chuyên môn.",
                "admin": "Tôi là **AI Academic Assistant**, trợ lý Quản trị học vụ. Tôi có thể hỗ trợ tổng hợp số liệu thống kê đề tài, sinh viên, giảng viên và các mốc quy định đào tạo trên toàn hệ thống."
            }
            st.markdown(welcome_msgs.get(role, "Tôi sẵn sàng hỗ trợ các câu hỏi học thuật và nghiệp vụ của bạn."))

        st.markdown("##### 💡 Câu hỏi gợi ý cho bạn (Bấm để hỏi ngay):")
        prompts = ROLE_PROMPTS.get(role, ROLE_PROMPTS["student"])
        row1_c1, row1_c2 = st.columns(2)
        with row1_c1:
            p0 = prompts[0]
            with st.container(border=True):
                st.markdown(f"**{p0['title']}**")
                st.caption(p0["desc"])
                if st.button("Hỏi câu này", key=f"p0_btn_{role}", icon=p0["icon"], use_container_width=True):
                    st.session_state[f"_pending_instant_{role}"] = p0
                    st.rerun()

        with row1_c2:
            p1 = prompts[1]
            with st.container(border=True):
                st.markdown(f"**{p1['title']}**")
                st.caption(p1["desc"])
                if st.button("Hỏi câu này", key=f"p1_btn_{role}", icon=p1["icon"], use_container_width=True):
                    st.session_state[f"_pending_instant_{role}"] = p1
                    st.rerun()

        row2_c1, row2_c2 = st.columns(2)
        with row2_c1:
            p2 = prompts[2]
            with st.container(border=True):
                st.markdown(f"**{p2['title']}**")
                st.caption(p2["desc"])
                if st.button("Hỏi câu này", key=f"p2_btn_{role}", icon=p2["icon"], use_container_width=True):
                    st.session_state[f"_pending_instant_{role}"] = p2
                    st.rerun()

        with row2_c2:
            p3 = prompts[3]
            with st.container(border=True):
                st.markdown(f"**{p3['title']}**")
                st.caption(p3["desc"])
                if st.button("Hỏi câu này", key=f"p3_btn_{role}", icon=p3["icon"], use_container_width=True):
                    st.session_state[f"_pending_instant_{role}"] = p3
                    st.rerun()

    # 5. Hiển thị danh sách tin nhắn hiện có
    for m in messages:
        sender = m.get("sender")
        content = m.get("content", "")
        sources = m.get("sources") or []
        links = m.get("internal_links") or []

        if sender == "user":
            with st.chat_message("user", avatar=":material/person:"):
                st.markdown(content)
        else:
            with st.chat_message("assistant", avatar=":material/school:"):
                st.markdown(content)

                # Hiển thị nút bấm điều hướng nội bộ (Internal Links) nếu có
                if links:
                    st.markdown("**👉 Liên kết chức năng trực tiếp:**")
                    link_cols = st.columns(min(len(links), 3))
                    for idx, link in enumerate(links):
                        col_idx = idx % 3
                        with link_cols[col_idx]:
                            btn_label = f"{link.get('label', 'Xem trang')}"
                            tab_target = link.get("tab_target")
                            if st.button(btn_label, key=f"link_btn_{m.get('id')}_{idx}", icon=link.get("icon", ":material/arrow_forward:"), type="primary", use_container_width=True):
                                # Điều hướng ngay lập tức sang phân hệ tương ứng
                                if role == "student":
                                    st.session_state["student_section"] = tab_target
                                    st.session_state["student_tabs"] = tab_target
                                elif role == "teacher":
                                    st.session_state["teacher_section"] = tab_target
                                    st.session_state["teacher_tabs"] = tab_target
                                elif role == "admin":
                                    st.session_state["admin_tabs"] = tab_target
                                st.rerun()

                # Hiển thị trích dẫn nguồn quy chế nếu có
                if sources:
                    with st.expander(f"Nguồn tài liệu tham khảo ({len(sources)} tài liệu liên quan)", expanded=False, icon=":material/menu_book:"):
                        for s_idx, src in enumerate(sources, 1):
                            title_src = src.get("title") or f"Tài liệu #{s_idx}"
                            score_val = src.get("score")
                            score_str = f" • *Độ phù hợp: {round(score_val * 100)}%*" if score_val is not None else ""
                            st.markdown(f"**{s_idx}. {title_src}**{score_str}")
                            excerpt = src.get("excerpt") or ""
                            if excerpt:
                                st.caption(f'"{excerpt}"')
                            if s_idx < len(sources):
                                st.divider()

    # Thanh gợi ý câu hỏi nhanh (khả dụng kể cả khi đã có tin nhắn trong hội thoại)
    prompts = ROLE_PROMPTS.get(role, ROLE_PROMPTS["student"])
    if messages:
        with st.expander("💡 Gợi ý câu hỏi nhanh (Có kết quả quay tức thì)", expanded=False):
            q_cols = st.columns(4)
            for idx, (col, pr) in enumerate(zip(q_cols, prompts)):
                with col:
                    if st.button(pr["title"], key=f"quick_faq_{role}_{idx}", icon=pr["icon"], use_container_width=True):
                        st.session_state[f"_pending_instant_{role}"] = pr
                        st.rerun()

    # 6. Kiểm tra câu hỏi tức thì từ các nút FAQ hoặc câu hỏi pending
    pending_instant_key = f"_pending_instant_{role}"
    pending_ask_key = f"_pending_ask_{role}"

    queued_instant = st.session_state.pop(pending_instant_key, None)
    queued_prompt = st.session_state.pop(pending_ask_key, None)

    # 7. Ô nhập tin nhắn (Chat Input)
    user_input = st.chat_input("Hỏi về đề tài, thực tập, điểm thi gần nhất, mã sinh viên, hoặc báo cáo...")

    # A. Xử lý câu hỏi soạn sẵn tức thì (Instant FAQ - Có kết quả ngay, không phải đợi model AI)
    if queued_instant:
        with st.chat_message("user", avatar=":material/person:"):
            st.markdown(queued_instant["query"])

        with st.chat_message("assistant", avatar=":material/school:"):
            response_placeholder = st.empty()
            with st.spinner("Đang truy xuất thông tin học vụ thời gian thực..."):
                res = api_client.get_instant_faq_answer(
                    conv_id=active_conv_id,
                    prompt_key=queued_instant.get("key", queued_instant["query"]),
                    user_id=user_id,
                    role=role
                )

            if res and res.get("ok"):
                full_text = res.get("answer", "")
                words = full_text.split(" ")
                step = max(1, len(words) // 25)
                accum = ""
                for i in range(0, len(words), step):
                    accum += " ".join(words[i:i + step]) + " "
                    response_placeholder.markdown(accum + "▌")
                    time.sleep(0.012)
                response_placeholder.markdown(full_text)
            else:
                response_placeholder.error("Không thể tải câu trả lời tức thì. Vui lòng thử lại.")
        st.rerun()

    # B. Xử lý câu hỏi người dùng nhập qua Chat Input
    prompt_to_send = queued_prompt or user_input
    if prompt_to_send:
        # Kiểm tra nếu câu hỏi nhập tay khớp với danh mục câu hỏi soạn sẵn
        matched_instant = None
        for pr in prompts:
            if pr.get("key") and (
                prompt_to_send.strip().lower() == pr["query"].strip().lower()
                or prompt_to_send.strip().lower() == pr["title"].strip().lower()
            ):
                matched_instant = pr
                break

        if matched_instant:
            with st.chat_message("user", avatar=":material/person:"):
                st.markdown(prompt_to_send)
            with st.chat_message("assistant", avatar=":material/school:"):
                response_placeholder = st.empty()
                with st.spinner("Đang truy xuất thông tin học vụ thời gian thực..."):
                    res = api_client.get_instant_faq_answer(
                        conv_id=active_conv_id,
                        prompt_key=matched_instant["key"],
                        user_id=user_id,
                        role=role
                    )
                if res and res.get("ok"):
                    full_text = res.get("answer", "")
                    words = full_text.split(" ")
                    step = max(1, len(words) // 25)
                    accum = ""
                    for i in range(0, len(words), step):
                        accum += " ".join(words[i:i + step]) + " "
                        response_placeholder.markdown(accum + "▌")
                        time.sleep(0.012)
                    response_placeholder.markdown(full_text)
                else:
                    response_placeholder.error("Không thể tải câu trả lời tức thì. Vui lòng thử lại.")
            st.rerun()

        # C. Câu hỏi hội thoại tự do: Stream phản hồi từ AI Qwen 3 14B
        with st.chat_message("user", avatar=":material/person:"):
            st.markdown(prompt_to_send)

        with st.chat_message("assistant", avatar=":material/school:"):
            response_placeholder = st.empty()
            accumulated_tokens = []
            final_links = []
            final_sources = []

            with st.spinner("AI Qwen 3 14B đang tra cứu cơ sở dữ liệu và suy nghĩ câu trả lời..."):
                stream = api_client.stream_chat_response(
                    conv_id=active_conv_id,
                    message=prompt_to_send,
                    user_id=user_id,
                    role=role
                )

                for event in stream:
                    event_type = event.get("type")
                    if event_type == "token":
                        t = event.get("token", "")
                        accumulated_tokens.append(t)
                        response_placeholder.markdown("".join(accumulated_tokens) + "▌")
                    elif event_type == "sources":
                        final_sources = event.get("sources", [])
                    elif event_type == "done":
                        final_links = event.get("internal_links", [])
                        final_sources = event.get("sources", final_sources)
                    elif event_type == "error":
                        response_placeholder.error(event.get("error", "Lỗi xảy ra trong quá trình sinh câu trả lời."))

            # Hiển thị hoàn chỉnh câu trả lời
            final_text = "".join(accumulated_tokens)
            response_placeholder.markdown(final_text)

        # Rerun để nạp lại đầy đủ các nút bấm Internal Links và Expander từ DB
        st.rerun()

