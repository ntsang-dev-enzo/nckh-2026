import streamlit as st

def apply_custom_styles():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Inter:wght@300;400;500;600;700;800&family=Outfit:wght@400;500;600;700;800&display=swap');

        /* -------------------------------------------------------------
           1. Global Reset & Modern Typography
           ------------------------------------------------------------- */
        html, body, [class*="css"], .stApp {
            font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
            color: #0f172a;
            background: radial-gradient(circle at 15% 15%, #f1f5f9 0%, #f8fafc 45%, #f1f5f9 100%) fixed !important;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
            text-rendering: optimizeLegibility;
        }

        /* Subtle modern scrollbar */
        ::-webkit-scrollbar {
            width: 6px;
            height: 6px;
        }
        ::-webkit-scrollbar-track {
            background: #f1f5f9;
        }
        ::-webkit-scrollbar-thumb {
            background: #cbd5e1;
            border-radius: 9999px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #94a3b8;
        }

        /* -------------------------------------------------------------
           2. Top Header Banner (Modern Enterprise Gradient)
           ------------------------------------------------------------- */
        .app-header {
            background: linear-gradient(135deg, #090d16 0%, #0f172a 35%, #1e3a8a 80%, #2563eb 100%);
            padding: 1.85rem 2.35rem;
            border-radius: 16px;
            color: #ffffff;
            margin-bottom: 1.85rem;
            box-shadow: 0 12px 30px -6px rgba(15, 23, 42, 0.2), 0 0 0 1px rgba(255, 255, 255, 0.12) inset;
            display: flex;
            align-items: center;
            justify-content: space-between;
            border: 1px solid rgba(255, 255, 255, 0.15);
            position: relative;
            overflow: hidden;
        }

        .app-header h1 {
            color: #ffffff !important;
            font-size: 1.85rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            margin: 0;
            padding: 0;
            line-height: 1.25;
        }

        .app-header p {
            color: #cbd5e1;
            margin: 0.4rem 0 0 0;
            font-size: 0.94rem;
            line-height: 1.55;
            font-weight: 400;
        }

        /* -------------------------------------------------------------
           3. Brand & Monogram Navigation Primitives
           ------------------------------------------------------------- */
        .portal-brand {
            display: flex;
            align-items: center;
            gap: 0.85rem;
            margin-bottom: 1.25rem;
            padding-bottom: 0.85rem;
            border-bottom: 1px solid #e2e8f0;
        }

        .brand-monogram {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 2.6rem;
            height: 2.6rem;
            border-radius: 9px;
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
            color: #ffffff;
            font-weight: 800;
            font-size: 1.15rem;
            letter-spacing: -0.05em;
            box-shadow: 0 2px 8px rgba(30, 58, 138, 0.25);
        }

        .brand-title {
            font-weight: 800;
            font-size: 1.12rem;
            color: #0f172a;
            line-height: 1.2;
            letter-spacing: -0.02em;
        }

        .brand-subtitle {
            font-size: 0.74rem;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            font-weight: 600;
            margin-top: 2px;
        }

        /* -------------------------------------------------------------
           4. Sidebar Chrome
           ------------------------------------------------------------- */
        [data-testid="stSidebar"] {
            background-color: #ffffff !important;
            border-right: 1px solid #e2e8f0;
        }

        [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] > div {
            background: #f8fafc !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 10px !important;
            padding: 1.1rem !important;
            box-shadow: none !important;
        }

        /* -------------------------------------------------------------
           5. Modern Cards & Containers
           ------------------------------------------------------------- */
        div[data-testid="stVerticalBlockBorderWrapper"] > div {
            background: #ffffff !important;
            border: 1px solid rgba(226, 232, 240, 0.85) !important;
            border-radius: 14px !important;
            padding: 1.4rem 1.65rem !important;
            margin-bottom: 0.95rem;
            box-shadow: 0 1px 3px 0 rgba(15, 23, 42, 0.03), 0 4px 14px -3px rgba(15, 23, 42, 0.04);
            transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] > div:hover {
            border-color: #93c5fd !important;
            box-shadow: 0 10px 25px -4px rgba(15, 23, 42, 0.08), 0 0 0 1px rgba(59, 130, 246, 0.08);
            transform: translateY(-2px);
        }

        .content-card {
            background: #ffffff;
            border: 1px solid rgba(226, 232, 240, 0.85);
            border-radius: 14px;
            padding: 1.45rem 1.65rem;
            margin-bottom: 1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03), 0 4px 14px -3px rgba(15, 23, 42, 0.04);
            transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1);
        }

        .content-card:hover {
            border-color: #93c5fd;
            box-shadow: 0 10px 25px -4px rgba(15, 23, 42, 0.08);
            transform: translateY(-2px);
        }

        /* -------------------------------------------------------------
           6. AI Executive Summary Box - Premium Redesign
           ------------------------------------------------------------- */
        .ai-summary-container {
            background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            padding: 1.5rem 1.65rem;
            margin: 1.2rem 0;
            box-shadow: 0 4px 18px -2px rgba(15, 23, 42, 0.06);
            position: relative;
        }

        .ai-summary-box {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-left: 4px solid #2563eb;
            border-radius: 10px;
            padding: 1.35rem 1.6rem;
            margin: 1.1rem 0;
            box-shadow: 0 2px 8px -1px rgba(15, 23, 42, 0.04);
            position: relative;
        }

        .ai-summary-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.1rem;
            padding-bottom: 0.85rem;
            border-bottom: 1px solid #e2e8f0;
            flex-wrap: wrap;
            gap: 0.5rem;
        }

        .ai-summary-title {
            font-size: 1.05rem;
            font-weight: 800;
            color: #0f172a;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            letter-spacing: -0.01em;
        }

        .ai-summary-meta {
            font-size: 0.82rem;
            color: #64748b;
            margin-top: 0.2rem;
        }

        .ai-summary-badges {
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .ai-badge-model {
            background: #ecfdf5;
            color: #047857;
            font-size: 0.78rem;
            font-weight: 700;
            padding: 0.3rem 0.75rem;
            border-radius: 20px;
            border: 1px solid #a7f3d0;
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
        }

        .ai-pulse-dot {
            width: 7px;
            height: 7px;
            background-color: #10b981;
            border-radius: 50%;
            display: inline-block;
            box-shadow: 0 0 0 rgba(16, 185, 129, 0.4);
            animation: pulse-green 2s infinite;
        }

        @keyframes pulse-green {
            0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
            70% { box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
            100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
        }

        .ai-badge-secure {
            background: #eff6ff;
            color: #1d4ed8;
            font-size: 0.76rem;
            font-weight: 650;
            padding: 0.3rem 0.7rem;
            border-radius: 20px;
            border: 1px solid #bfdbfe;
        }

        .ai-summary-badge {
            background: #eff6ff;
            color: #1d4ed8;
            font-size: 0.76rem;
            font-weight: 650;
            padding: 0.25rem 0.65rem;
            border-radius: 5px;
            letter-spacing: 0.02em;
            border: 1px solid #bfdbfe;
        }

        .ai-summary-body {
            font-size: 0.93rem;
            line-height: 1.72;
            color: #1e293b;
            white-space: pre-wrap;
            font-family: inherit;
        }

        .ai-summary-sections {
            display: flex;
            flex-direction: column;
            gap: 0.85rem;
        }

        .ai-section-card {
            background: #ffffff;
            border-radius: 10px;
            padding: 0.95rem 1.15rem;
            border: 1px solid #e2e8f0;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
            transition: all 0.2s ease;
        }

        .ai-section-card:hover {
            border-color: #cbd5e1;
            box-shadow: 0 3px 8px rgba(15, 23, 42, 0.05);
            transform: translateY(-1px);
        }

        .ai-section-card.section-blue {
            border-left: 4px solid #2563eb;
            background: linear-gradient(90deg, #f8faff 0%, #ffffff 100%);
        }

        .ai-section-card.section-indigo {
            border-left: 4px solid #6366f1;
            background: linear-gradient(90deg, #fafaff 0%, #ffffff 100%);
        }

        .ai-section-card.section-purple {
            border-left: 4px solid #8b5cf6;
            background: linear-gradient(90deg, #fbfaff 0%, #ffffff 100%);
        }

        .ai-section-card.section-teal {
            border-left: 4px solid #0d9488;
            background: linear-gradient(90deg, #f7fdfc 0%, #ffffff 100%);
        }

        .ai-section-card.section-emerald {
            border-left: 4px solid #059669;
            background: linear-gradient(90deg, #f7fdf9 0%, #ffffff 100%);
        }

        .ai-section-header {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.92rem;
            font-weight: 750;
            color: #0f172a;
            margin-bottom: 0.45rem;
            letter-spacing: -0.01em;
        }

        .ai-section-content {
            font-size: 0.915rem;
            line-height: 1.65;
            color: #334155;
            padding-left: 0.2rem;
        }

        .ai-section-content ul {
            margin: 0;
            padding-left: 1.25rem;
        }

        .ai-section-content li {
            margin-bottom: 0.35rem;
        }

        .ai-tech-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
            margin-top: 0.6rem;
            padding-top: 0.5rem;
            border-top: 1px dashed #e2e8f0;
        }

        .ai-tech-pill {
            font-size: 0.76rem;
            font-weight: 600;
            padding: 0.18rem 0.55rem;
            border-radius: 6px;
            background: #f1f5f9;
            color: #475569;
            border: 1px solid #e2e8f0;
            letter-spacing: 0.02em;
        }

        .ai-summary-footer {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-top: 1.1rem;
            padding-top: 0.75rem;
            border-top: 1px solid #e2e8f0;
            font-size: 0.8rem;
            color: #64748b;
        }

        /* -------------------------------------------------------------
           7. Clean Modern Tabs
           ------------------------------------------------------------- */
        div[data-baseweb="tab-list"] {
            gap: 6px;
            border-bottom: 1px solid #e2e8f0;
            padding-bottom: 2px;
            margin-bottom: 1.4rem;
        }

        button[data-baseweb="tab"] {
            font-family: inherit !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            color: #64748b !important;
            padding: 0.65rem 1.15rem !important;
            border-radius: 8px 8px 0 0 !important;
            background: transparent !important;
            border: none !important;
            transition: all 0.16s ease !important;
        }

        button[data-baseweb="tab"]:hover {
            color: #0f172a !important;
            background: #f1f5f9 !important;
        }

        button[data-baseweb="tab"][aria-selected="true"] {
            color: #1d4ed8 !important;
            font-weight: 700 !important;
            background: #eff6ff !important;
            border-bottom: 2px solid #2563eb !important;
        }

        div[data-baseweb="tab-highlight"] {
            background-color: #2563eb !important;
            height: 2.5px !important;
            border-radius: 2px !important;
        }

        /* -------------------------------------------------------------
           8. Buttons & Interactive Controls (Sleek SaaS Styling)
           ------------------------------------------------------------- */
        .stButton button, .stDownloadButton button {
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            padding: 0.58rem 1.25rem !important;
            transition: all 0.18s cubic-bezier(0.16, 1, 0.3, 1) !important;
            border: 1px solid transparent;
            letter-spacing: 0.01em;
        }

        /* Primary Button */
        button[kind="primary"], button[kind="primaryFormSubmit"] {
            background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
            border-color: #1d4ed8 !important;
            color: #ffffff !important;
            box-shadow: 0 2px 8px rgba(37, 99, 235, 0.28) !important;
        }

        button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {
            background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%) !important;
            box-shadow: 0 6px 18px rgba(37, 99, 235, 0.38) !important;
            transform: translateY(-1px);
        }

        button[kind="primary"]:active, button[kind="primaryFormSubmit"]:active {
            transform: translateY(0);
            box-shadow: 0 2px 4px rgba(37, 99, 235, 0.2) !important;
        }

        /* Secondary Button */
        button[kind="secondary"], button[kind="secondaryFormSubmit"], .stDownloadButton button {
            background: #ffffff !important;
            border-color: #cbd5e1 !important;
            color: #1e293b !important;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04) !important;
        }

        button[kind="secondary"]:hover, button[kind="secondaryFormSubmit"]:hover, .stDownloadButton button:hover {
            background: #f8fafc !important;
            border-color: #94a3b8 !important;
            color: #0f172a !important;
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06) !important;
        }

        button:focus-visible {
            outline: 2px solid #2563eb !important;
            outline-offset: 2px !important;
        }

        /* -------------------------------------------------------------
           9. Form Inputs, Selectboxes & Textareas
           ------------------------------------------------------------- */
        div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] {
            border-radius: 9px !important;
            border-color: #cbd5e1 !important;
            background: #ffffff !important;
            transition: all 0.16s ease !important;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02) !important;
        }

        input, textarea {
            color: #0f172a !important;
            font-size: 0.92rem !important;
        }

        div[data-baseweb="input"]:focus-within, div[data-baseweb="textarea"]:focus-within {
            border-color: #2563eb !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.16) !important;
        }

        div[data-testid="stWidgetLabel"] p {
            font-size: 0.86rem !important;
            font-weight: 650 !important;
            color: #334155 !important;
            margin-bottom: 0.3rem !important;
        }

        div[data-testid="stForm"] {
            background: #ffffff !important;
            border: 1px solid rgba(226, 232, 240, 0.9) !important;
            border-radius: 14px !important;
            padding: 1.65rem !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03), 0 4px 14px -3px rgba(15, 23, 42, 0.03) !important;
        }

        /* -------------------------------------------------------------
           10. KPI Metric Tiles (Modern Typography & Elevation)
           ------------------------------------------------------------- */
        div[data-testid="stMetric"] {
            background: #ffffff !important;
            border: 1px solid rgba(226, 232, 240, 0.85) !important;
            border-radius: 14px !important;
            padding: 1.15rem 1.4rem !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03), 0 4px 12px -3px rgba(15, 23, 42, 0.03) !important;
            transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }

        div[data-testid="stMetric"]:hover {
            border-color: #93c5fd !important;
            box-shadow: 0 10px 24px -4px rgba(15, 23, 42, 0.08) !important;
            transform: translateY(-2px);
        }

        div[data-testid="stMetricLabel"] p {
            font-size: 0.76rem !important;
            font-weight: 700 !important;
            color: #64748b !important;
            text-transform: uppercase !important;
            letter-spacing: 0.06em !important;
        }

        div[data-testid="stMetricValue"] div {
            font-size: 2.1rem !important;
            font-weight: 800 !important;
            font-family: 'Outfit', 'Plus Jakarta Sans', sans-serif !important;
            color: #0f172a !important;
            letter-spacing: -0.04em !important;
        }

        .stat-card {
            background: #ffffff;
            border-radius: 12px;
            padding: 1.35rem 1.1rem;
            border: 1px solid rgba(226, 232, 240, 0.85);
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
            text-align: center;
            transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1);
        }

        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 24px -4px rgba(15, 23, 42, 0.08);
            border-color: #93c5fd;
        }

        .stat-val {
            font-size: 2.1rem;
            font-weight: 800;
            font-family: 'Outfit', 'Plus Jakarta Sans', sans-serif;
            color: #1e3a8a;
            margin: 0.2rem 0;
            line-height: 1.2;
            letter-spacing: -0.03em;
        }

        .stat-lbl {
            font-size: 0.76rem;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            font-weight: 700;
        }

        /* -------------------------------------------------------------
           11. Status Badges & Pills (Modern Rounded Aesthetics)
           ------------------------------------------------------------- */
        .badge-green {
            background-color: #dcfce7;
            color: #15803d;
            padding: 0.32rem 0.85rem;
            border-radius: 9999px;
            font-size: 0.76rem;
            font-weight: 700;
            display: inline-block;
            border: 1px solid #bbf7d0;
            letter-spacing: 0.02em;
        }

        .badge-amber {
            background-color: #fef3c7;
            color: #b45309;
            padding: 0.32rem 0.85rem;
            border-radius: 9999px;
            font-size: 0.76rem;
            font-weight: 700;
            display: inline-block;
            border: 1px solid #fde68a;
            letter-spacing: 0.02em;
        }

        .badge-red {
            background-color: #fee2e2;
            color: #b91c1c;
            padding: 0.32rem 0.85rem;
            border-radius: 9999px;
            font-size: 0.76rem;
            font-weight: 700;
            display: inline-block;
            border: 1px solid #fecaca;
            letter-spacing: 0.02em;
        }

        .badge-blue {
            background-color: #eff6ff;
            color: #1d4ed8;
            padding: 0.32rem 0.85rem;
            border-radius: 9999px;
            font-size: 0.76rem;
            font-weight: 700;
            display: inline-block;
            border: 1px solid #bfdbfe;
            letter-spacing: 0.02em;
        }

        .badge-slate {
            background-color: #f1f5f9;
            color: #475569;
            padding: 0.32rem 0.85rem;
            border-radius: 9999px;
            font-size: 0.76rem;
            font-weight: 700;
            display: inline-block;
            border: 1px solid #e2e8f0;
            letter-spacing: 0.02em;
        }

        /* -------------------------------------------------------------
           12. Expanders
           ------------------------------------------------------------- */
        div[data-testid="stExpander"] {
            border: 1px solid rgba(226, 232, 240, 0.85) !important;
            border-radius: 12px !important;
            background: #ffffff !important;
            margin-bottom: 0.7rem !important;
            overflow: hidden;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.02) !important;
        }

        div[data-testid="stExpander"] summary {
            font-weight: 650 !important;
            font-size: 0.91rem !important;
            color: #1e293b !important;
            padding: 0.85rem 1.15rem !important;
            transition: background 0.15s ease !important;
        }

        div[data-testid="stExpander"] summary:hover {
            background-color: #f8fafc !important;
            color: #0f172a !important;
        }

        /* -------------------------------------------------------------
           13. Modern File Uploader Dropzone
           ------------------------------------------------------------- */
        div[data-testid="stFileUploader"] {
            background: #ffffff;
            border: 1px solid rgba(226, 232, 240, 0.85);
            border-radius: 12px;
            padding: 1.15rem;
        }

        div[data-testid="stFileUploader"] section {
            background: #f8fafc !important;
            border: 1.5px dashed #cbd5e1 !important;
            border-radius: 10px !important;
            padding: 1.6rem !important;
            transition: all 0.2s ease !important;
        }

        div[data-testid="stFileUploader"] section:hover {
            border-color: #2563eb !important;
            background: #eff6ff !important;
        }

        /* -------------------------------------------------------------
           14. Alerts & Notifications
           ------------------------------------------------------------- */
        div[data-testid="stAlert"] {
            border-radius: 10px !important;
            font-size: 0.92rem !important;
            padding: 0.95rem 1.2rem !important;
            border: 1px solid rgba(0, 0, 0, 0.05) !important;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02) !important;
        }

        /* -------------------------------------------------------------
           15. Modern Academic SaaS Chat (Assistant & User)
           ------------------------------------------------------------- */
        div[data-testid="stChatMessage"] {
            border-radius: 12px !important;
            padding: 1.15rem 1.45rem !important;
            margin-bottom: 0.95rem !important;
            font-size: 0.935rem !important;
            line-height: 1.72 !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.02), 0 3px 10px -2px rgba(15, 23, 42, 0.03) !important;
            transition: all 0.2s ease !important;
            border: 1px solid #e2e8f0 !important;
            background: #ffffff !important;
        }

        /* User Message */
        div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]),
        div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatar"] [aria-label*="user"]),
        div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatar"] [aria-label*="person"]) {
            background: #f8fafc !important;
            border: 1px solid #e2e8f0 !important;
            border-left: 3.5px solid #2563eb !important;
            color: #0f172a !important;
        }

        /* Assistant Message */
        div[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]),
        div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatar"] [aria-label*="assistant"]),
        div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatar"] [aria-label*="school"]) {
            background: #ffffff !important;
            border: 1px solid #e2e8f0 !important;
            border-left: 3.5px solid #1e3a8a !important;
            color: #1e293b !important;
        }

        div[data-testid="stChatMessage"] [data-testid="stChatMessageAvatar"] {
            background: #f1f5f9 !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 8px !important;
            color: #1e3a8a !important;
        }

        /* Pinned Chat Input styling */
        div[data-testid="stChatInput"] {
            border-radius: 12px !important;
            background: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            box-shadow: 0 4px 16px -2px rgba(15, 23, 42, 0.06) !important;
            transition: all 0.2s ease !important;
        }

        div[data-testid="stChatInput"]:focus-within {
            border-color: #2563eb !important;
            box-shadow: 0 4px 20px -2px rgba(37, 99, 235, 0.15), 0 0 0 1px #2563eb !important;
        }

        div[data-testid="stChatInput"] textarea {
            font-size: 0.93rem !important;
            color: #0f172a !important;
        }

        div[data-testid="stChatInput"] button {
            color: #2563eb !important;
            transition: all 0.15s ease !important;
        }

        div[data-testid="stChatInput"] button:hover {
            color: #1d4ed8 !important;
            background: #eff6ff !important;
            border-radius: 6px !important;
        }

        .chat-ai {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-left: 4px solid #1e3a8a;
            padding: 1.2rem 1.45rem;
            border-radius: 12px;
            margin-bottom: 1.15rem;
            font-size: 0.93rem;
            line-height: 1.7;
            color: #1e293b;
            box-shadow: 0 2px 8px -2px rgba(15, 23, 42, 0.04);
        }

        .chat-user {
            background: #f8fafc;
            border: 1px solid #bfdbfe;
            border-left: 4px solid #2563eb;
            padding: 1.2rem 1.45rem;
            border-radius: 12px;
            margin-bottom: 1.15rem;
            font-size: 0.93rem;
            line-height: 1.7;
            color: #0f172a;
            box-shadow: 0 2px 8px -2px rgba(37, 99, 235, 0.05);
        }

        /* -------------------------------------------------------------
           17. Persistent Workspace Rail & Layout (Teacher & Student)
           ------------------------------------------------------------- */
        [data-testid="stAppViewContainer"]:has(:is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace)) {
            background: radial-gradient(circle at 15% 15%, #f1f5f9 0%, #f8fafc 45%, #f1f5f9 100%) fixed !important;
            color: #0f172a;
        }

        [data-testid="stAppViewContainer"]:has(:is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace)) [data-testid="stMainBlockContainer"] {
            max-width: 1440px;
            padding: 40px 32px 32px;
        }

        [data-testid="stAppViewContainer"]:has(:is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace)) [data-testid="stHeader"] {
            height: 40px;
            background: transparent;
        }

        [data-testid="stAppViewContainer"]:has(:is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace)) [data-testid="stSidebar"] {
            display: none !important;
        }

        [data-testid="stAppViewContainer"]:has(:is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace)) [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }

        :is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace) [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-teacher_sidebar, .st-key-student_sidebar, .st-key-admin_sidebar)) {
            align-items: flex-start;
            flex-wrap: nowrap !important;
            gap: 24px;
        }

        :is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace) [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-teacher_sidebar, .st-key-student_sidebar, .st-key-admin_sidebar)) > [data-testid="stColumn"]:has(:is(.st-key-teacher_sidebar, .st-key-student_sidebar, .st-key-admin_sidebar)) {
            flex: 0 0 240px !important;
            width: 240px !important;
            min-width: 240px !important;
            max-width: 240px !important;
            position: sticky;
            top: 40px;
        }

        :is(.st-key-teacher_workspace, .st-key-student_workspace, .st-key-admin_workspace) [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] :is(.st-key-teacher_sidebar, .st-key-student_sidebar, .st-key-admin_sidebar)) > [data-testid="stColumn"]:not(:has(:is(.st-key-teacher_sidebar, .st-key-student_sidebar, .st-key-admin_sidebar))) {
            flex: 1 1 0% !important;
            min-width: 0 !important;
        }

        :is(.st-key-teacher_sidebar, .st-key-student_sidebar, .st-key-admin_sidebar) {
            background: #ffffff;
            border: 1px solid rgba(226, 232, 240, 0.9);
            border-radius: 16px;
            padding: 24px 16px;
            box-shadow: 0 4px 24px -4px rgba(15, 23, 42, 0.06);
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) {
            padding: 16px 0 8px;
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) [data-testid="stVerticalBlock"] {
            gap: 8px;
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) button {
            width: 100%;
            min-height: 44px;
            justify-content: flex-start;
            padding: 9px 12px;
            border-radius: 8px;
            box-shadow: none !important;
            text-align: left;
            transition: all 0.16s ease !important;
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) button p {
            font-size: 13px !important;
            line-height: 1.4 !important;
            white-space: normal !important;
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) button[kind="secondary"] {
            border: 1px solid transparent !important;
            background: transparent !important;
            color: #475569 !important;
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) button[kind="secondary"]:hover {
            border-color: #e2e8f0 !important;
            background: #f8fafc !important;
            color: #1e3a8a !important;
            transform: translateX(2px);
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) button[kind="primary"],
        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) button[kind="primary"]:hover {
            border: 1px solid #bfdbfe !important;
            background: #eff6ff !important;
            color: #1d4ed8 !important;
            box-shadow: inset 3.5px 0 0 #2563eb !important;
        }

        :is(.st-key-teacher_navigation, .st-key-student_navigation, .st-key-admin_navigation) button[kind="primary"] p {
            font-weight: 650 !important;
            color: #1d4ed8 !important;
        }

        .admin-page-header {
            padding: 24px 28px;
            margin-bottom: 16px;
            background: linear-gradient(180deg, #ffffff 0%, #fafbfc 100%);
            border: 1px solid #e2e8f0;
            border-left: 4px solid #2563eb;
            border-radius: 14px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03), 0 4px 12px -2px rgba(15, 23, 42, 0.03);
            position: relative;
        }

        .admin-page-header .admin-eyebrow {
            display: inline-flex;
            align-items: center;
            padding: 3px 10px;
            border-radius: 9999px;
            background: #eff6ff;
            border: 1px solid #dbeafe;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: #1d4ed8;
            margin: 0 0 8px 0;
            text-transform: uppercase;
        }

        .admin-heading-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
        }

        .admin-heading-row h1 {
            font-size: 27px;
            line-height: 1.3;
            font-weight: 800;
            letter-spacing: -0.03em;
            color: #0f172a !important;
            margin: 4px 0 8px 0;
            padding: 0;
        }

        .admin-header-label {
            color: #64748b;
            font-size: 12px;
            font-weight: 500;
            white-space: nowrap;
        }

        .admin-page-header p {
            color: #64748b;
            margin: 0;
            font-size: 14px;
            line-height: 1.55;
        }

        .admin-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 0 0 16px;
            border-bottom: 1px solid #e2e8f0;
        }

        .admin-monogram {
            display: grid;
            place-items: center;
            width: 42px;
            height: 42px;
            flex-shrink: 0;
            border-radius: 10px;
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
            color: #ffffff;
            font-size: 17px;
            font-weight: 800;
            letter-spacing: -0.5px;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
        }

        .admin-brand strong {
            display: block;
            font-size: 16px;
            font-weight: 750;
            color: #0f172a;
            letter-spacing: -0.3px;
        }

        .admin-brand div span {
            display: block;
            color: #64748b;
            font-size: 12px;
        }

        .admin-profile {
            display: flex;
            gap: 12px;
            align-items: center;
            padding-top: 8px;
        }

        .admin-avatar {
            display: grid;
            place-items: center;
            flex-shrink: 0;
            width: 40px;
            height: 40px;
            background: #eff6ff;
            color: #1d4ed8;
            border-radius: 10px;
            font-size: 13px;
            font-weight: 800;
            border: 1px solid #bfdbfe;
        }

        .admin-profile strong {
            display: block;
            font-size: 14px;
            font-weight: 650;
            color: #0f172a;
            overflow-wrap: anywhere;
        }

        .admin-profile div .admin-status {
            display: inline-block;
            margin-top: 4px;
            padding: 2px 8px;
            border-radius: 9999px;
            background: #eff6ff;
            color: #1d4ed8;
            font-size: 11px;
            font-weight: 650;
            border: 1px solid #dbeafe;
        }

        .admin-profile-meta {
            display: grid;
            gap: 4px;
            margin: 8px 0;
            color: #64748b;
            font-size: 12px;
            overflow-wrap: anywhere;
        }
        </style>
    """, unsafe_allow_html=True)


def apply_report_review_styles():
    """
    Scoped CSS for the Lecturer Report Review & AI Summary page.
    Every selector is prefixed with .st-key-teacher_page_reports so nothing
    bleeds into other sections or the admin workspace.

    Key design decisions
    ────────────────────
    • st.container(key="rep_kpi_row")         → .st-key-rep_kpi_row
    • st.container(key="rep_selector_panel")  → .st-key-rep_selector_panel
    • st.container(key="rep_filter_row")      → .st-key-rep_filter_row
    • st.container(key="rep_nav_row")         → .st-key-rep_nav_row
    • st.container(key="rep_detail_card")     → .st-key-rep_detail_card
    These are real DOM nodes Streamlit emits, so CSS actually lands on the
    right elements.  No st.markdown("<div>") wrapper tricks.
    """
    st.markdown("""
        <style>
        /* ================================================================== */
        /*  0. Shared tokens (scoped to this page section)                    */
        /* ================================================================== */
        .st-key-teacher_page_reports {
            --rp-blue:    #2563eb;
            --rp-blue-bg: #eff6ff;
            --rp-border:  #e2e8f0;
            --rp-surface: #ffffff;
            --rp-bg:      #f8fafc;
            --rp-text:    #0f172a;
            --rp-muted:   #64748b;
            --rp-radius:  8px;
        }

        /* ================================================================== */
        /*  1. KPI row — metrics side by side, no outer card                  */
        /* ================================================================== */
        /* Strip the border-wrapper Streamlit adds around the container */
        .st-key-rep_kpi_row > [data-testid="stVerticalBlockBorderWrapper"] > div {
            border: none !important;
            box-shadow: none !important;
            padding: 0 !important;
            margin-bottom: 0 !important;
            background: transparent !important;
        }

        .st-key-rep_kpi_row [data-testid="stMetric"] {
            background: var(--rp-surface) !important;
            border: 1px solid var(--rp-border) !important;
            border-radius: var(--rp-radius) !important;
            padding: 0.85rem 1.05rem !important;
            box-shadow: none !important;
            transition: border-color 0.15s ease !important;
        }
        .st-key-rep_kpi_row [data-testid="stMetric"]:hover {
            border-color: #93c5fd !important;
        }
        .st-key-rep_kpi_row [data-testid="stMetricLabel"] p {
            font-size: 0.73rem !important;
            font-weight: 600 !important;
            color: var(--rp-muted) !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
        }
        .st-key-rep_kpi_row [data-testid="stMetricValue"] div {
            font-size: 1.7rem !important;
            font-weight: 800 !important;
            color: var(--rp-text) !important;
            letter-spacing: -0.03em !important;
        }

        /* ================================================================== */
        /*  2. Selector panel — one unified white surface                     */
        /* ================================================================== */
        .st-key-rep_selector_panel > [data-testid="stVerticalBlockBorderWrapper"] > div {
            background: var(--rp-surface) !important;
            border: 1px solid var(--rp-border) !important;
            border-radius: 10px !important;
            padding: 1rem 1.25rem 0.85rem !important;
            box-shadow: none !important;
            margin-bottom: 0 !important;
        }

        /* ── Filter sub-row: strip its own inner border ── */
        .st-key-rep_filter_row > [data-testid="stVerticalBlockBorderWrapper"] > div {
            border: none !important;
            box-shadow: none !important;
            padding: 0 !important;
            background: transparent !important;
        }

        /* Filter section label */
        .st-key-rep_filter_row .rsp-label {
            font-size: 0.70rem;
            font-weight: 700;
            color: var(--rp-muted);
            text-transform: uppercase;
            letter-spacing: 0.07em;
            margin: 0 0 0.4rem;
        }

        /* Widget labels inside filter row */
        .st-key-rep_filter_row [data-testid="stWidgetLabel"] p {
            font-size: 0.79rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
            margin-bottom: 0.15rem !important;
        }

        /* White selectboxes — no grey wash */
        .st-key-rep_filter_row [data-baseweb="select"] > div {
            background: var(--rp-surface) !important;
            border-color: #d1d5db !important;
            border-radius: 7px !important;
        }
        .st-key-rep_filter_row [data-baseweb="select"]:focus-within > div {
            border-color: var(--rp-blue) !important;
            box-shadow: 0 0 0 3px rgba(37,99,235,0.11) !important;
        }

        /* Reset button: align to dropdown bottom */
        .st-key-rep_filter_row .rsp-btn-push {
            height: 1.55rem;   /* matches label + gap above selectbox */
        }
        .st-key-rep_filter_row button[kind="secondary"] {
            border: 1px solid var(--rp-border) !important;
            background: transparent !important;
            color: var(--rp-muted) !important;
            font-size: 0.81rem !important;
            padding: 0.4rem 0.55rem !important;
            box-shadow: none !important;
        }
        .st-key-rep_filter_row button[kind="secondary"]:hover {
            border-color: #94a3b8 !important;
            background: var(--rp-bg) !important;
            color: var(--rp-text) !important;
        }

        /* Second row inside filter: tighten top gap so it sits close to row 1 */
        .st-key-rep_filter_row [data-testid="stVerticalBlock"]
            > [data-testid="stHorizontalBlock"]:nth-child(3) {
            margin-top: -0.1rem !important;
        }

        /* ── Divider between filter and nav ── */
        .st-key-rep_selector_panel .rsp-divider {
            height: 1px;
            background: var(--rp-border);
            margin: 0.75rem 0 0.65rem;
        }

        /* ── Nav header row (pure HTML): label + count ── */
        .st-key-rep_selector_panel .rsp-nav-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.55rem;
            margin-bottom: 0.45rem;
        }
        .st-key-rep_selector_panel .rsp-nav-label {
            font-size: 0.84rem;
            font-weight: 700;
            color: var(--rp-text);
        }
        .st-key-rep_selector_panel .rsp-nav-count {
            font-size: 0.75rem;
            color: var(--rp-muted);
        }
        .st-key-rep_selector_panel .rsp-nav-badge {
            font-size: 0.75rem;
            font-weight: 650;
            color: #1d4ed8;
            background: #eff6ff;
            border: 1px solid #dbeafe;
            padding: 2px 8px;
            border-radius: 9999px;
        }

        /* ── Nav row: strip inner border ── */
        .st-key-rep_nav_row > [data-testid="stVerticalBlockBorderWrapper"] > div {
            border: none !important;
            box-shadow: none !important;
            padding: 0 !important;
            background: transparent !important;
        }

        /* Selectbox inside nav row */
        .st-key-rep_nav_row [data-baseweb="select"] > div {
            background: #ffffff !important;
            border-color: #cbd5e1 !important;
            border-radius: 8px !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
            font-size: 0.90rem !important;
            font-weight: 550 !important;
            color: #0f172a !important;
        }
        .st-key-rep_nav_row [data-baseweb="select"]:focus-within > div {
            background: var(--rp-surface) !important;
            border-color: var(--rp-blue) !important;
            box-shadow: 0 0 0 3px rgba(37,99,235,0.11) !important;
        }

        /* Tùy chỉnh danh sách dropdown mở ra */
        [data-baseweb="popover"] [role="listbox"] {
            font-size: 0.88rem !important;
            font-family: inherit !important;
        }
        [data-baseweb="popover"] [role="option"] {
            padding: 9px 14px !important;
            border-bottom: 1px solid #f1f5f9 !important;
            font-weight: 500 !important;
            line-height: 1.5 !important;
        }
        [data-baseweb="popover"] [role="option"][aria-selected="true"] {
            background-color: #eff6ff !important;
            color: #1d4ed8 !important;
            font-weight: 650 !important;
        }

        /* Prev / Next buttons */
        .st-key-rep_nav_row button[kind="secondary"] {
            border: 1px solid #cbd5e1 !important;
            background: #ffffff !important;
            color: #1e293b !important;
            font-size: 0.84rem !important;
            font-weight: 600 !important;
            padding: 0.42rem 0.6rem !important;
            border-radius: 8px !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
            transition: all 0.15s ease !important;
        }
        .st-key-rep_nav_row button[kind="secondary"]:hover:not(:disabled) {
            border-color: #94a3b8 !important;
            background: #f8fafc !important;
            color: #0f172a !important;
            transform: translateY(-1px);
        }
        .st-key-rep_nav_row button:disabled {
            opacity: 0.35 !important;
        }

        /* ================================================================== */
        /*  3. Detail card                                                     */
        /* ================================================================== */
        /* The border=True container already supplies the card shell.
           We just tighten its internal spacing. */
        .st-key-rep_detail_card > [data-testid="stVerticalBlockBorderWrapper"] > div {
            padding: 1.1rem 1.35rem 1.25rem !important;
        }

        /* ── Report header block ── */
        .st-key-rep_detail_card .rd-header {
            padding-bottom: 0.1rem;
        }
        .st-key-rep_detail_card .rd-chips {
            display: flex;
            align-items: center;
            gap: 0.35rem;
            flex-wrap: wrap;
            margin-bottom: 0.38rem;
        }
        .st-key-rep_detail_card .rd-title {
            font-size: 1.13rem;
            font-weight: 750;
            color: var(--rp-text);
            letter-spacing: -0.02em;
            line-height: 1.35;
            margin: 0 0 0.32rem;
            padding: 0;
        }
        .st-key-rep_detail_card .rd-meta {
            display: flex;
            flex-wrap: wrap;
            align-items: baseline;
            gap: 0.2rem 0.45rem;
            font-size: 0.82rem;
            color: var(--rp-muted);
            line-height: 1.55;
        }
        .st-key-rep_detail_card .rd-meta strong {
            color: #1e293b;
            font-weight: 600;
        }
        .st-key-rep_detail_card .rd-meta code {
            background: #f1f5f9;
            color: #374151;
            padding: 0.03rem 0.28rem;
            border-radius: 4px;
            font-size: 0.78rem;
        }
        .st-key-rep_detail_card .rd-meta-sep {
            color: #cbd5e1;
            font-weight: 400;
        }
        /* Long file names wrap without exploding the row */
        .st-key-rep_detail_card .rd-meta-file {
            word-break: break-all;
            overflow-wrap: anywhere;
        }

        /* ── Action buttons column ── */
        .st-key-rep_detail_card [data-testid="stColumn"]:last-child
            [data-testid="stVerticalBlock"] {
            gap: 0.45rem !important;
        }
        .st-key-rep_detail_card [data-testid="stColumn"]:last-child button,
        .st-key-rep_detail_card [data-testid="stColumn"]:last-child
            .stDownloadButton button {
            font-size: 0.83rem !important;
            padding: 0.44rem 0.75rem !important;
        }

        /* ── Save-grade button: align with number input bottom ── */
        .st-key-rep_detail_card .rd-save-push {
            height: 1.55rem;
        }

        /* Tighten vertical rhythm inside the detail card */
        .st-key-rep_detail_card [data-testid="stVerticalBlock"] {
            gap: 0.6rem !important;
        }

        /* ================================================================== */
        /*  4. Global spacing between page sections                           */
        /* ================================================================== */
        /* Reduce the default gap Streamlit adds between top-level blocks
           inside the teacher page section */
        .st-key-teacher_page_reports > [data-testid="stVerticalBlock"] {
            gap: 0.75rem !important;
        }

        /* ================================================================== */
        /*  5. Teacher self-upload panel                                      */
        /* ================================================================== */
        /* Container itself — no extra wrapper border */
        .st-key-rep_teacher_upload > [data-testid="stVerticalBlockBorderWrapper"] > div {
            border: none !important;
            box-shadow: none !important;
            padding: 0 !important;
            background: transparent !important;
        }

        /* Expander shell: dashed when collapsed, solid blue when open */
        .st-key-rep_teacher_upload [data-testid="stExpander"] > details {
            background: var(--rp-surface) !important;
            border: 1.5px dashed #cbd5e1 !important;
            border-radius: 10px !important;
            box-shadow: none !important;
        }
        .st-key-rep_teacher_upload [data-testid="stExpander"] > details[open] {
            border-color: var(--rp-blue) !important;
            border-style: solid !important;
        }

        /* Collapsed title row */
        .st-key-rep_teacher_upload [data-testid="stExpander"] summary {
            font-size: 0.88rem !important;
            font-weight: 600 !important;
            color: var(--rp-text) !important;
            padding: 0.65rem 1rem !important;
        }

        /* Description text */
        .st-key-rep_teacher_upload .rtu-desc {
            font-size: 0.82rem;
            color: var(--rp-muted);
            margin: 0 0 0.75rem;
            line-height: 1.55;
        }

        /* Hint text beside disabled button */
        .st-key-rep_teacher_upload .rtu-hint {
            font-size: 0.80rem;
            color: #94a3b8;
            margin: 0;
            line-height: 2.4;
        }

        /* File uploader — compact drop zone */
        .st-key-rep_teacher_upload [data-testid="stFileUploader"] {
            padding: 0 !important;
        }
        .st-key-rep_teacher_upload [data-testid="stFileUploader"] section {
            padding: 0.65rem 1rem !important;
            border: 1px dashed #cbd5e1 !important;
            border-radius: 7px !important;
            background: var(--rp-bg) !important;
            min-height: unset !important;
        }
        .st-key-rep_teacher_upload [data-testid="stFileUploader"] section:hover {
            border-color: var(--rp-blue) !important;
            background: var(--rp-blue-bg) !important;
        }
        .st-key-rep_teacher_upload [data-testid="stFileUploaderDropzoneInstructions"] {
            font-size: 0.82rem !important;
        }

        /* Labels inside upload panel */
        .st-key-rep_teacher_upload [data-testid="stWidgetLabel"] p {
            font-size: 0.79rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
        }
        </style>
    """, unsafe_allow_html=True)
