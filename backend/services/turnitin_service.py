import re
import unicodedata
from typing import List, Set, Dict, Any

STOP_WORDS = {
    'va', 'cua', 'co', 'la', 'duoc', 'de', 'cho', 'trong', 'mot', 'cac', 'nhung', 'cung',
    'da', 'dang', 'se', 'nay', 'do', 'tu', 'voi', 'theo', 'qua', 'su', 've', 'o', 'den', 'nhieu',
    'nhu', 'ma', 'thi', 'khi', 'tai', 'can', 'he', 'thong', 'sinh', 'vien', 'giang', 'vien', 'de', 'tai',
    'bao', 'cao', 'noi', 'dung', 'phuong', 'phap', 'ket', 'qua', 'hoc', 'tap', 'nghien', 'cuu'
}

SEMANTIC_MAPPINGS = {
    'ungdung': 'ungdung',
    'phanmem': 'ungdung',
    'app': 'ungdung',
    'website': 'web',
    'web': 'web',
    'frontend': 'frontend',
    'giaodien': 'frontend',
    'fontend': 'frontend',
    'backend': 'backend',
    'server': 'backend',
    'maychu': 'backend',
    'database': 'database',
    'csdl': 'database',
    'db': 'database',
    'sinhvien': 'sinhvien',
    'nguoihoc': 'sinhvien',
    'detai': 'detai',
    'doan': 'detai',
    'luanvan': 'detai',
    'nienluan': 'detai',
    'giangvien': 'giangvien',
    'gv': 'giangvien',
    'thuctap': 'thuctap'
}

def strip_diacritics(text: str) -> str:
    """Removes Vietnamese tone marks and diacritics."""
    if not text:
        return ""
    normalized = unicodedata.normalize('NFD', text)
    stripped = "".join(c for c in normalized if unicodedata.category(c) != 'Mn')
    # Replace 'đ' and 'Đ'
    stripped = stripped.replace('đ', 'd').replace('Đ', 'D')
    return stripped

def normalize_text(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()

def tokenize(text: str) -> List[str]:
    """Tokenizes text into cleaned keywords."""
    clean_ascii = strip_diacritics(text).lower()
    clean_ascii = re.sub(r"[^\w\s]", " ", clean_ascii)
    tokens = clean_ascii.split()
    return [t for t in tokens if len(t) > 2 and t not in STOP_WORDS]

def canonicalize_token(token: str) -> str:
    clean = strip_diacritics(token).lower()
    return SEMANTIC_MAPPINGS.get(clean, clean)

def calculate_similarity(text_a: str, text_b: str) -> float:
    """Calculates Jaccard similarity percentage (0.0 to 100.0)."""
    tokens_a = set(tokenize(text_a))
    tokens_b = set(tokenize(text_b))
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = tokens_a.intersection(tokens_b)
    union = tokens_a.union(tokens_b)
    return round((len(intersection) / len(union)) * 100, 1)

def calculate_semantic_similarity(text_a: str, text_b: str) -> float:
    """Calculates similarity with semantic token mapping and domain concept bonuses."""
    tokens_a = {canonicalize_token(t) for t in tokenize(text_a)}
    tokens_b = {canonicalize_token(t) for t in tokenize(text_b)}
    if not tokens_a or not tokens_b:
        return 0.0
    
    intersection = tokens_a.intersection(tokens_b)
    union = tokens_a.union(tokens_b)
    base_score = (len(intersection) / len(union)) * 100
    
    shared_domain = len(intersection)
    bonus = 8.0 if shared_domain >= 2 else (4.0 if shared_domain == 1 else 0.0)
    return round(min(100.0, base_score + bonus), 1)

def split_sentences(text: str) -> List[str]:
    cleaned = normalize_text(text)
    if not cleaned:
        return []
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    return [s.strip() for s in sentences if len(s.strip()) > 15]

def check_turnitin_against_corpus(target_text: str, corpus: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Checks target text against a list of corpus documents.
    Each item in corpus should have {'id': ..., 'title': ..., 'content': ...}.
    Returns:
    {
        'similarity_score': float,
        'highest_match': {'id': ..., 'title': ..., 'score': ...},
        'matching_sentences': List[str],
        'matches': List[Dict]
    }
    """
    if not target_text or not target_text.strip():
        return {
            "similarity_score": 0.0,
            "highest_match": None,
            "matching_sentences": [],
            "matches": []
        }

    target_sentences = split_sentences(target_text)
    matches = []
    highest_score = 0.0
    highest_match = None
    all_matched_sentences = set()

    for item in corpus:
        doc_content = item.get("content") or item.get("description") or item.get("file_content") or ""
        doc_title = item.get("title") or item.get("id") or "Đề tài / Báo cáo"
        
        # Whole document score
        score = calculate_semantic_similarity(target_text, doc_content)
        
        # Sentence level overlap
        doc_sentences = split_sentences(doc_content)
        doc_tokens = set(tokenize(doc_content))
        doc_matched_sentences = []

        for s in target_sentences:
            s_tokens = set(tokenize(s))
            if s_tokens and len(s_tokens.intersection(doc_tokens)) / len(s_tokens) >= 0.6:
                doc_matched_sentences.append(s)
                all_matched_sentences.add(s)

        if score > 5.0 or doc_matched_sentences:
            match_data = {
                "id": str(item.get("id")),
                "title": doc_title,
                "score": score,
                "matched_sentence_count": len(doc_matched_sentences),
                "matched_samples": doc_matched_sentences[:5]
            }
            matches.append(match_data)
            if score > highest_score:
                highest_score = score
                highest_match = match_data

    matches.sort(key=lambda x: x["score"], reverse=True)

    return {
        "similarity_score": highest_score,
        "highest_match": highest_match,
        "matching_sentences": list(all_matched_sentences)[:15],
        "matches": matches[:10]
    }
