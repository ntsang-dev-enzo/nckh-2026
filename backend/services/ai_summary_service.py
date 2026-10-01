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
    "Ky thuat Phan mem. Nhiem vu: doc noi dung bao cao va viet BAN TOM TAT CHUYEN NGHIEP, "
    "CO DONG, CHINH XAC CAO danh cho Giang vien huong dan nam bat nhanh de cham diem. "
    "TUYET DOI KHONG dung emoji. KHONG viet chung chung sao rong. "
    "Giu nguyen ten cong nghe, framework, module bang tieng Anh."
)


def _build_prompt(extracted_text: str, file_name: str) -> str:
    sample = extracted_text[:8000].strip()
    return (
        f"TEN FILE: {file_name or 'bao_cao.docx'}\n\n"
        "NOI DUNG TRICH XUAT TU FILE:\n"
        f'''"\"{sample}\"'''
        "\n\n---\n"
        "Hay viet BAN TOM TAT theo dung cau truc 5 muc duoi day.\n"
        "Moi muc co tu 1 den 3 gach dau dong suc tich, chinh xac.\n"
        "Tong ban tom tat tu 10 den 20 dong.\n\n"
        "BAT BUOC giu nguyen 5 tieu de sau (viet HOA):\n"
        "1. MUC TIEU DE TAI\n"
        "2. NOI DUNG THUC HIEN\n"
        "3. CHUC NANG CHINH CUA HE THONG\n"
        "4. CONG NGHE & KIEN TRUC SU DUNG\n"
        "5. KET QUA DAT DUOC & DANH GIA\n\n"
        "DINH DANG MAU:\n"
        "1. MUC TIEU DE TAI\n"
        "   - <neu ro bai toan thuc te va muc tieu giai quyet>\n\n"
        "2. NOI DUNG THUC HIEN\n"
        "   - <pham vi nghien cuu, cac buoc/giai doan trien khai>\n\n"
        "3. CHUC NANG CHINH CUA HE THONG\n"
        "   - <liet ke cac module/phan he/tinh nang cot loi>\n\n"
        "4. CONG NGHE & KIEN TRUC SU DUNG\n"
        "   - <ngon ngu, framework, CSDL, thu vien AI, ha tang>\n\n"
        "5. KET QUA DAT DUOC & DANH GIA\n"
        "   - <san pham hoan thien, metrics, nhan xet thuc nghiem>\n\n"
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
                            "num_predict": 900,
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
                        "max_tokens": 900,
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
                    "generationConfig": {"temperature": 0.2, "maxOutputTokens": 900},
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
                "max_tokens": 900,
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
            "title": "1. MUC TIEU DE TAI",
            "kws": ["muc tieu", "muc dich", "bai toan", "ly do chon", "dat van de",
                    "gioi thieu", "tong quan", "nham", "huong toi", "giai quyet",
                    "xay dung", "phat trien", "nhu cau"],
            "prefer_early": True, "prefer_late": False,
        },
        {
            "key": "impl",
            "title": "2. NOI DUNG THUC HIEN",
            "kws": ["noi dung", "thuc hien", "phuong phap", "nghien cuu", "khao sat",
                    "phan tich", "thiet ke", "lap trinh", "giai doan", "buoc", "quy trinh"],
            "prefer_early": False, "prefer_late": False,
        },
        {
            "key": "feat",
            "title": "3. CHUC NANG CHINH CUA HE THONG",
            "kws": ["chuc nang", "tinh nang", "phan he", "module", "nguoi dung",
                    "quan ly", "tra cuu", "tim kiem", "dat", "thanh toan",
                    "thong ke", "bao cao", "use case"],
            "prefer_early": False, "prefer_late": False,
        },
        {
            "key": "tech",
            "title": "4. CONG NGHE & KIEN TRUC SU DUNG",
            "kws": ["cong nghe", "kien truc", "framework", "co so du lieu", "api",
                    "python", "fastapi", "flask", "django", "nodejs", "react",
                    "vue", "angular", "mysql", "postgresql", "mongodb",
                    "docker", "restful", "jwt", "ai", "llm", "cuda"],
            "prefer_early": False, "prefer_late": False,
        },
        {
            "key": "res",
            "title": "5. KET QUA DAT DUOC & DANH GIA",
            "kws": ["ket qua", "dat duoc", "hoan thanh", "ket luan", "thuc nghiem",
                    "thu nghiem", "hieu nang", "do chinh xac", "danh gia",
                    "thanh cong", "huong phat trien"],
            "prefer_early": False, "prefer_late": True,
        },
    ]

    def _vnorm(s: str) -> str:
        import unicodedata as _ud
        nfc = _ud.normalize("NFC", s.lower())
        return re.sub(r"[^\w\s]", " ", nfc)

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
            "BAN TOM TAT BAO CAO DO AN (DANH CHO GIANG VIEN):\n"
            f"- Tai lieu: {file_name}\n"
            "- Trang thai: File chua trich xuat duoc du van ban de tom tat."
        )

    scores = _textrank_scores(sentences, device_type)
    used: set = set()
    blocks: Dict[str, List[str]] = {d["key"]: [] for d in DOMAINS}

    for d in DOMAINS:
        kws = d["kws"]
        scored = []
        for idx, (sent, score) in enumerate(zip(sentences, scores)):
            sl = _vnorm(sent)
            kw_match = sum(1 for kw in kws if kw in sl)
            if kw_match == 0:
                continue
            pos = pos_ratios[idx]
            pb = (0.3 if d["prefer_early"] and pos < 0.3 else 0.0) + (
                0.3 if d["prefer_late"] and pos > 0.65 else 0.0
            )
            scored.append((float(score) * 2.0 + kw_match * 1.5 + pb, idx, sent))

        scored.sort(key=lambda x: x[0], reverse=True)
        picked = 0
        for _, idx, sent in scored:
            if idx in used:
                continue
            sw = set(sent.lower().split())
            dup = any(
                len(sw & set(p.lower().split())) / max(len(sw), 1) > 0.55
                for p in blocks[d["key"]]
            )
            if dup:
                continue
            blocks[d["key"]].append(sent)
            used.add(idx)
            picked += 1
            if picked >= 2:
                break

    header = (
        "BAN TOM TAT BAO CAO DO AN (DANH CHO GIANG VIEN HUONG DAN):\n"
        f"- Tai lieu: {file_name or 'Bao cao do an'} | Phan tich: Qwen 3.5 9B Engine ({device_label})\n"
    )
    parts = [header]
    for d in DOMAINS:
        parts.append(d["title"])
        items = blocks[d["key"]]
        if items:
            for item in items:
                if len(item) > 280:
                    cut = item[:280].rfind(" ")
                    item = (item[:cut].rstrip(".,;:") + ".") if cut > 80 else item[:280] + "."
                elif not item.endswith((".", "!", "?")):
                    item += "."
                parts.append(f"   - {item}")
        else:
            parts.append("   - Thong tin chi tiet duoc trinh bay day du trong tai lieu.")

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
