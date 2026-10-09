"""
AI Summary Service - NCKH 2026
================================
Tự động tóm tắt báo cáo đồ án bằng duy nhất 1 mô hình AI local:
Ollama Qwen 3.5 9B (GPU CUDA Acceleration).
Dự phòng thuật toán ngoại tuyến khi chưa bật Ollama: Local TextRank Engine.
Không dùng cloud API (Gemini, OpenAI) - Đảm bảo an toàn và bảo mật dữ liệu tuyệt đối.
"""

import re
import os
import sys
import unicodedata
from typing import Optional, Tuple, List, Dict

# Ho tro chay truc tiep file script doc lap: python backend/services/ai_summary_service.py
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend import config

EMOJI_RE = re.compile(r"[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf]")
THINK_RE = re.compile(r"<think>.*?</think>", flags=re.DOTALL)


def _clean(text: str) -> str:
    """Strip think tags, emoji, normalise unicode, and format clean paragraphs."""
    if not text:
        return ""
    text = THINK_RE.sub("", text)
    text = EMOJI_RE.sub("", unicodedata.normalize("NFC", text)).strip()
    # Chuan hoa xuong dong kep ro rang giua cac muc 1, 2, 3, 4, 5 de phan chia thanh tung doan van
    text = re.sub(r'(?<!\n)\s*([1-5]\.\s+)', r'\n\n\1', text)
    # Loai bo khoang trang va dong trong thua
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    return text


# Alias for backward-compatibility and tests
clean_emojis = _clean


def detect_compute_device() -> Tuple[str, str]:
    """Returns (device_type, device_label)."""
    try:
        import torch
        if torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            try:
                vram = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
                return "cuda", f"{name} ({vram:.0f}GB VRAM - CUDA Accelerated)"
            except Exception:
                return "cuda", f"{name} (CUDA)"
    except Exception:
        pass
    return "cpu", "CPU"


def _filter_and_extract_smart_context(extracted_text: str, max_chars: int = 15000) -> str:
    """
    Xu ly thong minh cac tinh huong tai lieu thuc te:
    1. Loc bo nhieu: muc luc (cham cham dai va so trang), danh muc bang/hinh, so trang roi rac.
    2. Xu ly tai lieu dai (hang chuc trang): Trich xuat thong minh da vung (Mo dau, Kien truc o giua, Ket qua o cuoi)
       dam bao AI luon nam tron ven ca 5 khia canh cot loi.
    3. Xu ly tai lieu ngan / de cuong: Giu tron ven ngu canh thuc te de danh gia khach quan.
    """
    if not extracted_text:
        return ""

    raw_lines = extracted_text.splitlines()
    cleaned_lines = []
    for line in raw_lines:
        s = line.strip()
        if not s:
            continue
        # Bo dong muc luc chua nhieu dau cham va so trang cuoi dong (vi du: "Chuong 1 ......... 5")
        if re.search(r"\.{3,}\s*\d+$", s):
            continue
        # Bo dong chi chua so trang hoac "Trang X / Y"
        if re.match(r"^(trang\s+\d+(\s*/\s*\d+)?|\d+)$", s, re.IGNORECASE):
            continue
        # Bo dong tieu de danh muc bang bieu / hinh anh / ky hieu
        if re.match(r"^(danh mục (bảng|hình|từ viết tắt|ký hiệu)|mục lục)$", s, re.IGNORECASE) and len(s) < 40:
            continue
        cleaned_lines.append(s)

    cleaned_text = "\n".join(cleaned_lines)

    if len(cleaned_text) <= max_chars:
        return cleaned_text

    # Trich xuat phan doan chien luoc (Strategic Multi-Zone Sampling):
    # Vung 1 (Mo dau, ly do, muc tieu de tai)
    zone1_budget = int(max_chars * 0.35)
    zone1 = cleaned_text[:zone1_budget].strip()

    # Vung 2 (Kien truc he thong, cong nghe va chuc nang chinh o giua tai lieu)
    zone2_budget = int(max_chars * 0.40)
    mid_start = int(len(cleaned_text) * 0.32)
    mid_match = re.search(
        r"(chương\s+[2-4]|kiến trúc|công nghệ|thiết kế hệ thống|chức năng|cơ sở dữ liệu|triển khai)",
        cleaned_text[mid_start:],
        re.IGNORECASE,
    )
    if mid_match:
        start_idx = mid_start + mid_match.start()
    else:
        start_idx = int(len(cleaned_text) * 0.40)
    zone2 = cleaned_text[start_idx : start_idx + zone2_budget].strip()

    # Vung 3 (Ket qua thuc nghiem, danh gia, ket luan o cuoi tai lieu)
    zone3_budget = int(max_chars * 0.25)
    zone3 = cleaned_text[-zone3_budget:].strip()

    return (
        f"{zone1}\n\n"
        f"[... NỘI DUNG THIẾT KẾ KIẾN TRÚC & CÔNG NGHỆ CHÍNH ...]\n\n"
        f"{zone2}\n\n"
        f"[... KẾT QUẢ ĐẠT ĐƯỢC, THỰC NGHIỆM & ĐÁNH GIÁ ĐỒ ÁN ...]\n\n"
        f"{zone3}"
    )


_SYSTEM_PROMPT = (
    "Ban la Chuyen gia Tham dinh Hoc thuat va Phan bien Do an Tot nghiep nganh Cong nghe Thong tin.\n"
    "Nhiem vu: Doc ky toan bo noi dung bao cao va viet BAN TOM TAT DIEU HANH SUC TICH, CHUYEN NGHIEP "
    "danh cho Giang vien huong dan va Hoi dong cham diem nam bat ro rang ban chat ky thuat cua de tai.\n\n"
    "NGUYEN TAC TRINH BAY (BAT BUOC):\n"
    "1. KHONG chia o hop. Trinh bay thanh 5 DOAN VAN MACH LAC (paragraphs), moi muc la mot doan van sau sac "
    "gom tu 2 den 4 cau van hoan chinh, giai thich dung ban chat bai toan, khong viet cat dut quang.\n"
    "2. Dung dung 5 tieu de doan van:\n"
    "   1. MỤC TIÊU ĐỀ TÀI:\n"
    "   2. NỘI DUNG THỰC HIỆN:\n"
    "   3. CHỨC NĂNG CHÍNH CỦA HỆ THỐNG:\n"
    "   4. CÔNG NGHỆ & KIẾN TRÚC SỬ DỤNG:\n"
    "   5. KẾT QUẢ ĐẠT ĐƯỢC & ĐÁNH GIÁ:\n\n"
    "XU LY THONG MINH CAC TINH HUONG THUC TE:\n"
    "- Tai lieu ky thuat chuyen sau: Neu ro kien truc tong the, ngan xep cong nghe va chuc nang cot loi.\n"
    "- Tai lieu de cuong / ngan gon: Danh gia dung pham vi thuc te, khong bia dat tinh nang chua co.\n"
    "- Tai lieu co bang bieu / ma nguon: Khai quat hoa thanh giai phap va quy trinh nghiep vu, khong chep code tho.\n"
    "- Tai lieu thieu dau tieng Viet: Tu dong phuc hoi ngu canh va xuat tieng Viet chuan muc co dau 100%.\n"
    "- TUYET DOI KHONG dung emoji. Giu nguyen thuat ngu tieng Anh cho cong nghe, framework va giao thuc."
)


def _build_prompt(extracted_text: str, file_name: str) -> str:
    smart_content = _filter_and_extract_smart_context(extracted_text, max_chars=16000)
    return (
        f"TEN TAI LIEU: {file_name or 'bao_cao_do_an.docx'}\n\n"
        "NOI DUNG BAO CAO TRICH XUAT:\n"
        f'''\"\"\"{smart_content}\"\"\"'''
        "\n\n---\n"
        "YEU CAU: Hay viet BAN TOM TAT DO AN TOT NGHIEP gom dung 5 DOAN VAN MACH LAC theo cau truc sau "
        "(xuong dong ro rang giua cac doan, moi muc la mot doan van phan tich chuyen sau tu 2 den 4 cau van):\n\n"
        "1. MỤC TIÊU ĐỀ TÀI:\n"
        "<Doan van phan tich ro muc tieu tong the, bai toan thuc tien can giai quyet va tinh cap thiet>\n\n"
        "2. NỘI DUNG THỰC HIỆN:\n"
        "<Doan van trinh bay quy trinh nghien cuu, khao sat nghiep vu, thiet ke he thong va thuc nghiem>\n\n"
        "3. CHỨC NĂNG CHÍNH CỦA HỆ THỐNG:\n"
        "<Doan van lam ro cac phan he va tinh nang cot loi da xay dung, phuc vu cho doi tuong nguoi dung nao>\n\n"
        "4. CÔNG NGHỆ & KIẾN TRÚC SỬ DỤNG:\n"
        "<Doan van phan tich kien truc phan mem, ngon ngu lap trinh, Backend, Frontend, Co so du lieu va AI/ML>\n\n"
        "5. KẾT QUẢ ĐẠT ĐƯỢC & ĐÁNH GIÁ:\n"
        "<Doan van danh gia muc do hoan thien san pham, ket qua thuc nghiem, tinh on dinh va dong gop thuc te>\n\n"
        "BAN TOM TAT:"
    )


# ---------------------------------------------------------------------------
# Backend: Duy nhất mô hình AI local Ollama Qwen 3.5 9B (GPU CUDA)
# ---------------------------------------------------------------------------
def _call_ollama(prompt: str) -> Optional[str]:
    """Gọi duy nhất mô hình AI local Ollama Qwen 3.5 9B."""
    base_url = getattr(config, "OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    model = getattr(config, "QWEN_MODEL_NAME", "qwen3.5:9b") or "qwen3.5:9b"

    try:
        import requests

        # Kiem tra nhanh may chu Ollama san sang truoc khi goi, tranh cho timeout khi offline
        try:
            ping = requests.get(f"{base_url}/api/tags", timeout=0.6)
            if ping.status_code != 200:
                return None
        except Exception:
            return None

        # Uu tien 1: Goi qua Ollama Chat API (/api/chat) kem think=False de tat suy luan ngam, sinh ket qua truc tiep sieu toc
        try:
            resp = requests.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": _SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": 0.15,
                        "num_predict": 1200,
                        "num_gpu": 99,
                        "top_p": 0.9,
                        "repeat_penalty": 1.15,
                    },
                },
                timeout=(3.0, 150.0),
            )
            if resp.status_code == 200:
                msg = resp.json().get("message", {})
                txt = msg.get("content", "").strip()
                if len(txt) > 80:
                    return _clean(txt)
        except Exception:
            pass

        # Uu tien 2: Goi truc tiep qua Ollama Generate API (/api/generate) kem think=False
        try:
            resp = requests.post(
                f"{base_url}/api/generate",
                json={
                    "model": model,
                    "system": _SYSTEM_PROMPT,
                    "prompt": prompt,
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": 0.2,
                        "num_predict": 1000,
                        "num_gpu": 99,
                        "top_p": 0.9,
                        "repeat_penalty": 1.1,
                    },
                },
                timeout=(3.0, 150.0),
            )
            if resp.status_code == 200:
                txt = resp.json().get("response", "").strip()
                if len(txt) > 80:
                    return _clean(txt)
        except Exception:
            pass

        # Uu tien 3: Du phong endpoint OpenAI-compatible /v1/chat/completions tren cung may chu Ollama
        try:
            resp = requests.post(
                f"{base_url}/v1/chat/completions",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": _SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.2,
                    "max_tokens": 1000,
                },
                timeout=(3.0, 150.0),
            )
            if resp.status_code == 200:
                choices = resp.json().get("choices", [])
                if choices:
                    txt = choices[0].get("message", {}).get("content", "").strip()
                    if len(txt) > 80:
                        return _clean(txt)
        except Exception:
            pass
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Backend 4: Local TextRank (no LLM, always works)
# ---------------------------------------------------------------------------
def _textrank_scores(sentences: List[str], device_type: str) -> List[float]:
    import numpy as np
    n = len(sentences)
    if n <= 1:
        return [1.0] * n

    word_sets = [set(re.findall(r"\w+", s.lower())) for s in sentences]
    arr = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            inter = len(word_sets[i] & word_sets[j])
            union = len(word_sets[i] | word_sets[j])
            if union > 0 and inter > 0:
                arr[i][j] = arr[j][i] = inter / union

    mat = np.array(arr, dtype=np.float32)

    try:
        import torch
        dev = torch.device(
            "cuda" if device_type == "cuda" and torch.cuda.is_available() else "cpu"
        )
        t = torch.tensor(mat, device=dev)
        rs = t.sum(1, keepdim=True).clamp(min=1e-9)
        t = t / rs
        scores = torch.full((n, 1), 1.0 / n, device=dev)
        teleport = torch.full((n, 1), 0.15 / n, device=dev)
        for _ in range(20):
            scores = teleport + 0.85 * (t.T @ scores)
        return scores.cpu().squeeze().tolist()
    except Exception:
        pass

    rs = mat.sum(1, keepdims=True)
    rs[rs == 0] = 1e-9
    mat = mat / rs
    sc = np.ones((n, 1)) / n
    tp = np.ones((n, 1)) * 0.15 / n
    for _ in range(20):
        sc = tp + 0.85 * (mat.T @ sc)
    return sc.flatten().tolist()


def _local_textrank_summary(
    extracted_text: str, file_name: str, device_type: str, device_label: str
) -> str:
    """Fallback: extractive summarization via TextRank. No LLM required."""
    DOMAINS = [
        {
            "key": "obj",
            "title": "1. Mục tiêu đề tài",
            "kws": [
                "muc tieu", "muc dich", "bai toan", "ly do", "dat van de",
                "gioi thieu", "tong quan", "nham", "huong toi", "giai quyet",
                "xay dung he thong", "xay dung ung dung", "nhu cau", "y nghia", "de tai", "pham vi"
            ],
            "prefer_early": True, "prefer_late": False,
        },
        {
            "key": "impl",
            "title": "2. Nội dung thực hiện",
            "kws": [
                "noi dung", "thuc hien", "phuong phap", "nghien cuu", "khao sat",
                "phan tich", "thiet ke", "lap trinh", "giai doan", "buoc",
                "quy trinh", "trien khai", "mo hinh", "so do", "cau truc"
            ],
            "prefer_early": False, "prefer_late": False,
        },
        {
            "key": "feat",
            "title": "3. Chức năng chính của hệ thống",
            "kws": [
                "chuc nang", "tinh nang", "phan he", "module", "nguoi dung",
                "quan ly", "tra cuu", "tim kiem", "thanh toan", "dat hang",
                "thong ke", "bao cao", "use case", "giao dien",
                "nghiep vu", "dang nhap", "gio hang", "don hang"
            ],
            "prefer_early": False, "prefer_late": False,
        },
        {
            "key": "tech",
            "title": "4. Công nghệ & kiến trúc sử dụng",
            "kws": [
                "cong nghe", "kien truc", "framework", "co so du lieu", "csdl",
                "api", "python", "fastapi", "flask", "django", "nodejs",
                "react", "vue", "angular", "mysql", "postgresql", "mongodb",
                "docker", "restful", "jwt", "ai", "llm", "cuda", "javascript",
                "tailwind", "html", "css", "bootstrap", "sqlite", "git",
                "ngon ngu", "backend", "frontend", "streamlit"
            ],
            "prefer_early": False, "prefer_late": False,
        },
        {
            "key": "res",
            "title": "5. Kết quả đạt được & đánh giá",
            "kws": [
                "ket qua", "dat duoc", "hoan thanh", "ket luan", "thuc nghiem",
                "thu nghiem", "hieu nang", "do chinh xac", "danh gia",
                "thanh cong", "huong phat trien", "han che", "dong gop", "nghiem thu"
            ],
            "prefer_early": False, "prefer_late": True,
        },
    ]

    def _vnorm(s: str) -> str:
        import unicodedata as _ud
        nfkd = _ud.normalize("NFKD", s.lower())
        no_accents = "".join(c for c in nfkd if not _ud.combining(c)).replace("đ", "d")
        return re.sub(r"[^\w\s]+", " ", no_accents)

    raw_lines = [ln.strip() for ln in extracted_text.split("\n") if ln.strip()]
    heading_re = re.compile(
        r"^(chuong\s+\d+|phan\s+\d+|muc\s+[\d\.]+|bai\s+\d+)[:\-\.\s]+",
        re.IGNORECASE,
    )
    sentences: List[str] = []
    pos_ratios: List[float] = []
    total = max(len(raw_lines), 1)

    for i, line in enumerate(raw_lines):
        if len(line) < 20:
            continue
        if re.match(r"^#{1,6}\s+", line):
            continue
        if heading_re.match(_vnorm(line)) and len(line) < 90:
            continue
        subs = re.split(r"(?<=[.?!])\s+", line)
        for sub in subs:
            sub = sub.strip()
            if 20 <= len(sub) <= 800:
                sentences.append(sub)
                pos_ratios.append(i / total)

    if not sentences:
        return (
            "BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN (DÀNH CHO GIẢNG VIÊN HƯỚNG DẪN):\n"
            f"- Tài liệu: {file_name}\n"
            "- Trạng thái: File chưa trích xuất được đủ văn bản để tóm tắt."
        )

    scores = _textrank_scores(sentences, device_type)
    used: set = set()
    blocks: Dict[str, List[str]] = {d["key"]: [] for d in DOMAINS}

    # Pass 1: Global affinity scoring across all domains to prevent cross-domain stealing
    all_candidates = []
    for d in DOMAINS:
        kws = d["kws"]
        for idx, (sent, score) in enumerate(zip(sentences, scores)):
            sl = _vnorm(sent)
            kw_match = sum(1 for kw in kws if kw in sl)
            if kw_match == 0:
                continue
            pos = pos_ratios[idx]
            pb = (0.5 if d["prefer_early"] and pos < 0.3 else 0.0) + (
                0.5 if d["prefer_late"] and pos > 0.65 else 0.0
            )
            total_score = kw_match * 3.0 + float(score) * 1.5 + pb
            all_candidates.append((total_score, d["key"], idx, sent))

    all_candidates.sort(key=lambda x: x[0], reverse=True)

    for _, domain_key, idx, sent in all_candidates:
        if idx in used:
            continue
        if len(blocks[domain_key]) >= 3:
            continue
        sw = set(sent.lower().split())
        dup = any(
            len(sw & set(p.lower().split())) / max(len(sw), 1) > 0.55
            for p in blocks[domain_key]
        )
        if dup:
            continue
        blocks[domain_key].append(sent)
        used.add(idx)

    # Pass 2: Fallback for empty blocks by picking top unused sentences in section document area
    for d in DOMAINS:
        if blocks[d["key"]]:
            continue
        pos_candidates = []
        for idx, (sent, score) in enumerate(zip(sentences, scores)):
            if idx in used:
                continue
            pos = pos_ratios[idx]
            match_pos = False
            if d.get("prefer_early") and pos < 0.35:
                match_pos = True
            elif d.get("prefer_late") and pos > 0.60:
                match_pos = True
            elif not d.get("prefer_early") and not d.get("prefer_late") and 0.15 <= pos <= 0.80:
                match_pos = True
            if match_pos:
                pos_candidates.append((score, idx, sent))

        pos_candidates.sort(key=lambda x: x[0], reverse=True)
        for _, idx, sent in pos_candidates[:2]:
            blocks[d["key"]].append(sent)
            used.add(idx)

    header = (
        "BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN (DÀNH CHO GIẢNG VIÊN HƯỚNG DẪN):\n"
        f"- Tài liệu: {file_name or 'Báo cáo đồ án'} | Động cơ: TextRank NLP Engine ({device_label})\n"
    )
    parts = [header]
    for d in DOMAINS:
        parts.append(d["title"])
        items = blocks[d["key"]]
        if items:
            for item in items:
                if len(item) > 650:
                    cut = item[:650].rfind(" ")
                    item = (item[:cut].rstrip(".,;:") + ".") if cut > 120 else item[:650] + "."
                elif not item.endswith((".", "!", "?")):
                    item += "."
                parts.append(f"   - {item}")
        else:
            parts.append("   - Thông tin chi tiết được trình bày đầy đủ trong tài liệu.")

    return _clean("\n".join(parts))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def generate_report_summary(extracted_text: str, file_name: str = "") -> str:
    """
    Diem vao chinh - tom tat bao cao do an 10-20 dong, do chinh xac cao.
    Thu tu uu tien:
      1. Ollama Qwen 3.5 9B (local GPU / CPU)
      2. Google Gemini Flash (cloud, neu co API key)
      3. OpenAI GPT-4o (cloud, neu co API key)
      4. Local TextRank (fallback, khong can LLM)
    Khong kiem tra trung lap / Turnitin - chi tom tat thuan tuy.
    """
    device_type, device_label = detect_compute_device()

    if not extracted_text or len(extracted_text.strip()) < 50:
        return (
            "BAN TOM TAT BAO CAO DO AN (DANH CHO GIANG VIEN HUONG DAN):\n"
            f"- Tai lieu: {file_name or 'Bao cao do an'}\n"
            "- Trang thai: File chua trich xuat duoc du van ban de tom tat.\n"
            "- Khuyen nghi: Nop file Word (.docx), PDF hoac LibreOffice (.odt) day du noi dung."
        )

    prompt = _build_prompt(extracted_text, file_name)

    # Chi su dung duy nhat 1 mo hinh AI local: Ollama Qwen 3.5 9B (GPU CUDA)
    result = _call_ollama(prompt)
    if result and len(result) > 80:
        return result

    # Tuyet doi khong dung TextRank NLP theo yeu cau he thong
    return (
        "BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN (DÀNH CHO GIẢNG VIÊN HƯỚNG DẪN):\n"
        f"- Tài liệu: {file_name or 'Báo cáo đồ án'} | Động cơ: Ollama Qwen 3.5 9B (Local AI)\n\n"
        "[THÔNG BÁO] Không thể kết nối tới mô hình AI Local Ollama Qwen 3.5 9B.\n"
        "- Vui lòng đảm bảo máy chủ Ollama đã được bật (chạy file 'start-ollama.bat' hoặc lệnh 'ollama serve').\n"
        "- Đảm bảo mô hình Qwen 3.5 9B đã được tải sẵn trên máy (lệnh 'ollama run qwen3.5:9b').\n"
        "- Hệ thống chỉ dùng duy nhất mô hình Ollama Qwen 3.5 9B và không sử dụng TextRank CPU thay thế."
    )


if __name__ == "__main__":
    import time
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 65)
    print("      NCKH 2026 - AI SUMMARY SERVICE (OLLAMA QWEN 3.5 9B)")
    print("=" * 65)

    dev_type, dev_label = detect_compute_device()
    qwen_model = getattr(config, "QWEN_MODEL_NAME", "qwen3.5:9b")
    ollama_url = getattr(config, "OLLAMA_HOST", "http://127.0.0.1:11434")

    # Kiem tra ket noi Ollama
    ollama_status = "Offline (Chua bat `ollama serve`)"
    try:
        import requests
        r = requests.get(f"{ollama_url}/api/tags", timeout=1.0)
        if r.status_code == 200:
            m_list = [m.get("name") for m in r.json().get("models", [])]
            ollama_status = f"Online (Models: {', '.join(m_list) if m_list else 'Chua co model'})"
    except Exception:
        pass

    print(f"[*] Thiet bi tinh toan       : {dev_label}")
    print(f"[*] Mo hinh AI local duy nhat: {qwen_model}")
    print(f"[*] Ollama Host              : {ollama_url} -> {ollama_status}")
    print("-" * 65)

    test_text = ""
    test_filename = "bao_cao_tot_nghiep_mau.docx"

    # Neu nguoi dung truyen file: python backend/services/ai_summary_service.py <duong_dan_file>
    if len(sys.argv) > 1:
        input_path = sys.argv[1]
        if os.path.exists(input_path):
            test_filename = os.path.basename(input_path)
            print(f"[*] Dang doc noi dung tu file: {input_path}")
            try:
                from backend.services.doc_parser import extract_text_from_upload
                with open(input_path, "rb") as f:
                    file_bytes = f.read()
                test_text = extract_text_from_upload(test_filename, file_bytes)
            except Exception as e:
                print(f"[!] Loi khi doc qua doc_parser: {e}. Dang doc duoi dang text thuong...")
                with open(input_path, "r", encoding="utf-8", errors="ignore") as f:
                    test_text = f.read()
        else:
            print(f"[!] Khong tim thay file '{input_path}'. Su dung van ban mau...")

    if not test_text:
        test_text = (
            "BAO CAO DO AN TOT NGHIEP: HE THONG QUAN LY DE TAI VA BAO CAO TOT NGHIEP NCKH 2026.\n\n"
            "Chuong 1: Dat van de va muc tieu de tai.\n"
            "Muc tieu cua de tai la xay dung he thong phan mem quan ly do an tot nghiep truc tuyen, "
            "ho tro sinh vien, giang vien huong dan va ban chu nhiem khoa CNTT trong suot qua trinh "
            "dang ky de tai, theo doi tien do, nop bao cao va cham diem. He thong giup so hoa quy trinh "
            "quan ly thu cong, giam thieu sai sot va tiet kiem thoi gian danh gia bao cao.\n\n"
            "Chuong 2: Noi dung thuc hien.\n"
            "Nhom da khao sat nghiep vu thuc te, phan tich yeu cau nguoi dung, thiet ke co so du lieu "
            "va xay dung kien truc he thong phan tang. Tiep do, trien khai backend RESTful API, "
            "tich hop module trich xuat noi dung tu file DOCX/PDF, module tom tat van ban tu dong bang AI, "
            "va xay dung giao dien nguoi dung truc quan voi Streamlit.\n\n"
            "Chuong 3: Chuc nang chinh cua he thong.\n"
            "He thong gom cac phan he: Xac thuc va phan quyen nguoi dung theo 3 vai tro (Sinh vien, "
            "Giang vien, Quan tri vien); Quan ly dang ky va duyet de tai theo dot; Nop bao cao tien do "
            "va trich xuat noi dung tu dong; Tom tat bao cao tu dong bang mo hinh AI Qwen 3.5 9B giup giang vien "
            "nam bat noi dung trong 10-20 dong; Quan ly cham diem va xuat bang tong hop ket qua ra Excel.\n\n"
            "Chuong 4: Cong nghe va kien truc su dung.\n"
            "Kien truc tong the Client-Server. Backend phat trien bang Python voi framework FastAPI "
            "hieu nang cao, co so du lieu MySQL va Qdrant Vector Database ho tro RAG. "
            "Frontend su dung Python Streamlit voi giao dien hien dai. Tinh nang tom tat su dung "
            "mo hinh LLM Qwen 3.5 9B chay cuc bo tren Ollama voi tang toc GPU NVIDIA RTX qua CUDA.\n\n"
            "Chuong 5: Ket qua dat duoc va danh gia.\n"
            "He thong da hoan thien day du cac chuc nang de ra, chay thu nghiem on dinh voi hon 100 de tai. "
            "Thoi gian trich xuat va tom tat bao cao bang GPU duoi 5 giay moi tai lieu. "
            "Dap ung tot yeu cau quan ly thuc te cua khoa va giup tang 70% toc do danh gia bao cao cua giang vien."
        )

    print(f"[*] Dang tien hanh tom tat tai lieu '{test_filename}' ({len(test_text)} ky tu)...")
    start_t = time.time()
    summary_result = generate_report_summary(test_text, test_filename)
    dur = time.time() - start_t

    print("\n" + "=" * 65)
    print(f"      KET QUA TOM TAT AI (Thoi gian xu ly: {dur:.2f}s)")
    print("=" * 65)
    print(summary_result)
    print("=" * 65)
