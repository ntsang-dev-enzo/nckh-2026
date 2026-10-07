"""Presentation primitives used exclusively by the administration workspace."""

from html import escape
from pathlib import Path

import streamlit as st
from frontend.auth_session import clear_login_session


ROLE_LABELS = {"admin": "Quản trị viên", "teacher": "Giảng viên", "student": "Sinh viên"}
SECTIONS = ("Tổng quan", "Người dùng", "Danh mục đào tạo", "Cấu hình hệ thống")
SECTION_KEYS = dict(zip(SECTIONS, ("overview", "users", "academic", "config")))
SECTION_ICONS = (":material/dashboard:", ":material/group:", ":material/school:", ":material/settings:")


def _select_admin_section(section):
    st.session_state.admin_section = section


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


def apply_admin_section_visibility():
    """Keep every section mounted, like tabs, so navigation retains widget state."""
    selected = st.session_state.get("admin_section", SECTIONS[0])
    hidden = [
        f".st-key-admin_workspace .st-key-admin_page_{key}"
        for name, key in SECTION_KEYS.items() if name != selected
    ]
    st.markdown(f"<style>{', '.join(hidden)} {{ display: none; }}</style>", unsafe_allow_html=True)


def apply_admin_styles():
    css = Path(__file__).with_name("admin.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def page_header(title, description):
    st.markdown(
        '<header class="admin-page-header">'
        '<p class="admin-eyebrow">TTTN PORTAL <span>/</span> QUẢN TRỊ ĐÀO TẠO</p>'
        '<div class="admin-heading-row">'
        f"<h1>{escape(title)}</h1><span class=\"admin-header-label\">Không gian quản trị</span></div>"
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
        initials = "".join(word[0] for word in name.split()[-2:]).upper()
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
