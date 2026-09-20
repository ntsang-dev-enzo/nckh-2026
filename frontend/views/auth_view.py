import streamlit as st
from frontend import api_client

def render_login_view():
    st.markdown("""
        <div style="text-align: center; margin-top: 2rem; margin-bottom: 2rem;">
            <div style="display: flex; justify-content: center; margin-bottom: 1rem;">
                <span class="brand-monogram" style="width: 3.8rem; height: 3.8rem; font-size: 1.6rem; border-radius: 12px; box-shadow: 0 4px 12px rgba(30, 58, 138, 0.25);">TT</span>
            </div>
            <h1 style="color: #0f172a; margin-bottom: 0.25rem; font-weight: 800; letter-spacing: -0.02em;">HỆ THỐNG QUẢN LÝ ĐỀ TÀI TỐT NGHIỆP</h1>
            <p style="color: #64748b; font-size: 1.05rem;">Cổng thông tin Đăng ký & Quản lý Luận văn, Niên luận</p>
        </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.8, 1])
    with col2:
        with st.container(border=True):
            st.markdown("<h3 style='text-align: center; color: #0f172a; font-weight: 700;'>Đăng nhập hệ thống</h3>", unsafe_allow_html=True)
            st.caption("Xác thực bảo mật đa tầng bằng thuật toán Argon2id")

            with st.form("login_form"):
                username = st.text_input("Tên đăng nhập / Mã số", placeholder="Nhập username hoặc MSSV/MSGV...")
                password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu...")
                submitted = st.form_submit_button("Đăng nhập", icon=":material/login:", use_container_width=True, type="primary")

                if submitted:
                    if not username or not password:
                        st.error("Vui lòng điền đầy đủ tên đăng nhập và mật khẩu!")
                    else:
                        with st.spinner("Đang xác thực thông tin..."):
                            ok, res = api_client.login(username.strip(), password)
                            if ok and isinstance(res, dict):
                                st.session_state.user = res
                                st.session_state.role = res.get("role")
                                st.success(f"Đăng nhập thành công! Chào mừng {res.get('name')}.")
                                st.rerun()
                            else:
                                st.error(f"Đăng nhập thất bại: {res}")

            st.markdown("<hr style='margin: 1.5rem 0;'>", unsafe_allow_html=True)
            st.markdown("<p style='font-size: 0.8rem; color: #64748b; font-weight: 700; text-align: center; letter-spacing: 0.05em;'>ĐĂNG NHẬP NHANH TÀI KHOẢN MẪU (Mật khẩu mặc định: 123)</p>", unsafe_allow_html=True)
            
            b1, b2, b3 = st.columns(3)
            with b1:
                if st.button("Quản trị viên", icon=":material/admin_panel_settings:", use_container_width=True):
                    ok, res = api_client.login("admin", "123")
                    if ok:
                        st.session_state.user = res
                        st.session_state.role = "admin"
                        st.rerun()
            with b2:
                if st.button("Giảng viên", icon=":material/school:", use_container_width=True):
                    ok, res = api_client.login("gv001", "123")
                    if ok:
                        st.session_state.user = res
                        st.session_state.role = "teacher"
                        st.rerun()
            with b3:
                if st.button("Sinh viên", icon=":material/person:", use_container_width=True):
                    ok, res = api_client.login("B2113333", "123")
                    if ok:
                        st.session_state.user = res
                        st.session_state.role = "student"
                        st.rerun()

