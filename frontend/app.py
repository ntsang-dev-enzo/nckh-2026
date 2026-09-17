import streamlit as st
from frontend.styles import apply_custom_styles
from frontend.admin_components import apply_admin_styles, render_admin_sidebar
from frontend.views.auth_view import render_login_view
from frontend.views.student_view import render_student_view
from frontend.views.teacher_view import render_teacher_view
from frontend.views.admin_view import render_admin_view

st.set_page_config(
    page_title="Hệ thống Quản lý Đề tài Tốt nghiệp",
    page_icon=":material/school:" if st.session_state.get("role") == "admin" else "🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Admin presentation is isolated; other roles retain the existing styles.
if st.session_state.get("user") and st.session_state.get("role") == "admin":
    apply_admin_styles()
else:
    apply_custom_styles()

# Initialize session states
if "user" not in st.session_state:
    st.session_state.user = None
if "role" not in st.session_state:
    st.session_state.role = None

# If not authenticated, show login view
if not st.session_state.user:
    render_login_view()
else:
    user = st.session_state.user
    role = st.session_state.role

    # Render Sidebar with user profile & navigation
    if role == "admin":
        render_admin_sidebar(user)
    else:
        with st.sidebar:
            st.markdown("<div style='text-align: center; margin-bottom: 1rem;'><span style='font-size: 3rem;'>🎓</span><h3 style='margin: 0; color: #1e3a8a;'>TTTN Portal</h3></div>", unsafe_allow_html=True)
        
            with st.container(border=True):
                st.markdown(f"**👤 {user.get('name')}**")
                st.caption(f"Mã: `{user.get('username')}`")
                st.caption(f"Email: `{user.get('email')}`")
            
                role_text = "Quản trị viên" if role == "admin" else ("Giảng viên" if role == "teacher" else "Sinh viên")
                st.info(f"Vai trò: **{role_text}**")

            st.markdown("---")
            st.caption("🔄 Chuyển đổi giao diện (Demo preview):")
            new_role = st.selectbox(
                "Xem dưới góc nhìn:",
                ["student", "teacher", "admin"],
                index=["student", "teacher", "admin"].index(role) if role in ["student", "teacher", "admin"] else 0,
                key="role_switcher"
            )
            if new_role != role:
                st.session_state.role = new_role
                st.rerun()

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🚪 Đăng xuất", use_container_width=True, type="secondary"):
                st.session_state.user = None
                st.session_state.role = None
                st.session_state.chat_history = []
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
