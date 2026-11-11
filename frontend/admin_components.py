"""Presentation primitives used exclusively by the administration workspace."""

from html import escape
from pathlib import Path

import streamlit as st
from frontend.auth_session import clear_login_session


ROLE_LABELS = {"admin": "Quản trị viên", "teacher": "Giảng viên", "student": "Sinh viên"}
SECTIONS = ("Tổng quan", "Người dùng", "Danh mục đào tạo", "Cấu hình hệ thống", "Trợ lý AI (RAG)")
SECTION_KEYS = dict(zip(SECTIONS, ("overview", "users", "academic", "config", "rag_assistant")))
SECTION_ICONS = (":material/dashboard:", ":material/group:", ":material/school:", ":material/settings:", ":material/smart_toy:")


# Teacher sections
TEACHER_SECTIONS = (
    "Bảng điều khiển",
    "Đề tài hướng dẫn",
    "Tạo đề tài mới",
    "Duyệt đề xuất",
    "Đánh giá & Tóm tắt báo cáo",
    "Trợ lý AI (RAG)",
    "Xuất Excel",
)
TEACHER_SECTION_KEYS = dict(zip(TEACHER_SECTIONS, (
    "dashboard",
    "topics",
    "create_topic",
    "proposals",
    "reports",
    "rag_assistant",
    "export_excel",
)))
TEACHER_SECTION_ICONS = (
    ":material/dashboard:",
    ":material/folder_supervised:",
    ":material/add_circle:",
    ":material/rule:",
    ":material/assignment:",
    ":material/smart_toy:",
    ":material/table_chart:",
)

# Student sections
STUDENT_SECTIONS = (
    "Đề tài khả dụng",
    "Đề tài của tôi & Báo cáo",
    "Đề xuất đề tài mới",
    "Trợ lý AI (RAG)",
    "Thông báo",
)
STUDENT_SECTION_KEYS = dict(zip(STUDENT_SECTIONS, (
    "available_topics",
    "my_topic",
    "propose_topic",
    "rag_assistant",
    "notifications",
)))
STUDENT_SECTION_ICONS = (
    ":material/explore:",
    ":material/menu_book:",
    ":material/lightbulb:",
    ":material/smart_toy:",
    ":material/notifications:",
)


def _select_admin_section(section):
    st.session_state.admin_section = section


def _select_teacher_section(section):
    st.session_state.teacher_section = section


def _select_student_section(section):
    st.session_state.student_section = section


def render_admin_navigation():
    """Button navigation in the persistent left rail, outside Streamlit's drawer."""
    if st.session_state.get("admin_section") not in SECTIONS:
        st.session_state.admin_section = SECTIONS[0]
    with st.container(key="admin_navigation"):
        st.caption("QUẢN LÝ HỆ THỐNG")
        for section, icon in zip(SECTIONS, SECTION_ICONS):
            st.button(
                section, key=f"admin_nav_{SECTION_KEYS[section]}", icon=icon,
                type="primary" if st.session_state.admin_section == section else "secondary",
                use_container_width=True, on_click=_select_admin_section, args=(section,),
            )


def render_teacher_navigation():
    """Persistent button navigation for Teacher workspace."""
    if st.session_state.get("teacher_section") not in TEACHER_SECTIONS:
        st.session_state.teacher_section = TEACHER_SECTIONS[0]
    with st.container(key="teacher_navigation"):
        st.caption("HOẠT ĐỘNG HỌC VỤ")
        for section, icon in zip(TEACHER_SECTIONS, TEACHER_SECTION_ICONS):
            st.button(
                section, key=f"teacher_nav_{TEACHER_SECTION_KEYS[section]}", icon=icon,
                type="primary" if st.session_state.teacher_section == section else "secondary",
                use_container_width=True, on_click=_select_teacher_section, args=(section,),
            )


def render_student_navigation():
    """Persistent button navigation for Student workspace."""
    if st.session_state.get("student_section") not in STUDENT_SECTIONS:
        st.session_state.student_section = STUDENT_SECTIONS[0]
    with st.container(key="student_navigation"):
        st.caption("TIỆN ÍCH HỌC TẬP")
        for section, icon in zip(STUDENT_SECTIONS, STUDENT_SECTION_ICONS):
            st.button(
                section, key=f"student_nav_{STUDENT_SECTION_KEYS[section]}", icon=icon,
                type="primary" if st.session_state.student_section == section else "secondary",
                use_container_width=True, on_click=_select_student_section, args=(section,),
            )


def apply_admin_section_visibility():
    """Keep every section mounted, like tabs, so navigation retains widget state."""
    selected = st.session_state.get("admin_section", SECTIONS[0])
    hidden = [
        f".st-key-admin_workspace .st-key-admin_page_{key}"
        for name, key in SECTION_KEYS.items() if name != selected
    ]
    st.markdown(f"<style>{', '.join(hidden)} {{ display: none; }}</style>", unsafe_allow_html=True)


def apply_teacher_section_visibility():
    """Keep every teacher section mounted to preserve widget and form states."""
    selected = st.session_state.get("teacher_section", TEACHER_SECTIONS[0])
    hidden = [
        f".st-key-teacher_workspace .st-key-teacher_page_{key}"
        for name, key in TEACHER_SECTION_KEYS.items() if name != selected
    ]
    st.markdown(f"<style>{', '.join(hidden)} {{ display: none; }}</style>", unsafe_allow_html=True)


def apply_student_section_visibility():
    """Keep every student section mounted to preserve widget and form states."""
    selected = st.session_state.get("student_section", STUDENT_SECTIONS[0])
    hidden = [
        f".st-key-student_workspace .st-key-student_page_{key}"
        for name, key in STUDENT_SECTION_KEYS.items() if name != selected
    ]
    st.markdown(f"<style>{', '.join(hidden)} {{ display: none; }}</style>", unsafe_allow_html=True)


def apply_admin_styles():
    css = Path(__file__).with_name("admin.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def page_header(title, description, eyebrow="TTTN PORTAL / QUẢN TRỊ ĐÀO TẠO", header_label="Không gian quản trị"):
    st.markdown(
        '<header class="admin-page-header">'
        f'<p class="admin-eyebrow">{escape(eyebrow)}</p>'
        '<div class="admin-heading-row">'
        f"<h1>{escape(title)}</h1><span class=\"admin-header-label\">{escape(header_label)}</span></div>"
        f"<p>{escape(description)}</p></header>",
        unsafe_allow_html=True,
    )


def section_header(title, description=None):
    st.subheader(title)
    if description:
        st.caption(description)


def empty_state(title, description):
    st.markdown(
        '<div class="admin-empty" role="status">'
        f"<strong>{escape(title)}</strong><p>{escape(description)}</p></div>",
        unsafe_allow_html=True,
    )


def data_table(rows):
    st.dataframe(rows, hide_index=True, use_container_width=True)


def render_admin_sidebar(user):
    """Persistent in-page rail; authentication and logout actions are unchanged."""
    with st.container(key="admin_sidebar"):
        st.markdown(
            '<div class="admin-brand"><span class="admin-monogram">TT</span>'
            '<div><strong>TTTN Portal</strong><span>Quản trị đào tạo</span></div></div>',
            unsafe_allow_html=True,
        )
        render_admin_navigation()
        st.divider()
        name = str(user.get("name") or "Quản trị viên")
        initials = "".join(word[0] for word in name.split()[-2:]).upper() if name else "AD"
        st.markdown(
            '<div class="admin-profile">'
            f'<span class="admin-avatar" aria-hidden="true">{escape(initials)}</span>'
            f'<div><strong>{escape(name)}</strong><span class="admin-status">Quản trị viên</span></div></div>'
            '<div class="admin-profile-meta">'
            f'<span>{escape(str(user.get("username") or ""))}</span>'
            f'<span>{escape(str(user.get("email") or ""))}</span></div>',
            unsafe_allow_html=True,
        )
        st.divider()
        if st.button("Đăng xuất", icon=":material/logout:", use_container_width=True, type="secondary"):
            st.session_state.pop("admin_section", None)
            clear_login_session()
            st.rerun()


def render_teacher_sidebar(user):
    """Persistent in-page rail for Teacher portal."""
    with st.container(key="teacher_sidebar"):
        st.markdown(
            '<div class="admin-brand"><span class="admin-monogram">TT</span>'
            '<div><strong>TTTN Portal</strong><span>Không gian Giảng viên</span></div></div>',
            unsafe_allow_html=True,
        )
        render_teacher_navigation()
        st.divider()
        name = str(user.get("name") or "Giảng viên")
        initials = "".join(word[0] for word in name.split()[-2:]).upper() if name else "GV"
        rank = user.get("academicRank") or "ThS"
        dept = user.get("department") or "Công nghệ thông tin"
        st.markdown(
            '<div class="admin-profile">'
            f'<span class="admin-avatar" aria-hidden="true">{escape(initials)}</span>'
            f'<div><strong>{escape(name)}</strong><span class="admin-status">Giảng viên</span></div></div>'
            '<div class="admin-profile-meta">'
            f'<span>Mã số: {escape(str(user.get("username") or ""))}</span>'
            f'<span>Học hàm: {escape(str(rank))} | {escape(str(dept))}</span>'
            f'<span>{escape(str(user.get("email") or ""))}</span></div>',
            unsafe_allow_html=True,
        )
        st.divider()
        if st.button("Đăng xuất", icon=":material/logout:", use_container_width=True, type="secondary", key="teacher_logout_btn"):
            st.session_state.pop("teacher_section", None)
            clear_login_session()
            st.rerun()


def render_student_sidebar(user):
    """Persistent in-page rail for Student portal."""
    with st.container(key="student_sidebar"):
        st.markdown(
            '<div class="admin-brand"><span class="admin-monogram">TT</span>'
            '<div><strong>TTTN Portal</strong><span>Cổng thông tin Sinh viên</span></div></div>',
            unsafe_allow_html=True,
        )
        render_student_navigation()
        st.divider()
        name = str(user.get("name") or "Sinh viên")
        initials = "".join(word[0] for word in name.split()[-2:]).upper() if name else "SV"
        dept = user.get("department") or "Chưa cập nhật"
        st.markdown(
            '<div class="admin-profile">'
            f'<span class="admin-avatar" aria-hidden="true">{escape(initials)}</span>'
            f'<div><strong>{escape(name)}</strong><span class="admin-status">Sinh viên</span></div></div>'
            '<div class="admin-profile-meta">'
            f'<span>MSSV: {escape(str(user.get("username") or ""))}</span>'
            f'<span>Bộ môn: {escape(str(dept))}</span>'
            f'<span>{escape(str(user.get("email") or ""))}</span></div>',
            unsafe_allow_html=True,
        )
        st.divider()
        if st.button("Đăng xuất", icon=":material/logout:", use_container_width=True, type="secondary", key="student_logout_btn"):
            st.session_state.pop("student_section", None)
            clear_login_session()
            st.rerun()

