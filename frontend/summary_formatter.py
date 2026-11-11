"""
Executive AI Summary Formatter and Presenter for Graduate Project Reports.
Transforms raw summary text into a beautifully structured, responsive UI component
tailored for faculty evaluation and grading on Streamlit.
"""

import re
import html
from typing import List, Dict, Any, Optional
import streamlit as st

# Tech stack keywords to automatically detect and highlight as badges
KNOWN_TECH_KEYWORDS = [
    "Python", "FastAPI", "Streamlit", "PostgreSQL", "MySQL", "SQLite", "MariaDB",
    "Qdrant", "Qwen 3 14B", "Qwen 3", "Qwen 14B", "Qwen 3.5 9B", "Qwen 2.5 14B", "Qwen 2.5", "Qwen", "PyTorch", "CUDA", "RTX",
    "PyMuPDF", "pdfplumber", "python-docx", "LibreOffice", "ODT", "Docker",
    "JWT", "Bcrypt", "Argon2id", "RESTful API", "REST API", "Microservices",
    "React", "Vue", "Node.js", "Express", "TypeScript", "JavaScript",
    "Tailwind", "Bootstrap", "MongoDB", "Redis", "TextRank", "RAG", "LLM", "LangChain"
]

SECTION_CONFIGS = [
    {
        "key": "objectives",
        "match": [
            "mục tiêu & bối cảnh", "mục tiêu", "muc tieu", "bối cảnh",
            "1. mục tiêu", "1. muc tieu", "1. bối cảnh",
            "1. MUC TIEU",
        ],
        "display_title": "1. MỤC TIÊU & BỐI CẢNH ĐỀ TÀI",
        "icon": ":material/track_changes:",
        "emoji_symbol": "🎯",
        "css_class": "section-blue",
        "accent": "#2563eb",
        "bg": "#f8faff",
    },
    {
        "key": "implementation",
        "match": [
            "nội dung & quy trình", "nội dung thực hiện", "nội dung", "quy trình",
            "2. nội dung", "2. noi dung", "2. quy trình",
            "2. NOI DUNG",
        ],
        "display_title": "2. NỘI DUNG & QUY TRÌNH THỰC HIỆN",
        "icon": ":material/fact_check:",
        "emoji_symbol": "📋",
        "css_class": "section-indigo",
        "accent": "#6366f1",
        "bg": "#fafaff",
    },
    {
        "key": "features",
        "match": [
            "chức năng chính", "chức năng", "tính năng", "phân hệ",
            "3. chức năng", "3. chuc nang", "3. tính năng",
            "3. CHUC NANG",
        ],
        "display_title": "3. CHỨC NĂNG CHÍNH CỦA HỆ THỐNG",
        "icon": ":material/bolt:",
        "emoji_symbol": "⚡",
        "css_class": "section-purple",
        "accent": "#8b5cf6",
        "bg": "#fbfaff",
    },
    {
        "key": "technologies",
        "match": [
            "công nghệ, kiến trúc", "công nghệ & kiến trúc", "công nghệ", "kiến trúc", "cơ sở dữ liệu",
            "4. công nghệ", "4. cong nghe", "4. kiến trúc",
            "4. CONG NGHE",
        ],
        "display_title": "4. CÔNG NGHỆ, KIẾN TRÚC & CƠ SỞ DỮ LIỆU",
        "icon": ":material/terminal:",
        "emoji_symbol": "🛠️",
        "css_class": "section-teal",
        "accent": "#0d9488",
        "bg": "#f7fdfc",
        "has_pills": True,
    },
    {
        "key": "results",
        "match": [
            "kết quả đạt được, thực nghiệm", "kết quả đạt được", "kết quả", "đánh giá", "thực nghiệm",
            "5. kết quả", "5. ket qua", "5. đánh giá", "5. thực nghiệm",
            "5. KET QUA",
        ],
        "display_title": "5. KẾT QUẢ ĐẠT ĐƯỢC, THỰC NGHIỆM & ĐÁNH GIÁ",
        "icon": ":material/emoji_events:",
        "emoji_symbol": "🏆",
        "css_class": "section-emerald",
        "accent": "#059669",
        "bg": "#f7fdf9",
    },
]


def extract_tech_tags(text: str) -> List[str]:
    """Finds known technology and framework names in text for rendering as colorful tags."""
    found = []
    text_l = f" {text.lower()} "
    for kw in KNOWN_TECH_KEYWORDS:
        # Check whole word boundary
        pattern = r"\b" + re.escape(kw.lower()) + r"\b"
        if re.search(pattern, text_l):
            found.append(kw)
    return found


def parse_summary_into_sections(raw_text: str) -> Dict[str, Any]:
    """
    Parses structured 5-section AI summary text (Vietnamese, with or without diacritics).
    Handles output from both Qwen LLM and local TextRank fallback.
    """
    import unicodedata

    def _strip_accents(s: str) -> str:
        """Convert Vietnamese accented text to unaccented for matching."""
        nfkd = unicodedata.normalize("NFKD", s)
        return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()

    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    metadata = {
        "engine": "Qwen 3.5 9B (RTX 3060 CUDA)",
        "file_name": "",
        "header_title": "BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN TỐT NGHIỆP",
    }
    sections = []

    # 1. Parse header metadata lines (first 3 lines)
    content_start_idx = 0
    for idx, l in enumerate(lines[:5]):
        l_lower = l.lower()
        # Handle both accented "tài liệu" and unaccented "tai lieu"
        is_meta = any(kw in l_lower for kw in [
            "tài liệu:", "tai lieu:", "động cơ:", "dong co:",
            "phân tích:", "phan tich:", "mô hình:"
        ])
        if is_meta:
            content_start_idx = idx + 1
            # Try extracting file name and engine
            parts = l.split("|")
            for p in parts:
                p_l = p.lower()
                if any(kw in p_l for kw in ["tài liệu:", "tai lieu:"]):
                    metadata["file_name"] = p.split(":", 1)[-1].strip()
                elif any(kw in p_l for kw in ["động cơ:", "dong co:", "phân tích:", "phan tich:"]):
                    metadata["engine"] = p.split(":", 1)[-1].strip()
            continue
        if any(l_lower.startswith(kw) for kw in ["bản tóm tắt", "ban tom tat"]):
            content_start_idx = idx + 1

    # 2. Extract sections based on headers — match both accented and unaccented
    def _match_section(line: str) -> Optional[Dict]:
        s = re.sub(r"^[\#\*\s\-]+", "", line).strip()
        plain = _strip_accents(s)

        # Ưu tiên 1: Đánh số rõ ràng: 1. / 2. / 3. / 4. / 5.
        num_match = re.match(r"^([1-5])[\.\:\)]\s*(.*)", plain)
        if num_match:
            digit = int(num_match.group(1))
            cfg_map = {1: "objectives", 2: "implementation", 3: "features", 4: "technologies", 5: "results"}
            target_key = cfg_map.get(digit)
            for cfg in SECTION_CONFIGS:
                if cfg["key"] == target_key:
                    return cfg

        # Ưu tiên 2: Dòng tiêu đề không đánh số (chỉ khớp khi có dấu : ngắn hoặc là tiêu đề markdown #)
        is_heading_format = line.startswith("#") or (":" in s and len(s) < 80) or (s.isupper() and len(s) < 60)
        if is_heading_format:
            for cfg in SECTION_CONFIGS:
                for m in cfg["match"]:
                    m_plain = _strip_accents(m)
                    if plain.startswith(m_plain) and not m_plain[0].isdigit():
                        return cfg
        return None

    current_sec_cfg = None
    current_items: List[str] = []

    def save_current_section():
        nonlocal current_sec_cfg, current_items
        if current_sec_cfg and current_items:
            combined_text = "\n\n".join(current_items)
            tags = extract_tech_tags(combined_text) if current_sec_cfg.get("has_pills") else []
            sections.append({
                "cfg": current_sec_cfg,
                "text": combined_text,
                "items": list(current_items),
                "tags": tags,
            })
        current_items = []

    for line in lines[content_start_idx:]:
        clean_l = re.sub(r"^[\#\*\s\-]+", "", line).strip()
        matched_cfg = _match_section(line)

        if matched_cfg:
            save_current_section()
            current_sec_cfg = matched_cfg
            # Nếu trên cùng dòng có nội dung sau dấu hai chấm (ví dụ: "1. MỤC TIÊU: Mục tiêu là..."), trích xuất phần nội dung
            if ":" in clean_l:
                after_colon = clean_l.split(":", 1)[-1].strip()
                if after_colon and not after_colon.startswith("(") and len(after_colon) > 10:
                    current_items.append(after_colon)
        else:
            # Đoạn văn hoặc dòng nối tiếp
            item_text = re.sub(r"^[\-\*\+•\d\.\:\)]+\s*", "", line).strip()
            if item_text and not item_text.startswith("(") and len(item_text) > 4:
                current_items.append(item_text)

    save_current_section()

    return {
        "metadata": metadata,
        "sections": sections,
        "raw_text": raw_text,
    }


def _build_inline_css() -> str:
    """Returns a <style> block with article paragraph layout (không chia ô hộp thô cứng)."""
    return (
        "<style>\n"
        ".ai-summary-container{background:#ffffff;border:1px solid #cbd5e1;border-radius:14px;padding:1.6rem 1.85rem;margin:1.2rem 0;box-shadow:0 4px 18px -2px rgba(15,23,42,.05);font-family:'Plus Jakarta Sans','Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#0f172a;}\n"
        ".ai-summary-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:1.25rem;padding-bottom:.95rem;border-bottom:1px solid #e2e8f0;flex-wrap:wrap;gap:.5rem;}\n"
        ".ai-summary-title{font-size:1.05rem;font-weight:800;color:#0f172a;display:flex;align-items:center;gap:.5rem;letter-spacing:-.01em;}\n"
        ".ai-summary-meta{font-size:.82rem;color:#64748b;margin-top:.2rem;}\n"
        ".ai-summary-badges{display:flex;align-items:center;gap:.5rem;}\n"
        ".ai-badge-model{background:#ecfdf5;color:#047857;font-size:.78rem;font-weight:700;padding:.3rem .75rem;border-radius:20px;border:1px solid #a7f3d0;display:inline-flex;align-items:center;gap:.4rem;}\n"
        ".ai-pulse-dot{width:7px;height:7px;background:#10b981;border-radius:50%;display:inline-block;animation:pulseg 2s infinite;}\n"
        "@keyframes pulseg{0%{box-shadow:0 0 0 0 rgba(16,185,129,.7);}70%{box-shadow:0 0 0 6px rgba(16,185,129,0);}100%{box-shadow:0 0 0 0 rgba(16,185,129,0);}}\n"
        ".ai-badge-secure{background:#eff6ff;color:#1d4ed8;font-size:.76rem;font-weight:650;padding:.3rem .7rem;border-radius:20px;border:1px solid #bfdbfe;}\n"
        ".ai-summary-article{display:flex;flex-direction:column;gap:1.15rem;}\n"
        ".ai-paragraph-block{padding-bottom:1.1rem;border-bottom:1px solid #f1f5f9;}\n"
        ".ai-paragraph-block:last-child{padding-bottom:0;border-bottom:none;}\n"
        ".ai-paragraph-title{font-size:.95rem;font-weight:750;color:#1e3a8a;margin-bottom:.4rem;display:flex;align-items:center;gap:.45rem;letter-spacing:-.01em;}\n"
        ".ai-paragraph-text{font-size:.935rem;line-height:1.75;color:#334155;margin:0;text-align:justify;}\n"
        ".ai-tech-pills{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.65rem;}\n"
        ".ai-tech-pill{font-size:.76rem;font-weight:600;padding:.18rem .55rem;border-radius:6px;background:#f1f5f9;color:#475569;border:1px solid #cbd5e1;letter-spacing:.02em;}\n"
        ".ai-summary-footer{display:flex;align-items:center;justify-content:space-between;margin-top:1.15rem;padding-top:.85rem;border-top:1px solid #e2e8f0;font-size:.8rem;color:#64748b;flex-wrap:wrap;gap:.5rem;}\n"
        "</style>\n"
    )


def render_ai_summary_card(raw_summary: str, file_name: str = "", report_id: Optional[int] = None):
    """
    Trình bày bản tóm tắt điều hành AI dưới dạng các đoạn văn học thuật mạch lạc (Paragraph Document),
    không chia ô hộp thô cứng, tối ưu cho Giảng viên hướng dẫn chấm điểm & thẩm định.
    """
    if not raw_summary or len(raw_summary.strip()) < 20:
        st.info("Báo cáo này chưa có bản tóm tắt nội dung AI.")
        return

    parsed = parse_summary_into_sections(raw_summary)
    sections = parsed["sections"]
    doc_name = file_name or parsed["metadata"]["file_name"] or "Báo cáo đồ án tốt nghiệp"
    engine_badge_text = "Ollama Qwen 3 14B (GPU CUDA)"

    # Dự phòng hiển thị dạng các đoạn văn nếu không trích xuất được 5 section chuẩn
    if not sections:
        clean_paragraphs = [p.strip() for p in raw_summary.split("\n\n") if p.strip()]
        paragraphs_html = "".join([f"<p class='ai-paragraph-text' style='margin-bottom: 0.8rem;'>{html.escape(p).replace('\n', '<br>')}</p>" for p in clean_paragraphs])
        _INLINE_CSS = _build_inline_css()
        fallback_html = (
            _INLINE_CSS
            + '<div class="ai-summary-container">'
            + '<div class="ai-summary-header">'
            + '<div>'
            + '<div class="ai-summary-title"><span>📋</span> BẢN TÓM TẮT ĐIỀU HÀNH BÁO CÁO ĐỒ ÁN</div>'
            + f'<div class="ai-summary-meta">Tài liệu: <b>{html.escape(doc_name)}</b> • Phân tích bởi <b>{html.escape(engine_badge_text)}</b></div>'
            + '</div>'
            + '<div class="ai-summary-badges">'
            + f'<span class="ai-badge-model"><span class="ai-pulse-dot"></span> {html.escape(engine_badge_text)}</span>'
            + '<span class="ai-badge-secure">🔒 Bảo mật GV</span>'
            + '</div>'
            + '</div>'
            + f'<div class="ai-summary-article">{paragraphs_html}</div>'
            + '<div class="ai-summary-footer">'
            + '<span>💡 Bản tóm tắt phân đoạn mạch lạc, phục vụ Giảng viên thẩm định &amp; chấm điểm đồ án</span>'
            + f'<span>{html.escape(engine_badge_text)}</span>'
            + '</div>'
            + '</div>'
        )
        if hasattr(st, "html"):
            st.html(fallback_html)
        else:
            st.markdown(fallback_html, unsafe_allow_html=True)
        return

    # Trình bày dạng các đoạn văn học thuật (Paragraph Blocks)
    sections_html = []
    for sec in sections:
        cfg = sec["cfg"]
        text_content = sec.get("text") or " ".join(sec.get("items", []))
        tags = sec.get("tags", [])

        # Thẻ tech pills nếu có
        pills_html = ""
        if tags:
            pill_spans = "".join([f"<span class='ai-tech-pill'>{html.escape(t)}</span>" for t in tags])
            pills_html = f"<div class='ai-tech-pills'>{pill_spans}</div>"

        # Đoạn văn bản chi tiết (hỗ trợ nhiều đoạn van cách nhau bằng \n\n)
        paragraphs = [p.strip() for p in text_content.split("\n\n") if p.strip()]
        p_html = "".join([f'<p class="ai-paragraph-text" style="margin-bottom: 0.6rem;">{html.escape(p)}</p>' for p in paragraphs]) if paragraphs else f'<p class="ai-paragraph-text">{html.escape(text_content)}</p>'

        block_html = (
            f'<div class="ai-paragraph-block">'
            f'<div class="ai-paragraph-title">'
            f'<span>{cfg["emoji_symbol"]}</span>'
            f'<span>{cfg["display_title"]}</span>'
            f'</div>'
            f'{p_html}'
            f'{pills_html}'
            f'</div>'
        )
        sections_html.append(block_html)

    all_sections_str = "\n".join(sections_html)
    component_html = (
        _build_inline_css()
        + '<div class="ai-summary-container">'
        + '<div class="ai-summary-header">'
        + '<div>'
        + '<div class="ai-summary-title"><span>📋</span> BẢN TÓM TẮT ĐIỀU HÀNH BÁO CÁO ĐỒ ÁN</div>'
        + f'<div class="ai-summary-meta">Tài liệu: <b>{html.escape(doc_name)}</b> • Động cơ: <b>{html.escape(engine_badge_text)}</b></div>'
        + '</div>'
        + '<div class="ai-summary-badges">'
        + f'<span class="ai-badge-model"><span class="ai-pulse-dot"></span> {html.escape(engine_badge_text)}</span>'
        + '<span class="ai-badge-secure">🔒 Bảo mật GV</span>'
        + '</div>'
        + '</div>'
        + '<div class="ai-summary-article">'
        + all_sections_str
        + '</div>'
        + '<div class="ai-summary-footer">'
        + '<span>💡 Bản tóm tắt học thuật phân đoạn mạch lạc, phục vụ Giảng viên hướng dẫn chấm điểm &amp; thẩm định đồ án</span>'
        + f'<span>{html.escape(engine_badge_text)}</span>'
        + '</div>'
        + '</div>'
    )

    if hasattr(st, "html"):
        st.html(component_html)
    else:
        st.markdown(component_html, unsafe_allow_html=True)

