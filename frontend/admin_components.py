"""Presentation primitives used exclusively by the administration workspace."""

from html import escape
from pathlib import Path

import streamlit as st
from frontend.auth_session import clear_login_session


ROLE_LABELS = {"admin": "Quản trị viên", "teacher": "Giảng viên", "student": "Sinh viên"}
SECTIONS = ("Tổng quan", "Người dùng", "Danh mục đào tạo", "Cấu hình hệ thống")


def apply_admin_styles():
    css = Path(__file__).with_name("admin.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def page_header(title, description):
    st.markdown(
        '<header class="admin-page-header">'
        '<p class="admin-eyebrow">QUẢN LÝ ĐỀ TÀI TỐT NGHIỆP / QUẢN TRỊ</p>'
        f"<h1>{escape(title)}</h1><p>{escape(description)}</p></header>",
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
    """Keep the original role-preview and logout session transitions intact."""
    with st.sidebar:
        with st.container(key="admin_sidebar"):
            st.markdown(
                '<div class="admin-brand"><span class="admin-monogram">TT</span>'
                '<div><strong>TTTN Portal</strong><span>Quản trị đào tạo</span></div></div>',
                unsafe_allow_html=True,
            )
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
                clear_login_session()
                st.rerun()
