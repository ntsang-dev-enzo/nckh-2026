"""
AI Summary Service - NCKH 2026
================================
Tự động tóm tắt báo cáo đồ án bằng mô hình AI local:
Ollama Qwen 3 14B [qwen3:14b] (GPU CUDA Acceleration).
Dự phòng ngoại tuyến: Local TextRank Engine.
Không dùng cloud API bên ngoài - Đảm bảo an toàn và bảo mật dữ liệu tuyệt đối.
Bản tóm tắt dài, chi tiết, chuyên sâu và bám sát tuyệt đối nội dung file gốc sinh viên nộp.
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


def _filter_and_extract_smart_context(extracted_text: str, max_chars: int = 36000) -> str:
    """
    Xu ly thong minh cac tinh huong tai lieu thuc te:
    1. Loc bo nhieu: muc luc (cham cham dai va so trang), danh muc bang/hinh, so trang roi rac.
    2. Mo rong do dai ngu canh toi da (len toi 36.000 ky tu) de mo hinh Qwen 3 14B nam tron ven
       chi tiet chuyen sau tu file goc ma sinh vien da nop.
    3. Trich xuat thong minh da vung neu tai lieu qua dai (Mo dau, Kien truc giua, Ket qua o cuoi).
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

    # Trich xuat phan doan chien luoc mo rong cho tai lieu rat dai:
    # Vung 1 (Mo dau, ly do, muc tieu, bai toan nghien cuu)
    zone1_budget = int(max_chars * 0.32)
    zone1 = cleaned_text[:zone1_budget].strip()

    # Vung 2 (Kien truc he thong, cong nghe va chuc nang chi tiet o giua tai lieu)
    zone2_budget = int(max_chars * 0.42)
    mid_start = int(len(cleaned_text) * 0.30)
    mid_match = re.search(
        r"(chương\s+[2-4]|kiến trúc|công nghệ|thiết kế hệ thống|chức năng|cơ sở dữ liệu|triển khai)",
        cleaned_text[mid_start:],
        re.IGNORECASE,
    )
    if mid_match:
        start_idx = mid_start + mid_match.start()
    else:
        start_idx = int(len(cleaned_text) * 0.35)
    zone2 = cleaned_text[start_idx : start_idx + zone2_budget].strip()

    # Vung 3 (Ket qua thuc nghiem, danh gia, kiem thu, ket luan o cuoi tai lieu)
    zone3_budget = int(max_chars * 0.26)
    zone3 = cleaned_text[-zone3_budget:].strip()

    return (
        f"{zone1}\n\n"
        f"[... NỘI DUNG THIẾT KẾ KIẾN TRÚC, PHÂN HỆ VÀ CÔNG NGHỆ CHÍNH TỪ FILE GỐC ...]\n\n"
        f"{zone2}\n\n"
        f"[... KẾT QUẢ ĐẠT ĐƯỢC, KIỂM THỬ THỰC TẾ & ĐÁNH GIÁ ĐỒ ÁN TỪ FILE GỐC ...]\n\n"
        f"{zone3}"
    )


_SYSTEM_PROMPT = (
    "Ban la Chuyen gia Tham dinh Hoc thuat va Phan bien Do an Tot nghiep nganh Cong nghe Thong tin.\n"
    "Nhiem vu: Doc ky toan bo noi dung bao cao goc do sinh vien nop va viet BAN TOM TAT DIEU HANH CHUYEN SAU, "
    "CHI TIET VA TOAN DIEN nhat, giup Giang vien huong dan va Hoi dong nam bat tron ven toan bo gia tri hoc thuat "
    "va ban chat ky thuat cua de tai.\n\n"
    "YEU CAU COT LOI (BAT BUOC TUAN THU):\n"
    "1. DO DAI VA DO DAY DU: Khong viet tom tat so sai. Moi muc phai la phan phan tich can ke gom 2 den 3 doan van "
    "mach lac hoac tu 8 den 15 dong, phan tich ro ban chat va nguyen ly, khong viet cat dut quang.\n"
    "2. BAM SAT 100% FILE GOC: Moi thong tin ve muc tieu, nghiep vu, danh sach module, co so du lieu, ngon ngu, "
    "framework, chi so kiem thu phai duoc trich xuat trung thuc tu file sinh vien nop. Tuyet doi khong bia dat "
    "tinh nang hay nhan xet chung chung sao rong.\n"
    "3. TRINH BAY DUNG 5 TIEU DE CHUAN SAU:\n"
    "   1. MỤC TIÊU & BỐI CẢNH ĐỀ TÀI:\n"
    "   2. NỘI DUNG & QUY TRÌNH THỰC HIỆN:\n"
    "   3. CHỨC NĂNG CHÍNH CỦA HỆ THỐNG:\n"
    "   4. CÔNG NGHỆ, KIẾN TRÚC & CƠ SỞ DỮ LIỆU:\n"
    "   5. KẾT QUẢ ĐẠT ĐƯỢC, THỰC NGHIỆM & ĐÁNH GIÁ:\n\n"
    "4. QUY CHUAN HINH THUC:\n"
    "- Tuyet doi KHONG dung emoji.\n"
    "- Tieng Viet chuan muc co dau 100%, hanh van hoc thuat nghiem tuc.\n"
    "- Giu nguyen thuat ngu tieng Anh cho cong nghe, framework, giao thuc va mo hinh."
)


def _build_prompt(extracted_text: str, file_name: str) -> str:
    smart_content = _filter_and_extract_smart_context(extracted_text, max_chars=36000)
    return (
        f"TEN TAI LIEU NOP: {file_name or 'bao_cao_do_an.docx'}\n\n"
        "NOI DUNG TOAN VAN BAO CAO TRICH XUAT TU FILE GOC:\n"
        f'''\"\"\"{smart_content}\"\"\"'''
        "\n\n---\n"
        "YEU CAU: Dua tren dung noi dung file goc o tren, hay viet BAN TOM TAT DO AN TOT NGHIEP DAI, "
        "CHI TIET VA DAY DU gom dung 5 MUC CHUYEN SAU theo cau truc sau (moi muc phan tich ro rang, day du cac khia canh):\n\n"
        "1. MỤC TIÊU & BỐI CẢNH ĐỀ TÀI:\n"
        "<Phan tich chi tiet boi canh thuc tien, tinh cap thiet, ly do chon de tai, muc tieu tong the va cac muc tieu cu the can dat duoc theo dung bao cao>\n\n"
        "2. NỘI DUNG & QUY TRÌNH THỰC HIỆN:\n"
        "<Trinh bay day du quy trinh khao sat nghiep vu, phan tich yeu cau, cac giai doan thiet ke he thong, so do kien truc va cac buoc hien thuc hoa>\n\n"
        "3. CHỨC NĂNG CHÍNH CỦA HỆ THỐNG:\n"
        "<Liet ke va phan tich chi tiet tat ca cac phan he, module tinh nang da xay dung phuc vu cho tung nhom nguoi dung (Khach hang, Nhan vien, Quan tri...), neu ro quy trinh xu ly du lieu>\n\n"
        "4. CÔNG NGHỆ, KIẾN TRÚC & CƠ SỞ DỮ LIỆU:\n"
        "<Phan tich ro kien truc tong the (Microservices/Client-Server/MVC...), toan bo ngan xep cong nghe (Backend, Frontend, Co so du lieu, Frameworks, Libraries, Mo hinh AI/ML neu co)>\n\n"
        "5. KẾT QUẢ ĐẠT ĐƯỢC, THỰC NGHIỆM & ĐÁNH GIÁ:\n"
        "<Danh gia chi tiet muc do hoan thien so voi muc tieu ban dau, ket qua thu nghiem thuc te (so luong ca test, do on dinh, toc do xu ly neu co trong bai), nhung uu diem noi bat, han che va huong phat trien tiep theo>\n\n"
        "BAN TOM TAT CHUYEN SAU:"
    )


# ---------------------------------------------------------------------------
# Backend: Mô hình AI local Ollama Qwen 3 14B (GPU CUDA)
# ---------------------------------------------------------------------------
def _call_ollama(prompt: str) -> Optional[str]:
    """Gọi mô hình AI local Ollama Qwen 3 14B với cơ chế tự động tương thích model tag."""
    base_url = getattr(config, "OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    target_model = getattr(config, "QWEN_MODEL_NAME", "qwen3:14b") or "qwen3:14b"

    try:
        import requests

        # Kiem tra nhanh may chu Ollama san sang va lay danh sach model co san
        available_models = []
        try:
            ping = requests.get(f"{base_url}/api/tags", timeout=1.0)
            if ping.status_code != 200:
                return None
            tag_data = ping.json().get("models", [])
            available_models = [m.get("name", "") for m in tag_data]
        except Exception:
            return None

        # Chon model phu hop nhat: neu target_model co thi dung, neu khong uu tien model Qwen khac
        model = target_model
        if available_models:
            exact_matches = [m for m in available_models if target_model in m or m in target_model]
            if exact_matches:
                model = exact_matches[0]
            else:
                # Tim model Qwen 14B hoac Qwen bat ky da pull
                qwen_candidates = [m for m in available_models if "qwen" in m.lower()]
                if qwen_candidates:
                    # Uu tien ban 14b neu co
                    candidates_14b = [m for m in qwen_candidates if "14b" in m.lower()]
                    model = candidates_14b[0] if candidates_14b else qwen_candidates[0]

        # Uu tien 1: Goi qua Ollama Chat API (/api/chat) kem think=False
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
                        "temperature": 0.2,
                        "num_predict": 3500,
                        "num_gpu": 99,
                        "top_p": 0.9,
                        "repeat_penalty": 1.1,
                    },
                },
                timeout=(5.0, 180.0),
            )
            if resp.status_code == 200:
                msg = resp.json().get("message", {})
                txt = msg.get("content", "").strip()
                if len(txt) > 80:
                    return _clean(txt)
        except Exception:
            pass

        # Uu tien 2: Goi truc tiep qua Ollama Generate API (/api/generate)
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
                        "num_predict": 3000,
                        "num_gpu": 99,
                        "top_p": 0.9,
                        "repeat_penalty": 1.1,
                    },
                },
                timeout=(5.0, 180.0),
            )
            if resp.status_code == 200:
                txt = resp.json().get("response", "").strip()
                if len(txt) > 80:
                    return _clean(txt)
        except Exception:
            pass

        # Uu tien 3: Du phong endpoint OpenAI-compatible /v1/chat/completions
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
                    "max_tokens": 3000,
                },
                timeout=(5.0, 180.0),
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
    Điểm vào chính - tóm tắt báo cáo đồ án chi tiết, đầy đủ, bám sát tài liệu gốc sinh viên nộp.
    Sử dụng duy nhất mô hình AI local: Ollama Qwen 3 14B (local GPU CUDA / CPU).
    """
    device_type, device_label = detect_compute_device()

    if not extracted_text or len(extracted_text.strip()) < 50:
        return (
            "BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN (DÀNH CHO GIẢNG VIÊN HƯỚNG DẪN):\n"
            f"- Tài liệu: {file_name or 'Báo cáo đồ án'}\n"
            "- Trạng thái: File chưa trích xuất được đủ văn bản để tóm tắt.\n"
            "- Khuyến nghị: Nộp file Word (.docx), PDF hoặc LibreOffice (.odt) đầy đủ nội dung."
        )

    prompt = _build_prompt(extracted_text, file_name)

    # Sử dụng mô hình AI local: Ollama Qwen 3 14B (GPU CUDA)
    result = _call_ollama(prompt)
    if result and len(result) > 80:
        return result

    # Dự phòng ngoại tuyến bằng Local TextRank Engine nếu máy chủ Ollama chưa được bật
    return _local_textrank_summary(extracted_text, file_name, device_type, device_label)


if __name__ == "__main__":
    import time
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 65)
    print("      NCKH 2026 - AI SUMMARY SERVICE (OLLAMA QWEN 3 14B)")
    print("=" * 65)

    dev_type, dev_label = detect_compute_device()
    qwen_model = getattr(config, "QWEN_MODEL_NAME", "qwen3:14b")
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
            "va trich xuat noi dung tu dong; Tom tat bao cao tu dong bang mo hinh AI Qwen 3 14B giup giang vien "
            "nam bat noi dung day du, chuyen sau; Quan ly cham diem va xuat bang tong hop ket qua ra Excel.\n\n"
            "Chuong 4: Cong nghe va kien truc su dung.\n"
            "Kien truc tong the Client-Server. Backend phat trien bang Python voi framework FastAPI "
            "hieu nang cao, co so du lieu MySQL va Qdrant Vector Database ho tro RAG. "
            "Frontend su dung Python Streamlit voi giao dien hien dai. Tinh nang tom tat va Box Chat RAG su dung "
            "mo hinh LLM Qwen 3 14B chay cuc bo tren Ollama voi tang toc GPU NVIDIA RTX qua CUDA.\n\n"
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
