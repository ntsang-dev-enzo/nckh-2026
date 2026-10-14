import streamlit as st
from frontend import api_client
from frontend.auth_session import set_login_session


def render_login_view():
    st.markdown("""
        <style>
        .login-hero-container {
            text-align: center;
            max-width: 680px;
            margin: 2.5rem auto 1.8rem auto;
            position: relative;
        }
        .login-badge-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 5px 14px;
            border-radius: 9999px;
            background: rgba(37, 99, 235, 0.08);
            border: 1px solid rgba(37, 99, 235, 0.2);
            color: #1d4ed8;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 1.1rem;
        }
        .login-badge-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #2563eb;
            box-shadow: 0 0 8px rgba(37, 99, 235, 0.6);
            animation: pulse-dot 2s infinite;
        }
        @keyframes pulse-dot {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(0.85); }
        }
        .login-monogram-wrap {
            display: flex;
            justify-content: center;
            margin-bottom: 1rem;
        }
        .login-monogram-box {
            width: 4.2rem;
            height: 4.2rem;
            border-radius: 16px;
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #2563eb 100%);
            color: #ffffff;
            font-size: 1.75rem;
            font-weight: 800;
            letter-spacing: -0.04em;
            display: grid;
            place-items: center;
            box-shadow: 0 8px 24px -4px rgba(30, 58, 138, 0.35), 0 0 0 1px rgba(255, 255, 255, 0.15) inset;
        }
        .login-main-title {
            font-size: 2.1rem;
            font-weight: 800;
            letter-spacing: -0.035em;
            color: #0f172a;
            margin: 0 0 0.5rem 0;
            line-height: 1.22;
        }
        .login-subtitle {
            font-size: 1rem;
            color: #64748b;
            margin: 0;
            line-height: 1.5;
        }
        .quick-login-label {
            font-size: 0.75rem;
            font-weight: 750;
            color: #64748b;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            text-align: center;
            margin: 1.5rem 0 0.8rem 0;
        }
        .login-footer-security {
            text-align: center;
            margin-top: 1.5rem;
            font-size: 0.78rem;
            color: #94a3b8;
        }
        </style>

        <div class="login-hero-container">
            <div class="login-badge-eyebrow">
                <span class="login-badge-dot"></span>
                <span>Hệ thống Quản lý Đào tạo & NCKH 2026</span>
            </div>
            <div class="login-monogram-wrap">
                <div class="login-monogram-box">TT</div>
            </div>
            <h1 class="login-main-title">QUẢN LÝ ĐỀ TÀI & BÁO CÁO TỐT NGHIỆP</h1>
            <p class="login-subtitle">Cổng thông tin Đăng ký, Theo dõi Tiến độ và Đánh giá Luận văn & Niên luận thông minh</p>
        </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.85, 1])
    with col2:
        with st.container(border=True):
            with st.form("login_form"):
                username = st.text_input("Tên đăng nhập / Mã số", placeholder="Nhập tên đăng nhập, MSSV hoặc MSGV...")
                password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu tài khoản...")
                submitted = st.form_submit_button("Đăng nhập hệ thống", icon=":material/login:", use_container_width=True, type="primary")

                if submitted:
                    if not username or not password:
                        st.error("Vui lòng điền đầy đủ tên đăng nhập và mật khẩu!")
                    else:
                        with st.spinner("Đang xác thực thông tin tài khoản..."):
                            ok, res = api_client.login(username.strip(), password)
                            if ok and isinstance(res, dict):
                                set_login_session(res)
                                st.success(f"Đăng nhập thành công! Chào mừng {res.get('name')}.")
                                st.rerun()
                            else:
                                st.error(f"Đăng nhập thất bại: {res}")

            st.markdown('<div class="quick-login-label">ĐĂNG NHẬP NHANH TÀI KHOẢN MẪU (Mật khẩu: 123)</div>', unsafe_allow_html=True)

            b1, b2, b3 = st.columns(3)
            with b1:
                if st.button("Quản trị viên", icon=":material/admin_panel_settings:", use_container_width=True):
                    ok, res = api_client.login("admin", "123")
                    if ok and isinstance(res, dict):
                        set_login_session(res)
                        st.rerun()
            with b2:
                if st.button("Giảng viên", icon=":material/school:", use_container_width=True):
                    ok, res = api_client.login("gv001", "123")
                    if ok and isinstance(res, dict):
                        set_login_session(res)
                        st.rerun()
            with b3:
                if st.button("Sinh viên", icon=":material/person:", use_container_width=True):
                    ok, res = api_client.login("B2113333", "123")
                    if ok and isinstance(res, dict):
                        set_login_session(res)
                        st.rerun()

        st.markdown("""
            <div class="login-footer-security">
                <span>🔒 Kết nối bảo mật chuẩn SSL/TLS &middot; Bản quyền &copy; 2026 Khoa CNTT</span>
            </div>
        """, unsafe_allow_html=True)

