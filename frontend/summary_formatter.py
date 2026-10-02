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
    "Qdrant", "Qwen 3.5 9B", "Qwen 3.5 7B", "Qwen 2.5", "Qwen", "PyTorch", "CUDA", "RTX",
    "PyMuPDF", "pdfplumber", "python-docx", "LibreOffice", "ODT", "Docker",
    "JWT", "Bcrypt", "Argon2id", "RESTful API", "REST API", "Microservices",
    "React", "Vue", "Node.js", "Express", "TypeScript", "JavaScript",
    "Tailwind", "Bootstrap", "MongoDB", "Redis", "TextRank", "RAG", "LLM"
]

SECTION_CONFIGS = [
    {
        "key": "objectives",
        "match": [
            "mục tiêu", "muc tieu",
            "1. mục tiêu", "1. muc tieu",
            "1. MUC TIEU",
        ],
        "display_title": "1. MỤC TIÊU ĐỀ TÀI",
        "icon": ":material/track_changes:",
        "emoji_symbol": "🎯",
        "css_class": "section-blue",
        "accent": "#2563eb",
        "bg": "#f8faff",
    },
    {
        "key": "implementation",
        "match": [
            "nội dung thực hiện", "nội dung", "quy trình",
            "2. nội dung", "2. noi dung",
            "2. NOI DUNG",
        ],
        "display_title": "2. NỘI DUNG THỰC HIỆN",
        "icon": ":material/fact_check:",
        "emoji_symbol": "📋",
        "css_class": "section-indigo",
        "accent": "#6366f1",
        "bg": "#fafaff",
    },
    {
        "key": "features",
        "match": [
            "chức năng chính", "chức năng", "tính năng",
            "3. chức năng", "3. chuc nang",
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
            "công nghệ", "kiến trúc",
            "4. công nghệ", "4. cong nghe",
            "4. CONG NGHE",
        ],
        "display_title": "4. CÔNG NGHỆ & KIẾN TRÚC SỬ DỤNG",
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
            "kết quả đạt được", "kết quả", "đánh giá",
            "5. kết quả", "5. ket qua",
            "5. KET QUA",
        ],
        "display_title": "5. KẾT QUẢ ĐẠT ĐƯỢC & ĐÁNH GIÁ",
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
    # Build a combined matcher: each section has its native match list
    # We also auto-add unaccented versions
    def _match_section(clean_lower: str) -> Optional[Dict]:
        plain = _strip_accents(clean_lower)
        for cfg in SECTION_CONFIGS:
            for m in cfg["match"]:
                m_plain = _strip_accents(m)
                if plain.startswith(m_plain):
                    return cfg
        return None

    current_sec_cfg = None
    current_items: List[str] = []

    def save_current_section():
        nonlocal current_sec_cfg, current_items
        if current_sec_cfg and current_items:
            combined_text = " ".join(current_items)
            tags = extract_tech_tags(combined_text) if current_sec_cfg.get("has_pills") else []
            sections.append({
                "cfg": current_sec_cfg,
                "items": list(current_items),
                "tags": tags,
            })
        current_items = []

    for line in lines[content_start_idx:]:
        clean_l = re.sub(r"^[\#\*\s\-]+", "", line).strip()
        clean_lower = clean_l.lower()

        matched_cfg = _match_section(clean_lower)

        if matched_cfg:
            save_current_section()
            current_sec_cfg = matched_cfg
            # If line has content after colon (e.g. "1. MUC TIEU: ABC"), capture ABC
            if ":" in clean_l:
                after_colon = clean_l.split(":", 1)[-1].strip()
                if after_colon and not after_colon.startswith("(") and len(after_colon) > 10:
                    current_items.append(after_colon)
        else:
            # Bullet line or continuation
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
    """Returns a <style> block with all AI summary CSS so cards render correctly
    even if apply_custom_styles() hasn't run yet (e.g. teacher rerun flows)."""
    return (
        "<style>\n"
        ".ai-summary-container{background:linear-gradient(180deg,#fff 0%,#f8fafc 100%);border:1px solid #cbd5e1;border-radius:14px;padding:1.5rem 1.65rem;margin:1.2rem 0;box-shadow:0 4px 18px -2px rgba(15,23,42,.06);font-family:'Plus Jakarta Sans','Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#0f172a;}\n"
        ".ai-summary-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:1.1rem;padding-bottom:.85rem;border-bottom:1px solid #e2e8f0;flex-wrap:wrap;gap:.5rem;}\n"
        ".ai-summary-title{font-size:1.05rem;font-weight:800;color:#0f172a;display:flex;align-items:center;gap:.5rem;letter-spacing:-.01em;}\n"
        ".ai-summary-meta{font-size:.82rem;color:#64748b;margin-top:.2rem;}\n"
        ".ai-summary-badges{display:flex;align-items:center;gap:.5rem;}\n"
        ".ai-badge-model{background:#ecfdf5;color:#047857;font-size:.78rem;font-weight:700;padding:.3rem .75rem;border-radius:20px;border:1px solid #a7f3d0;display:inline-flex;align-items:center;gap:.4rem;}\n"
        ".ai-pulse-dot{width:7px;height:7px;background:#10b981;border-radius:50%;display:inline-block;animation:pulseg 2s infinite;}\n"
        "@keyframes pulseg{0%{box-shadow:0 0 0 0 rgba(16,185,129,.7);}70%{box-shadow:0 0 0 6px rgba(16,185,129,0);}100%{box-shadow:0 0 0 0 rgba(16,185,129,0);}}\n"
        ".ai-badge-secure{background:#eff6ff;color:#1d4ed8;font-size:.76rem;font-weight:650;padding:.3rem .7rem;border-radius:20px;border:1px solid #bfdbfe;}\n"
        ".ai-summary-sections{display:flex;flex-direction:column;gap:.85rem;}\n"
        ".ai-section-card{background:#fff;border-radius:10px;padding:.95rem 1.15rem;border:1px solid #e2e8f0;box-shadow:0 1px 3px rgba(15,23,42,.03);}\n"
        ".ai-section-card.section-blue{border-left:4px solid #2563eb;background:linear-gradient(90deg,#f8faff,#fff);}\n"
        ".ai-section-card.section-indigo{border-left:4px solid #6366f1;background:linear-gradient(90deg,#fafaff,#fff);}\n"
        ".ai-section-card.section-purple{border-left:4px solid #8b5cf6;background:linear-gradient(90deg,#fbfaff,#fff);}\n"
        ".ai-section-card.section-teal{border-left:4px solid #0d9488;background:linear-gradient(90deg,#f7fdfc,#fff);}\n"
        ".ai-section-card.section-emerald{border-left:4px solid #059669;background:linear-gradient(90deg,#f7fdf9,#fff);}\n"
        ".ai-section-header{display:flex;align-items:center;gap:.5rem;font-size:.92rem;font-weight:750;color:#0f172a;margin-bottom:.45rem;letter-spacing:-.01em;}\n"
        ".ai-section-content{font-size:.915rem;line-height:1.65;color:#334155;padding-left:.2rem;}\n"
        ".ai-section-content ul{margin:0;padding-left:1.25rem;}\n"
        ".ai-section-content li{margin-bottom:.35rem;}\n"
        ".ai-tech-pills{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.6rem;padding-top:.5rem;border-top:1px dashed #e2e8f0;}\n"
        ".ai-tech-pill{font-size:.76rem;font-weight:600;padding:.18rem .55rem;border-radius:6px;background:#f1f5f9;color:#475569;border:1px solid #e2e8f0;letter-spacing:.02em;}\n"
        ".ai-summary-footer{display:flex;align-items:center;justify-content:space-between;margin-top:1.1rem;padding-top:.75rem;border-top:1px solid #e2e8f0;font-size:.8rem;color:#64748b;}\n"
        "</style>\n"
    )

def render_ai_summary_card(raw_summary: str, file_name: str = "", report_id: Optional[int] = None):
    """
    Renders the executive AI summary neatly and beautifully with card layouts,
    glowing badges, tech pills, and quick copy actions.
    """
    if not raw_summary or len(raw_summary.strip()) < 20:
        st.info("Báo cáo này chưa có bản tóm tắt nội dung AI.")
        return

    parsed = parse_summary_into_sections(raw_summary)
    sections = parsed["sections"]
    doc_name = file_name or parsed["metadata"]["file_name"] or "Báo cáo đồ án tốt nghiệp"
    engine_name = parsed["metadata"]["engine"]

    if "qwen" in engine_name.lower():
        engine_badge_text = engine_name if "9b" in engine_name.lower() else "Qwen 3.5 9B (RTX 3060)"
    elif "textrank" in engine_name.lower():
        engine_badge_text = f"TextRank NLP ({engine_name})" if ("cuda" in engine_name.lower() or "cpu" in engine_name.lower()) else "TextRank NLP Engine"
    elif "gemini" in engine_name.lower():
        engine_badge_text = "Gemini Flash AI"
    elif "openai" in engine_name.lower() or "gpt" in engine_name.lower():
        engine_badge_text = "OpenAI GPT-4o"
    else:
        engine_badge_text = engine_name or "Qwen 3.5 9B (RTX CUDA)"

    # Fallback to styled box if sections could not be cleanly extracted
    if not sections:
        safe_content = html.escape(raw_summary).replace("\n", "<br>")
        _INLINE_CSS = _build_inline_css()
        fallback_html = (
            _INLINE_CSS
            + '<div class="ai-summary-container">'
            + '<div class="ai-summary-header">'
            + '<div>'
            + '<div class="ai-summary-title"><span>✨</span> BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN</div>'
            + f'<div class="ai-summary-meta">Tài liệu: <b>{html.escape(doc_name)}</b> • Phân tích bởi <b>{html.escape(engine_badge_text)}</b></div>'
            + '</div>'
            + '<div class="ai-summary-badges">'
            + f'<span class="ai-badge-model"><span class="ai-pulse-dot"></span> {html.escape(engine_badge_text)}</span>'
            + '<span class="ai-badge-secure">🔒 Bảo mật GV</span>'
            + '</div>'
            + '</div>'
            + f'<div class="ai-summary-body" style="font-size: 0.93rem; line-height: 1.7; color: #1e293b;">{safe_content}</div>'
            + '</div>'
        )
        if hasattr(st, "html"):
            st.html(fallback_html)
        else:
            st.markdown(fallback_html, unsafe_allow_html=True)
        return

    # Render Beautiful Structured HTML Component
    sections_html = []
    for sec in sections:
        cfg = sec["cfg"]
        items = sec["items"]
        tags = sec.get("tags", [])

        # Build list items
        li_elements = "".join([f"<li>{html.escape(item)}</li>" for item in items])
        content_html = f"<ul>{li_elements}</ul>" if len(items) > 1 else f"<p style='margin: 0; padding-left: 0.2rem;'>{html.escape(items[0])}</p>"

        # Optional Tech badges
        pills_html = ""
        if tags:
            pill_spans = "".join([f"<span class='ai-tech-pill'>{html.escape(t)}</span>" for t in tags])
            pills_html = f"<div class='ai-tech-pills'>{pill_spans}</div>"

        card_html = (
            f'<div class="ai-section-card {cfg["css_class"]}">'
            f'<div class="ai-section-header">'
            f'<span>{cfg["emoji_symbol"]}</span>'
            f'<span>{cfg["display_title"]}</span>'
            f'</div>'
            f'<div class="ai-section-content">'
            f'{content_html}'
            f'{pills_html}'
            f'</div>'
            f'</div>'
        )
        sections_html.append(card_html)

    all_sections_str = "\n".join(sections_html)
    component_html = (
        _build_inline_css()
        + '<div class="ai-summary-container">'
        + '<div class="ai-summary-header">'
        + '<div>'
        + '<div class="ai-summary-title"><span>✨</span> BẢN TÓM TẮT ĐỒ ÁN TỐT NGHIỆP</div>'
        + f'<div class="ai-summary-meta">Tài liệu: <b>{html.escape(doc_name)}</b> • Phân tích bởi <b>{html.escape(engine_badge_text)}</b></div>'
        + '</div>'
        + '<div class="ai-summary-badges">'
        + f'<span class="ai-badge-model"><span class="ai-pulse-dot"></span> {html.escape(engine_badge_text)}</span>'
        + '<span class="ai-badge-secure">🔒 Bảo mật GV</span>'
        + '</div>'
        + '</div>'
        + '<div class="ai-summary-sections">'
        + all_sections_str
        + '</div>'
        + '<div class="ai-summary-footer">'
        + '<span>⚡ Bản tóm tắt súc tích, phục vụ Giảng viên hướng dẫn chấm điểm &amp; thẩm định đồ án</span>'
        + '<span>Chuẩn format 5 mục • Không emoji trong văn bản</span>'
        + '</div>'
        + '</div>'
    )

    if hasattr(st, "html"):
        st.html(component_html)
    else:
        st.markdown(component_html, unsafe_allow_html=True)

