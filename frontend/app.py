import streamlit as st
from frontend.styles import apply_custom_styles
from frontend.admin_components import apply_admin_styles
from frontend.views.auth_view import render_login_view
from frontend.views.student_view import render_student_view
from frontend.views.teacher_view import render_teacher_view
from frontend.views.admin_view import render_admin_view
from frontend.auth_session import (
    try_restore_session,
    render_auto_login_from_storage,
    clear_login_session,
    sync_current_session,
)

st.set_page_config(
    page_title="Hệ thống Quản lý Đề tài Tốt nghiệp",
    page_icon=":material/school:",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session states
if "user" not in st.session_state:
    st.session_state.user = None
if "role" not in st.session_state:
    st.session_state.role = None

# Attempt to restore existing session across page reloads (F5)
try_restore_session()

# Route styles based on role to maintain CSS isolation
if st.session_state.get("user") and st.session_state.get("role") == "admin":
    apply_admin_styles()
else:
    apply_custom_styles()

# If not authenticated, check localStorage auto-login or show login view
if not st.session_state.user:
    render_auto_login_from_storage()
    render_login_view()
else:
    # Ensure active session token is synced to query params and browser localStorage
    sync_current_session()

    user = st.session_state.user
    role = st.session_state.role

    # Route based on active role
    if role == "student":
        render_student_view(user)
    elif role == "teacher":
        render_teacher_view(user)
    elif role == "admin":
        render_admin_view(user)
    else:
        st.error(f"Vai trò không xác định: {role}")
