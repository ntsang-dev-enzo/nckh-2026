import re
import os
import unicodedata
from typing import Optional, Tuple, List, Dict
import numpy as np
from backend import config

EMOJI_REGEX = re.compile(r"[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf]")

def clean_emojis(text: str) -> str:
    """Removes all emoji characters from text."""
    if not text:
        return ""
    return EMOJI_REGEX.sub("", text)

def detect_compute_device() -> Tuple[str, str]:
    """
    Detects whether GPU/CUDA is available for local AI computation,
    otherwise falls back to CPU.
    Returns (device_type, device_name) e.g. ('cuda', 'NVIDIA GeForce RTX 3060 Mobile') or ('cpu', 'CPU').
    """
    # 1. PyTorch CUDA check
    try:
        import torch
        if torch.cuda.is_available():
            dev_name = torch.cuda.get_device_name(0)
            return "cuda", f"GPU ({dev_name})"
    except Exception:
        pass

    # 2. Linux PCI device check for NVIDIA / AMD GPU hardware presence
    try:
        import subprocess
        p = subprocess.run(["lspci"], capture_output=True, text=True, timeout=2)
        for line in p.stdout.splitlines():
            line_l = line.lower()
            if ("vga" in line_l or "3d" in line_l) and ("nvidia" in line_l or "geforce" in line_l or "radeon" in line_l):
                gpu_name = line.split(":", 2)[-1].strip()
                # Hardware present, runs with CPU vectorization or CUDA if driver activated
                return "cpu", f"CPU (GPU Hardware: {gpu_name[:35]})"
    except Exception:
        pass

    return "cpu", "CPU"

def _call_gemini_api(prompt: str) -> Optional[str]:
    """Attempts to call Google Gemini API if key is available."""
    if not config.GEMINI_API_KEY:
        return None
    try:
        import requests
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={config.GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 1000
            }
        }
        res = requests.post(url, json=payload, timeout=15)
        if res.status_code == 200:
            data = res.json()
            candidates = data.get("candidates", [])
            if candidates:
                content = candidates[0].get("content", {})
                parts = content.get("parts", [])
                if parts and "text" in parts[0]:
                    return clean_emojis(parts[0]["text"].strip())
    except Exception as e:
        print(f"[AISummary] Gemini API call note: {e}")
    return None

def _call_openai_api(prompt: str) -> Optional[str]:
    """Attempts to call OpenAI API if key is available."""
    if not config.OPENAI_API_KEY:
        return None
    try:
        import requests
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {config.OPENAI_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "Bạn là chuyên gia thẩm định báo cáo đồ án tốt nghiệp. Tuyệt đối không dùng bất kỳ biểu tượng cảm xúc (emoji) nào."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 800
        }
        res = requests.post(url, headers=headers, json=payload, timeout=15)
        if res.status_code == 200:
            data = res.json()
            choices = data.get("choices", [])
            if choices:
                msg = choices[0].get("message", {}).get("content", "")
                if msg:
                    return clean_emojis(msg.strip())
    except Exception as e:
        print(f"[AISummary] OpenAI API call note: {e}")
    return None

def _call_local_ollama_api(prompt: str) -> Optional[str]:
    """Attempts to call local Ollama endpoint if running on localhost:11434."""
    ollama_url = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    model_name = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")
    try:
        import requests
        res = requests.post(
            f"{ollama_url}/api/generate",
            json={
                "model": model_name,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.2, "num_predict": 700}
            },
            timeout=10
        )
        if res.status_code == 200:
            data = res.json()
            resp_text = data.get("response", "")
            if resp_text and len(resp_text.strip()) > 80:
                return clean_emojis(resp_text.strip())
    except Exception:
        pass
    return None

def _compute_textrank_scores(sentences: List[str], device: str) -> np.ndarray:
    """
    Computes sentence centrality matrix via TextRank.
    Uses PyTorch tensor matrix multiplication on GPU if available, else vectorized NumPy.
    """
    n = len(sentences)
    if n <= 1:
        return np.ones(n)

    # Word set representation
    word_sets = [set(re.findall(r"\w+", s.lower())) for s in sentences]
    
    # Build adjacency matrix
    sim_matrix = np.zeros((n, n), dtype=np.float32)
    for i in range(n):
        for j in range(i + 1, n):
            intersection = len(word_sets[i] & word_sets[j])
            union = len(word_sets[i] | word_sets[j])
            if union > 0 and intersection > 0:
                sim = intersection / float(union)
                sim_matrix[i, j] = sim
                sim_matrix[j, i] = sim

    # If PyTorch is available, accelerate with GPU/CPU tensor power iteration
    try:
        import torch
        dev = torch.device(device if device == "cuda" and torch.cuda.is_available() else "cpu")
        t_matrix = torch.tensor(sim_matrix, dtype=torch.float32, device=dev)
        row_sums = t_matrix.sum(dim=1, keepdim=True)
        row_sums[row_sums == 0] = 1.0
        norm_matrix = t_matrix / row_sums

        d = 0.85
        scores = torch.ones(n, 1, dtype=torch.float32, device=dev) / n
        teleport = torch.ones(n, 1, dtype=torch.float32, device=dev) * ((1.0 - d) / n)
        
        for _ in range(15):
            scores = teleport + d * torch.matmul(norm_matrix.T, scores)

        return scores.cpu().squeeze().numpy()
    except Exception:
        pass

    # Fallback vectorized NumPy power iteration
    row_sums = sim_matrix.sum(axis=1, keepdims=True)
    row_sums[row_sums == 0] = 1.0
    norm_matrix = sim_matrix / row_sums
    d = 0.85
    scores = np.ones((n, 1), dtype=np.float32) / n
    teleport = np.ones((n, 1), dtype=np.float32) * ((1.0 - d) / n)
    for _ in range(15):
        scores = teleport + d * (norm_matrix.T @ scores)
    return scores.flatten()

def _condense_sentence(text: str, max_len: int = 165) -> str:
    """Cleans up raw extracted text, strips noisy prefix markers, and condenses into a clean sentence."""
    s = text.strip()
    # Strip leading chapter, section, or bullet artifacts
    s = re.sub(r"^(chương\s+\d+|phần\s+\d+|mục\s+[\d\.]+|bài\s+\d+|kết\s+luận)[\:\-\.]*\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^[\s\-\*\+\d\.\:\)\>•]+\s*", "", s)
    s = s.strip()
    if not s:
        return ""
    # Capitalize first letter
    s = s[0].upper() + s[1:]
    if len(s) > max_len:
        # Cut at natural boundary (comma, semicolon, conjunction)
        cut_pos = -1
        for sep in [", ", "; ", " và ", " nhằm ", " với ", " phục vụ ", " để "]:
            p = s[:max_len].rfind(sep)
            if p > 50:
                cut_pos = max(cut_pos, p)
        if cut_pos != -1:
            s = s[:cut_pos].strip()
        else:
            p = s[:max_len].rfind(" ")
            if p > 50:
                s = s[:p].strip()
            else:
                s = s[:max_len].strip()
    if not s.endswith((".", "!", "?")):
        s += "."
    return s

def _smart_local_ai_summary(text: str, file_name: str = "", device_name: str = "CPU", device_type: str = "cpu") -> str:
    """
    High-intelligence local semantic summarizer.
    Analyzes document headings, technical entities, metrics, and computes TextRank
    centrality on GPU/CPU to synthesize an executive, neatly written summary for the guiding teacher.
    """
    raw_lines = [l.strip() for l in text.split("\n") if l.strip()]
    if not raw_lines:
        return (
            "BẢN TÓM TẮT NỘI DUNG BÁO CÁO ĐỒ ÁN (BẢO MẬT GIẢNG VIÊN):\n"
            f"- Tài liệu: {file_name or 'Báo cáo đồ án'}\n"
            "- Trạng thái: Tài liệu chưa có nội dung văn bản để phân tích."
        )

    # Keywords classification with weights
    domains = {
        "objectives": {
            "keywords": ["mục tiêu", "muc tieu", "đặt vấn đề", "dat van de", "lý do chọn đề tài", "giới thiệu", "tổng quan", "bài toán", "mục đích"],
            "boost": 1.4,
            "title": "1. Mục tiêu đề tài:"
        },
        "implementation": {
            "keywords": ["nội dung", "thực hiện", "phương pháp", "quy trình", "nghiên cứu", "khảo sát", "phân tích", "các giai đoạn", "thiết kế kiến trúc"],
            "boost": 1.2,
            "title": "2. Nội dung thực hiện:"
        },
        "features": {
            "keywords": ["chức năng", "tính năng", "phân hệ", "module", "hệ thống", "yêu cầu", "giao diện", "use case", "người dùng", "quản trị"],
            "boost": 1.3,
            "title": "3. Chức năng chính của hệ thống:"
        },
        "technologies": {
            "keywords": [
                "công nghệ", "kỹ thuật", "ngôn ngữ", "framework", "cơ sở dữ liệu", "kiến trúc", "database",
                "python", "fastapi", "react", "streamlit", "postgresql", "mysql", "sqlite", "docker", "qdrant",
                "rag", "llm", "ai", "machine learning", "rest api", "jwt", "microservices"
            ],
            "boost": 1.3,
            "title": "4. Công nghệ & Kiến trúc sử dụng:"
        },
        "results": {
            "keywords": ["kết quả", "đạt được", "đánh giá", "hoàn thành", "thực nghiệm", "kết luận", "hiệu năng", "thử nghiệm", "tỷ lệ", "chính xác"],
            "boost": 1.35,
            "title": "5. Kết quả đạt được & Đánh giá:"
        }
    }

    # Extract sentences with structural context
    candidates = []
    current_heading = ""
    
    for line in raw_lines:
        if line.startswith("## ") or line.startswith("# "):
            current_heading = line.lstrip("#").strip()
            continue

        # Check if whole line is a chapter/section title
        if re.match(r"^(chương\s+\d+|phần\s+\d+|mục\s+[\d\.]+|bài\s+\d+|tổng\s+quan)[\:\-\.]*\s*", line, flags=re.IGNORECASE) and len(line) < 80:
            current_heading = line.strip()
            continue
        
        # Split line into sentences
        sub_sentences = re.split(r"(?<=[.?!])\s+", line)
        for s in sub_sentences:
            s_clean = s.strip()
            # Ignore short headings or all-caps title fragments
            if re.match(r"^(chương\s+\d+|phần\s+\d+|mục\s+[\d\.]+|bài\s+\d+)[\:\-\.]*\s*", s_clean, flags=re.IGNORECASE) and len(s_clean) < 80:
                continue
            if s_clean.isupper() and len(s_clean) < 60:
                continue
            if 25 <= len(s_clean) <= 300:
                candidates.append({
                    "text": s_clean,
                    "heading": current_heading,
                    "length": len(s_clean)
                })

    if not candidates:
        for line in raw_lines[:10]:
            if len(line) >= 20:
                candidates.append({"text": line, "heading": "", "length": len(line)})

    # Calculate TextRank centrality matrix on detected device (GPU if available)
    all_texts = [c["text"] for c in candidates]
    centrality_scores = _compute_textrank_scores(all_texts, device_type)

    # Score each sentence for each domain
    selected_by_domain: Dict[str, List[Tuple[float, str]]] = {k: [] for k in domains}

    for idx, c in enumerate(candidates):
        sent_lower = c["text"].lower()
        heading_lower = c["heading"].lower()
        cent_score = float(centrality_scores[idx]) if idx < len(centrality_scores) else 0.5

        for dom_key, dom_meta in domains.items():
            kw_matches = sum(1 for kw in dom_meta["keywords"] if kw in sent_lower)
            heading_matches = sum(3 for kw in dom_meta["keywords"] if kw in heading_lower)
            other_heading_match = any(kw in heading_lower for k, m in domains.items() if k != dom_key for kw in m["keywords"][:3])
            heading_penalty = -3.0 if (other_heading_match and heading_matches == 0) else 0.0
            
            # Additional semantic boost for technical terms or numbers in results
            tech_density = len(re.findall(r"\b[A-Z][a-zA-Z0-9_]{2,}\b", c["text"])) * 0.1
            has_metric = 0.4 if bool(re.search(r"\b\d+(\.\d+)?(%|ms|s|mb|gb)?\b", sent_lower)) else 0.0

            salience = (kw_matches * 1.5 + heading_matches * 2.5 + heading_penalty + tech_density + has_metric + cent_score * 2.0) * dom_meta["boost"]
            
            if (kw_matches > 0 or heading_matches > 0) and salience > 1.0:
                selected_by_domain[dom_key].append((salience, c["text"]))

    # Sort and pick top unique sentences
    picked_texts = set()
    result_blocks = {}

    for dom_key, dom_meta in domains.items():
        candidates_sorted = sorted(selected_by_domain[dom_key], key=lambda x: x[0], reverse=True)
        chosen = []
        for sal, txt in candidates_sorted:
            # Jaccard overlap check with already chosen sentences
            txt_words = set(txt.lower().split())
            is_dup = any(len(txt_words & set(p.lower().split())) / max(len(txt_words), 1) > 0.65 for p in picked_texts)
            if not is_dup:
                chosen.append(txt)
                picked_texts.add(txt)
                if len(chosen) >= 2:
                    break
        result_blocks[dom_key] = chosen

    # Assemble structured, compact 12-16 lines
    lines_output = []
    lines_output.append("BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN (DÀNH CHO GIẢNG VIÊN HƯỚNG DẪN):")
    lines_output.append(f"- Tài liệu: {file_name if file_name else 'Báo cáo đồ án'} | Động cơ: AI Engine ({device_name})")
    lines_output.append("")

    for dom_key, dom_meta in domains.items():
        lines_output.append(dom_meta["title"])
        raw_items = result_blocks.get(dom_key, [])
        cleaned_items = []
        for it in raw_items:
            condensed = _condense_sentence(it)
            if condensed and condensed not in cleaned_items:
                cleaned_items.append(condensed)
        if cleaned_items:
            for item in cleaned_items:
                lines_output.append(f"  - {item}")
        else:
            lines_output.append(f"  - Nội dung chi tiết về {dom_meta['title'][3:-1].lower()} được trình bày đầy đủ trong hồ sơ tài liệu đính kèm.")

    final_text = "\n".join(lines_output)
    return clean_emojis(final_text)

def generate_report_summary(extracted_text: str, file_name: str = "") -> str:
    """
    Main entry point to summarize a student report (Word .docx, PDF, LibreOffice .odt).
    Detects GPU vs CPU device automatically.
    Prioritizes Gemini / OpenAI API if configured, then local Ollama LLM, then
    the local high-intelligence semantic TextRank model running on GPU/CPU.
    Produces 10-15 structured, neatly condensed lines without any emojis.
    """
    device_type, device_name = detect_compute_device()

    if not extracted_text or len(extracted_text.strip()) < 30:
        return (
            "BẢN TÓM TẮT BÁO CÁO ĐỒ ÁN (DÀNH CHO GIẢNG VIÊN HƯỚNG DẪN):\n"
            f"- Tài liệu: {file_name or 'Báo cáo đồ án'}\n"
            "- Trạng thái: Nội dung file quá ngắn hoặc không trích xuất được văn bản đầy đủ để AI tóm tắt.\n"
            "- Khuyến nghị: Sinh viên cần tải lên file Word (.docx), PDF (.pdf) hoặc LibreOffice (.odt) chứa đầy đủ các chương mục báo cáo."
        )

    text_sample = extracted_text[:7000]
    prompt = (
        "Bạn là trợ lý AI chuyên thẩm định và đánh giá báo cáo đồ án tốt nghiệp ngành Công nghệ Thông tin / Kỹ thuật Phần mềm.\n"
        "Nhiệm vụ: Đọc đoạn trích xuất từ file báo cáo đồ án dưới đây và viết một bản tóm tắt nội dung cô đọng, trình bày gọn gàng, súc tích (độ dài từ 10 đến 15 dòng), dành riêng cho Giảng viên hướng dẫn nhanh chóng nắm bắt bản chất đồ án để chấm điểm.\n\n"
        "Bản tóm tắt PHẢI có cấu trúc định dạng rõ ràng gồm đúng 5 mục sau:\n"
        "1. Mục tiêu đề tài: (1-2 gạch đầu dòng ngắn gọn nêu bật mục đích, bài toán giải quyết)\n"
        "2. Nội dung thực hiện: (1-2 gạch đầu dòng về phạm vi nghiên cứu, các bước triển khai)\n"
        "3. Chức năng chính của hệ thống: (1-2 gạch đầu dòng về các phân hệ, tính năng cốt lõi)\n"
        "4. Công nghệ & Kiến trúc sử dụng: (1-2 gạch đầu dòng về ngôn ngữ, framework, CSDL, AI/công cụ)\n"
        "5. Kết quả đạt được & Đánh giá: (1-2 gạch đầu dòng về mức độ hoàn thành và đánh giá thực nghiệm)\n\n"
        "YÊU CẦU BẮT BUỘC:\n"
        "- Viết bằng tiếng Việt học thuật, chuẩn mực, đi thẳng vào bản chất kỹ thuật, cực kỳ súc tích.\n"
        "- Độ dài bản tóm tắt từ 10 đến 15 dòng văn bản.\n"
        "- TUYỆT ĐỐI KHÔNG SỬ DỤNG BẤT KỲ BIỂU TƯỢNG CẢM XÚC (EMOJI) NÀO.\n\n"
        f"TÊN FILE: {file_name}\n"
        f"NỘI DUNG TRÍCH XUẤT:\n\"\"\"\n{text_sample}\n\"\"\"\n\n"
        "BẢN TÓM TẮT GỌN GÀNG (10-15 dòng):"
    )

    # 1. Cloud Gemini API
    gemini_summary = _call_gemini_api(prompt)
    if gemini_summary and len(gemini_summary.strip()) > 80:
        return clean_emojis(gemini_summary.strip())

    # 2. Cloud OpenAI API
    openai_summary = _call_openai_api(prompt)
    if openai_summary and len(openai_summary.strip()) > 80:
        return clean_emojis(openai_summary.strip())

    # 3. Local Ollama LLM (runs on GPU if available)
    ollama_summary = _call_local_ollama_api(prompt)
    if ollama_summary and len(ollama_summary.strip()) > 80:
        return clean_emojis(ollama_summary.strip())

    # 4. Smart Local AI Model with GPU/CPU acceleration
    return _smart_local_ai_summary(extracted_text, file_name, device_name, device_type)

