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

# Admin presentation is isolated; other roles retain the existing styles.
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

    # Render Sidebar with user profile & navigation
    # Admin renders its persistent navigation/profile rail inside its workspace.
    if role != "admin":
        with st.sidebar:
            st.markdown("""
                <div class="portal-brand">
                    <span class="brand-monogram">TT</span>
                    <div>
                        <div class="brand-title">TTTN Portal</div>
                        <div class="brand-subtitle">Quản lý Luận văn & Đồ án</div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
            with st.container(border=True):
                st.markdown(f"**{user.get('name')}**")
                st.caption(f"Mã số: `{user.get('username')}`")
                st.caption(f"Email: `{user.get('email')}`")
            
                role_text = "Quản trị viên" if role == "admin" else ("Giảng viên" if role == "teacher" else "Sinh viên")
                badge_class = "badge-green" if role == "teacher" else "badge-blue"
                st.markdown(f'<span class="{badge_class}">Vai trò: {role_text}</span>', unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Đăng xuất", icon=":material/logout:", use_container_width=True, type="secondary"):
                clear_login_session()
                st.rerun()

    # Route based on active role
    if role == "student":
        render_student_view(user)
    elif role == "teacher":
        render_teacher_view(user)
    elif role == "admin":
        render_admin_view(user)
    else:
        st.error(f"Vai trò không xác định: {role}")
