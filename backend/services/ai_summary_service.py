"""
AI Summary Service - NCKH 2026
================================
Tu dong tom tat bao cao do an 10-20 dong bang Qwen 3.5 9B (Ollama/GPU).
Fallback: Gemini Flash -> OpenAI GPT-4o -> Local TextRank.
Khong kiem tra trung lap - chi tom tat thuan tuy, do chinh xac cao.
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


def _clean(text: str) -> str:
    """Strip emoji & normalise unicode."""
    if not text:
        return ""
    return EMOJI_RE.sub("", unicodedata.normalize("NFC", text)).strip()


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


_SYSTEM_PROMPT = (
    "Ban la chuyen gia tham dinh bao cao do an tot nghiep nganh Cong nghe Thong tin / "
    "Ky thuat Phan mem. Nhiem vu: doc ky noi dung bao cao va viet BAN TOM TAT CHI TIET, "
    "CHUYEN NGHIEP, DIEN DAT DAY DU Y NGHIA VA BAN CHAT DE TAI danh cho Giang vien huong dan nam bat tuong tan de cham diem. "
    "Trinh bay theo tung doan van hoac cac y phan tich sau, ro rang, du dai de dien dat tron ven noi dung "
    "(moi muc phan tich day du tu 2 den 3 y ro rang, giai thich chi tiet bieu mau, kien truc, nghiep vu va cong nghe, "
    "tuyet doi khong viet ngan cut lun hay so sai). "
    "TUYET DOI KHONG dung emoji. KHONG viet chung chung sao rong. "
    "Giu nguyen ten cong nghe, framework, module bang tieng Anh."
)


def _build_prompt(extracted_text: str, file_name: str) -> str:
    sample = extracted_text[:14000].strip()
    return (
        f"TEN FILE: {file_name or 'bao_cao.docx'}\n\n"
        "NOI DUNG TRICH XUAT TU FILE:\n"
        f'''"\"{sample}\"'''
        "\n\n---\n"
        "Hay viet BAN TOM TAT BAO CAO DO AN CHI TIET theo dung cau truc 5 muc duoi day.\n"
        "YEU CAU QUAN TRONG: Tom tat thanh cac doan van hoac cac y phan tich DU DAI DE DIEN DAT TRON VEN VA DAY DU Y "
        "(moi muc trinh bay tu 2 den 3 y phan tich sau, giai thich ro rang bai toan, phuong phap, chuc nang, kien truc va ket qua, "
        "tuyet doi khong viet ngan cut lun 1 cau).\n\n"
        "BAT BUOC giu nguyen 5 tieu de sau (viet HOA):\n"
        "1. MỤC TIÊU ĐỀ TÀI\n"
        "2. NỘI DUNG THỰC HIỆN\n"
        "3. CHỨC NĂNG CHÍNH CỦA HỆ THỐNG\n"
        "4. CÔNG NGHỆ & KIẾN TRÚC SỬ DỤNG\n"
        "5. KẾT QUẢ ĐẠT ĐƯỢC & ĐÁNH GIÁ\n\n"
        "DINH DANG MAU:\n"
        "1. MỤC TIÊU ĐỀ TÀI\n"
        "   - <Phan tich chi tiet boi canh thuc tien, tinh cap thiet va muc tieu tong the ma de tai huong toi giai quyet>\n"
        "   - <Pham vi nghien cuu, doi tuong su dung va gia tri thuc tien dem lai>\n\n"
        "2. NỘI DUNG THỰC HIỆN\n"
        "   - <Quy trinh nghien cuu, cac giai doan khao sat, thiet ke he thong va mo hinh hoa nghiep vu>\n"
        "   - <Phuong phap luan, cac buoc xay dung va thu nghiem giai phap>\n\n"
        "3. CHỨC NĂNG CHÍNH CỦA HỆ THỐNG\n"
        "   - <Mo ta chi tiet cac phan he cot loi, luong nghiep vu xu ly va tinh nang trong tam cua he thong>\n"
        "   - <Cac chuc nang ho tro nguoi dung, tu dong hoa va quan tri>\n\n"
        "4. CÔNG NGHỆ & KIẾN TRÚC SỬ DỤNG\n"
        "   - <Kien truc he thong tong the, ngon ngu lap trinh, cac framework Backend va Frontend duoc ap dung>\n"
        "   - <He quan tri co so du lieu, thu vien AI/NLP/Vector, bao mat va co che trien khai>\n\n"
        "5. KẾT QUẢ ĐẠT ĐƯỢC & ĐÁNH GIÁ\n"
        "   - <Cac san pham cu the da hoan thanh, do dap ung yeu cau ban dau va ket qua danh gia thuc nghiem>\n"
        "   - <Dong gop thuc tien, uu diem noi bat va nhung han che cung huong phat trien tiep theo>\n\n"
        "BAN TOM TAT:"
    )


# ---------------------------------------------------------------------------
# Backend 1: Ollama Qwen 3.5 9B (local GPU)
# ---------------------------------------------------------------------------
def _call_ollama(prompt: str) -> Optional[str]:
    base_url = getattr(config, "OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    preferred = getattr(config, "QWEN_MODEL_NAME", "qwen3.5:9b")
    candidates_raw = [preferred, "qwen3.5:9b", "qwen3.5:7b", "qwen3.5",
                      "qwen2.5:9b", "qwen2.5:7b", "qwen2.5"]
    seen: set = set()
    candidates = [m for m in candidates_raw if not (m in seen or seen.add(m))]

    try:
        import requests

        # Attempt 1: Ollama /api/generate (native)
        for model in candidates:
            try:
                resp = requests.post(
                    f"{base_url}/api/generate",
                    json={
                        "model": model,
                        "system": _SYSTEM_PROMPT,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.2,
                            "num_predict": 1600,
                            "num_gpu": 99,
                            "top_p": 0.9,
                            "repeat_penalty": 1.1,
                        },
                    },
                    timeout=(1.0, 60.0),
                )
                if resp.status_code == 200:
                    txt = resp.json().get("response", "").strip()
                    if len(txt) > 100:
                        return _clean(txt)
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                break
            except Exception:
                continue

        # Attempt 2: OpenAI-compatible /v1/chat/completions (vLLM / LM Studio)
        for port in [11434, 8000, 1234, 5000]:
            try:
                resp = requests.post(
                    f"http://127.0.0.1:{port}/v1/chat/completions",
                    json={
                        "model": preferred,
                        "messages": [
                            {"role": "system", "content": _SYSTEM_PROMPT},
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.2,
                        "max_tokens": 1600,
                    },
                    timeout=(0.5, 45.0),
                )
                if resp.status_code == 200:
                    choices = resp.json().get("choices", [])
                    if choices:
                        txt = choices[0].get("message", {}).get("content", "").strip()
                        if len(txt) > 100:
                            return _clean(txt)
            except Exception:
                pass
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Backend 2: Google Gemini (cloud fallback)
# ---------------------------------------------------------------------------
def _call_gemini(prompt: str) -> Optional[str]:
    if not getattr(config, "GEMINI_API_KEY", ""):
        return None
    import requests
    full_prompt = _SYSTEM_PROMPT + "\n\n" + prompt
    for model in ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"]:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={config.GEMINI_API_KEY}"
            )
            resp = requests.post(
                url,
                json={
                    "contents": [{"parts": [{"text": full_prompt}]}],
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1600},
                },
                timeout=20,
            )
            if resp.status_code == 200:
                cands = resp.json().get("candidates", [])
                if cands:
                    parts = cands[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        txt = parts[0]["text"].strip()
                        if len(txt) > 100:
                            return _clean(txt)
        except Exception:
            continue
    return None


# ---------------------------------------------------------------------------
# Backend 3: OpenAI GPT-4o (cloud fallback)
# ---------------------------------------------------------------------------
def _call_openai(prompt: str) -> Optional[str]:
    if not getattr(config, "OPENAI_API_KEY", ""):
        return None
    try:
        import requests
        model = os.getenv("OPENAI_SUMMARY_MODEL", "gpt-4o")
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {config.OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 1600,
            },
            timeout=25,
        )
        if resp.status_code == 200:
            choices = resp.json().get("choices", [])
            if choices:
                txt = choices[0].get("message", {}).get("content", "").strip()
                if len(txt) > 100:
                    return _clean(txt)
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

    result = _call_ollama(prompt)
    if result and len(result) > 100:
        return result

    result = _call_gemini(prompt)
    if result and len(result) > 100:
        return result

    result = _call_openai(prompt)
    if result and len(result) > 100:
        return result

    return _local_textrank_summary(extracted_text, file_name, device_type, device_label)


if __name__ == "__main__":
    import time

    print("=" * 65)
    print("      NCKH 2026 - AI SUMMARY SERVICE TEST BENCH")
    print("=" * 65)

    dev_type, dev_label = detect_compute_device()
    qwen_model = getattr(config, "QWEN_MODEL_NAME", "qwen3.5:9b")
    ollama_url = getattr(config, "OLLAMA_HOST", "http://127.0.0.1:11434")
    gemini_key = getattr(config, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    openai_key = getattr(config, "OPENAI_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")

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

    print(f"[*] Thiet bi tinh toan: {dev_label}")
    print(f"[*] Mo hinh uu tien   : {qwen_model}")
    print(f"[*] Ollama Host       : {ollama_url} -> {ollama_status}")
    print(f"[*] Gemini Fallback   : {'Da cau hinh' if gemini_key else 'Chua cau hinh (None)'}")
    print(f"[*] OpenAI Fallback   : {'Da cau hinh' if openai_key else 'Chua cau hinh (None)'}")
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
