"""
RAG Service - NCKH 2026
=======================
Hệ thống Hỏi đáp & Tra cứu Học thuật RAG (Retrieval-Augmented Generation):
- Sử dụng LangChain (RecursiveCharacterTextSplitter) + Qdrant Vector Database.
- Dùng chung mô hình AI Local với module tóm tắt: Ollama Qwen 3 14B (qwen3:14b).
- Phân quyền và bảo mật tuyệt đối (Zero Trust Data Isolation):
  + Sinh viên: Chỉ được trích xuất thông tin liên quan đến đề tài của chính mình và quy chế công khai.
    Tuyệt đối giữ bí mật giữa các sinh viên, không xem được thông tin của sinh viên khác.
    Không được hỏi hay trích xuất thông tin đánh giá nội bộ của giảng viên.
  + Giảng viên: Chỉ được trích xuất thông tin các đề tài và sinh viên do chính mình hướng dẫn.
    Tuyệt đối giữ bí mật giữa các giảng viên khác nhau.
"""

import os
import sys
import hashlib
import logging
import threading
from typing import List, Dict, Any, Optional
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend import config

logger = logging.getLogger("rag_service")

# Đảm bảo SentenceTransformer chạy ngoại tuyến ổn định, không bị lỗi SSL certificate mạng
os.environ["HF_HUB_OFFLINE"] = "1"


class RAGService:
    def __init__(self):
        self._lock = threading.Lock()
        self.client: Optional[QdrantClient] = None
        self.collection_name = getattr(config, "QDRANT_COLLECTION", "tttn_reports")
        self.vector_size = 384  # paraphrase-multilingual-MiniLM-L12-v2 embedding dimension
        self.initialized = False
        self._embedder = None

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=600,
            chunk_overlap=120,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        self.init_client()

    def _get_embedder(self):
        """Tải mô hình SentenceTransformer embedding cục bộ từ .cache."""
        if self._embedder is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._embedder = SentenceTransformer(
                    config.TOPIC_EMBEDDING_MODEL,
                    cache_folder=config.TOPIC_EMBEDDING_CACHE,
                    local_files_only=True,
                    device="cpu"
                )
            except Exception as e:
                logger.warning(f"[RAG] SentenceTransformer offline load note: {e}")
                self._embedder = None
        return self._embedder

    def init_client(self):
        """Khởi tạo Qdrant Client (remote hoặc local embedded)."""
        with self._lock:
            try:
                if config.QDRANT_URL:
                    self.client = QdrantClient(url=config.QDRANT_URL, timeout=5.0)
                    logger.info(f"[RAG] Connected to remote Qdrant at {config.QDRANT_URL}")
                else:
                    self.client = QdrantClient(path=str(config.QDRANT_STORAGE_PATH))
                    logger.info(f"[RAG] Initialized embedded local Qdrant at {config.QDRANT_STORAGE_PATH}")

                # Kiểm tra collection và kích thước vector
                collections = self.client.get_collections()
                collection_names = [c.name for c in collections.collections]

                need_create = True
                if self.collection_name in collection_names:
                    info = self.client.get_collection(self.collection_name)
                    vec_params = getattr(getattr(getattr(info, "config", None), "params", None), "vectors", None)
                    current_size = getattr(vec_params, "size", None)
                    if current_size == self.vector_size:
                        need_create = False
                    else:
                        logger.info(f"[RAG] Re-creating collection '{self.collection_name}' (old size {current_size} -> new size {self.vector_size})")
                        try:
                            self.client.delete_collection(self.collection_name)
                        except Exception:
                            pass

                if need_create:
                    self.client.create_collection(
                        collection_name=self.collection_name,
                        vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE)
                    )
                    logger.info(f"[RAG] Created collection '{self.collection_name}' ({self.vector_size}-dim, Cosine).")

                self.initialized = True
            except Exception as e:
                logger.warning(f"[RAG] Qdrant initialization note: {e}. Running in graceful fallback mode.")
                self.initialized = False

    def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Tạo vector ngữ nghĩa hàng loạt bằng SentenceTransformer batch processing siêu tốc."""
        if not texts:
            return []
        embedder = self._get_embedder()
        if embedder is not None:
            try:
                vecs = embedder.encode(texts, batch_size=32, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
                return vecs.tolist()
            except Exception:
                pass
        return [self._generate_embedding(t) for t in texts]

    def _generate_embedding(self, text: str) -> List[float]:
        """Tạo vector ngữ nghĩa đơn lẻ bằng SentenceTransformer multilingual cục bộ."""
        embedder = self._get_embedder()
        if embedder is not None:
            try:
                vec = embedder.encode([text], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
                return vec[0].tolist()
            except Exception:
                pass

        # Dự phòng thuật toán sinh vector ổn định nếu chưa nạp được embedder
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed)
        vec = rng.standard_normal(self.vector_size)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def index_document(self, doc_id: str, text: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Chia nhỏ tài liệu bằng LangChain RecursiveCharacterTextSplitter và lập chỉ mục vào Qdrant.
        Gắn đầy đủ metadata bảo mật: student_id, teacher_id, topic_id, is_public, is_confidential_teacher.
        """
        if not text or not text.strip():
            return {"ok": False, "reason": "empty_text"}

        if not self.initialized:
            self.init_client()
        if not self.client:
            return {"ok": False, "reason": "qdrant_offline"}

        try:
            chunks = self.text_splitter.split_text(text)
            if not chunks:
                return {"ok": False, "reason": "no_chunks"}

            # Tối ưu hóa chọn lọc tối đa 20 chunks cốt lõi nhất mỗi tài liệu
            # (Phân tích mở đầu, Kiến trúc cốt lõi ở giữa, Kết quả thử nghiệm ở cuối)
            if len(chunks) > 20:
                mid_idx = len(chunks) // 2
                chunks = chunks[:6] + chunks[mid_idx - 4 : mid_idx + 4] + chunks[-6:]

            vectors = self._generate_embeddings(chunks)
            points = []
            for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
                # Tạo chunk ID dương duy nhất từ chuỗi hash
                raw_hash = hashlib.md5(f"{doc_id}_{i}".encode("utf-8")).hexdigest()[:15]
                chunk_id = int(raw_hash, 16)

                payload = {
                    "doc_id": str(doc_id),
                    "chunk_index": i,
                    "text": chunk,
                    **(metadata or {})
                }
                points.append(PointStruct(id=chunk_id, vector=vector, payload=payload))

            # Upsert vào Qdrant
            with self._lock:
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=points,
                    wait=True
                )
            return {"ok": True, "indexed_chunks": len(chunks)}
        except Exception as e:
            logger.error(f"[RAG] Error indexing document {doc_id}: {e}")
            return {"ok": False, "reason": str(e)}

    def search_relevant(
        self,
        query: str,
        limit: int = 5,
        topic_id: Optional[str] = None,
        user_id: Optional[str] = None,
        user_role: Optional[str] = None,
        report_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Tìm kiếm vector trong Qdrant kèm cơ chế lọc bảo mật và phân quyền tuyệt đối:
        1. Sinh viên (student):
           - Chỉ truy xuất tài liệu của chính sinh viên đó (student_id == user_id) hoặc quy chế công khai (is_public == True).
           - Tuyệt đối loại bỏ tài liệu của sinh viên khác và thông tin mật của giảng viên.
        2. Giảng viên (teacher):
           - Chỉ truy xuất các đề tài và báo cáo sinh viên do chính giảng viên đó hướng dẫn (teacher_id == user_id) hoặc quy chế công khai.
           - Tuyệt đối loại bỏ tài liệu và sinh viên của giảng viên khác.
        3. Quản trị viên (admin):
           - Cho phép tra cứu toàn quyền phục vụ quản trị hệ thống.
        """
        if not self.initialized:
            self.init_client()
        if not self.client:
            return []

        try:
            query_vector = self._generate_embedding(query)

            # Xây dựng bộ lọc Qdrant an toàn theo Role & User ID
            must_conditions = []
            should_conditions = []
            must_not_conditions = []

            if topic_id:
                must_conditions.append(
                    FieldCondition(key="topic_id", match=MatchValue(value=str(topic_id)))
                )

            if report_id is not None:
                must_conditions.append(
                    FieldCondition(key="report_id", match=MatchValue(value=int(report_id)))
                )

            # Phân quyền cho Sinh viên
            if user_role == "student":
                should_conditions.append(
                    FieldCondition(key="is_public", match=MatchValue(value=True))
                )
                if user_id:
                    should_conditions.append(
                        FieldCondition(key="student_id", match=MatchValue(value=str(user_id)))
                    )
                # Tuyệt đối cấm thông tin mật của Giảng viên
                must_not_conditions.append(
                    FieldCondition(key="is_confidential_teacher", match=MatchValue(value=True))
                )

            # Phân quyền cho Giảng viên
            elif user_role == "teacher":
                should_conditions.append(
                    FieldCondition(key="is_public", match=MatchValue(value=True))
                )
                if user_id:
                    should_conditions.append(
                        FieldCondition(key="teacher_id", match=MatchValue(value=str(user_id)))
                    )

            # Tạo đối tượng Filter của Qdrant
            query_filter = None
            if must_conditions or should_conditions or must_not_conditions:
                query_filter = Filter(
                    must=must_conditions if must_conditions else None,
                    should=should_conditions if should_conditions else None,
                    must_not=must_not_conditions if must_not_conditions else None
                )

            # Tìm kiếm vector qua query_points hoặc search API
            with self._lock:
                if hasattr(self.client, "query_points"):
                    response = self.client.query_points(
                        collection_name=self.collection_name,
                        query=query_vector,
                        query_filter=query_filter,
                        limit=limit * 2,  # Lấy dư để kiểm tra hậu kiểm (post-retrieval validation)
                        with_payload=True
                    )
                    search_result = getattr(response, "points", response)
                else:
                    search_result = self.client.search(
                        collection_name=self.collection_name,
                        query_vector=query_vector,
                        query_filter=query_filter,
                        limit=limit * 2,
                        with_payload=True
                    )

            # Hậu kiểm bảo mật tầng 2 (Defense-in-depth): Kiểm tra kỹ từng kết quả trước khi trả về
            validated_results = []
            for hit in search_result:
                payload = hit.payload or {}
                meta = dict(payload)

                # Nếu lọc theo báo cáo cụ thể: Tuyệt đối không nhận bất kỳ báo cáo nào khác
                if report_id is not None:
                    chunk_rep = meta.get("report_id")
                    chunk_doc = str(meta.get("doc_id", ""))
                    if chunk_rep != report_id and chunk_doc != f"report_{report_id}":
                        continue

                # Sinh viên: Tuyệt đối không nhận dữ liệu mật hoặc của sinh viên khác
                if user_role == "student":
                    if meta.get("is_confidential_teacher"):
                        continue
                    is_pub = meta.get("is_public", False)
                    doc_student = str(meta.get("student_id", ""))
                    if not is_pub and (not user_id or doc_student != str(user_id)):
                        continue

                # Giảng viên: Tuyệt đối không nhận dữ liệu không công khai của giảng viên khác
                elif user_role == "teacher":
                    is_pub = meta.get("is_public", False)
                    doc_teacher = str(meta.get("teacher_id", ""))
                    if not is_pub and (not user_id or doc_teacher != str(user_id)):
                        continue

                validated_results.append({
                    "score": round(float(hit.score), 4),
                    "text": meta.get("text", ""),
                    "doc_id": meta.get("doc_id", ""),
                    "metadata": meta
                })

                if len(validated_results) >= limit:
                    break

            return validated_results
        except Exception as e:
            logger.error(f"[RAG] Error searching Qdrant: {e}")
            return []

    def answer_query(
        self,
        query: str,
        topic_id: Optional[str] = None,
        user_id: Optional[str] = None,
        user_role: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Hỏi đáp RAG hoàn chỉnh:
        1. Tìm kiếm các đoạn tài liệu ngữ cảnh an toàn qua Qdrant (đã lọc phân quyền).
        2. Dùng chung mô hình AI local Ollama Qwen 3 14B (qwen3:14b) để tổng hợp câu trả lời chi tiết.
        3. Trả về câu trả lời kèm trích dẫn nguồn tài liệu tham khảo cụ thể.
        """
        role_label = "Sinh viên" if user_role == "student" else ("Giảng viên" if user_role == "teacher" else "Người dùng")
        relevant_chunks = self.search_relevant(
            query=query,
            limit=5,
            topic_id=topic_id,
            user_id=user_id,
            user_role=user_role
        )

        if not relevant_chunks:
            if user_role == "student":
                msg = (
                    "Hệ thống không tìm thấy tài liệu phù hợp trong phạm vi đồ án của bạn hoặc quy chế công khai.\n\n"
                    "Lưu ý: Theo quy định bảo mật học thuật, bạn chỉ có quyền tra cứu thông tin đồ án của chính mình "
                    "và không thể truy cập tài liệu của các sinh viên khác hay thông tin đánh giá nội bộ của Giảng viên."
                )
            elif user_role == "teacher":
                msg = (
                    "Hệ thống không tìm thấy tài liệu liên quan trong danh sách các đề tài và sinh viên do Thầy/Cô hướng dẫn.\n\n"
                    "Lưu ý: Hệ thống giữ bí mật tuyệt đối giữa các Giảng viên và không hiển thị báo cáo của các nhóm do Giảng viên khác phụ trách."
                )
            else:
                msg = "Không tìm thấy tài liệu phù hợp trong cơ sở dữ liệu để trả lời câu hỏi này."

            return {
                "answer": msg,
                "sources": [],
                "model": getattr(config, "QWEN_MODEL_NAME", "qwen3:14b"),
                "role": user_role
            }

        # Tạo ngữ cảnh trích xuất từ các đoạn tài liệu an toàn
        context_parts = []
        for idx, c in enumerate(relevant_chunks, 1):
            m = c.get("metadata", {})
            src_name = m.get("file_name") or m.get("title") or c.get("doc_id")
            context_parts.append(f"[Tài liệu {idx} - {src_name}]:\n{c['text']}")

        full_context = "\n\n---\n\n".join(context_parts)

        # Xây dựng System Prompt tuân thủ bảo mật và phân quyền học thuật
        system_prompt = (
            f"Ban la Tro ly Hoc thuat AI thong minh cua He thong Quan ly Do an va Nghien cuu Khoa hoc NCKH 2026.\n"
            f"Nguoi dung hien tai co Vai tro: {role_label} (Ma so: {user_id or 'Chua xac dinh'}).\n"
            f"Mo hinh suy luan: Qwen 3 14B (Ollama Local AI Engine).\n\n"
            "NGUYEN TAC BAO MAT & PHAN QUYEN HOC THUAT (BAT BUOC TUAN THU TUYET DOI):\n"
            "1. GIU BI MAT GIUA SINH VIEN VOI NHAU: Sinh vien chi duoc hoi va biet thong tin ve de tai, bao cao cua CHINH MINH "
            "va quy che cong khai cua nha truong. Tuyet doi TU CHOI tiet lo de tai, bao cao, diem so hay tien do cua sinh vien khac.\n"
            "2. GIU BI MAT GIUA CAC GIANG VIEN: Giang vien chi duoc tra cuu ve de tai va sinh vien thuoc pham vi huong dan cua CHINH MINH. "
            "Tuyet doi khong tiet lo thong tin cua cac giang vien khac.\n"
            "3. BAO MAT THONG TIN CUA GIANG VIEN: Sinh vien tuyet doi khong duoc hoi hoac xem cac thong tin danh gia noi bo hay diem chua cong bo.\n"
            "4. TRA LOI CO CAN CU: Tra loi dua tren dung thong tin duoc cung cap trong ngu canh duoi day. Neu thong tin khong co, hay neu ro.\n"
            "5. HINH THUC: Tieng Viet chuan muc co dau 100%, hanh van hoc thuat, ro rang, danh sach gach dau dong mach lac."
        )

        user_prompt = (
            f"NGU CANH TAI LIEU DUOC TRICH XUAT HOP LE:\n"
            f"\"\"\"\n{full_context}\n\"\"\"\n\n"
            f"CAU HOI CUA {role_label.upper()}:\n{query}\n\n"
            "Hay tra loi cau hoi tren mot cach day du, chinh xac, co trich dan can cu tu cac doan tai lieu hop le tren:"
        )

        # Gọi mô hình AI local Ollama Qwen 3 14B
        llm_response = self._call_ollama_chat(system_prompt, user_prompt)
        if llm_response and len(llm_response) > 30:
            return {
                "answer": llm_response,
                "sources": relevant_chunks,
                "model": getattr(config, "QWEN_MODEL_NAME", "qwen3:14b"),
                "role": user_role
            }

        # Dự phòng tổng hợp nội suy trực tiếp từ các đoạn trích Qdrant nếu Ollama đang tắt
        synthesis_lines = [
            f"**Trích xuất từ tài liệu hợp lệ trong cơ sở dữ liệu ({len(relevant_chunks)} đoạn liên quan):**\n"
        ]
        for idx, chunk in enumerate(relevant_chunks[:3], 1):
            m = chunk.get("metadata", {})
            src_name = m.get("file_name") or m.get("title") or f"Tài liệu #{idx}"
            synthesis_lines.append(f"**{idx}. Nguồn: {src_name}** (Độ phù hợp: {round(chunk['score'] * 100)}%)")
            synthesis_lines.append(f"> {chunk['text']}\n")

        synthesis_lines.append(
            "\n*(Lưu ý: Để kích hoạt mô hình Qwen 3 14B suy luận và trả lời tự nhiên đầy đủ, vui lòng chạy file `start-ollama.bat` trên máy chủ)*"
        )
        return {
            "answer": "\n".join(synthesis_lines),
            "sources": relevant_chunks,
            "model": "Qdrant Vector Retrieval (Ollama Offline)",
            "role": user_role
        }

    def _call_ollama_chat(self, system_prompt: str, user_prompt: str) -> Optional[str]:
        """Gọi Ollama Chat API sử dụng mô hình Qwen 3 14B."""
        base_url = getattr(config, "OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        target_model = getattr(config, "QWEN_MODEL_NAME", "qwen3:14b") or "qwen3:14b"

        try:
            import requests
            # Kiểm tra nhanh tags để tự tương thích tên model
            available_models = []
            try:
                ping = requests.get(f"{base_url}/api/tags", timeout=1.0)
                if ping.status_code == 200:
                    available_models = [m.get("name", "") for m in ping.json().get("models", [])]
            except Exception:
                return None

            model = target_model
            if available_models:
                exact = [m for m in available_models if target_model in m or m in target_model]
                if exact:
                    model = exact[0]
                else:
                    qwen_candidates = [m for m in available_models if "qwen" in m.lower()]
                    if qwen_candidates:
                        candidates_14b = [m for m in qwen_candidates if "14b" in m.lower()]
                        model = candidates_14b[0] if candidates_14b else qwen_candidates[0]

            resp = requests.post(
                f"{base_url}/api/chat",
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": 0.2,
                        "num_predict": 1800,
                        "top_p": 0.9,
                        "repeat_penalty": 1.1,
                    },
                },
                timeout=(5.0, 120.0),
            )
            if resp.status_code == 200:
                txt = resp.json().get("message", {}).get("content", "").strip()
                if txt:
                    # Loại bỏ think tags nếu có
                    import re
                    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.DOTALL).strip()
                    return txt
        except Exception as e:
            logger.warning(f"[RAG] Ollama chat call note: {e}")
        return None

    def sync_corpus_into_qdrant(self):
        """
        Đồng bộ toàn bộ kho ngữ liệu thực tế vào Qdrant:
        1. Quy chế & biểu mẫu đào tạo đồ án (công khai).
        2. Danh mục đề tài đã duyệt trong hệ thống (công khai).
        3. Tất cả báo cáo tiến độ / luận văn của sinh viên (phân quyền nghiêm ngặt theo student_id & teacher_id).
        """
        if not self.initialized:
            self.init_client()
        if not self.client:
            return

        try:
            from backend.database import db

            logger.info("[RAG] Bắt đầu đồng bộ cơ sở dữ liệu vào Qdrant...")

            # 1. Quy chế và quy định học vụ công khai
            guidelines = [
                (
                    "guideline_format",
                    "Quy định về định dạng báo cáo tốt nghiệp:\n"
                    "- Định dạng file chấp nhận: Word (.docx), PDF (.pdf) hoặc LibreOffice (.odt).\n"
                    "- Dung lượng tối đa: 50MB mỗi tệp.\n"
                    "- Cấu trúc quyển báo cáo chuẩn gồm 5 chương: "
                    "Chương 1 (Mục tiêu và lý do chọn đề tài), "
                    "Chương 2 (Nghiên cứu nghiệp vụ và khảo sát liên quan), "
                    "Chương 3 (Thiết kế hệ thống, sơ đồ kiến trúc và cơ sở dữ liệu), "
                    "Chương 4 (Chức năng chi tiết và công nghệ triển khai), "
                    "Chương 5 (Kết quả thử nghiệm, đánh giá và kết luận).\n"
                    "- Quy chuẩn trình bày: Phông chữ Times New Roman cỡ 13, giãn dòng 1.5 lines, lề trái 3.5cm, lề phải 2.0cm, trên 2.0cm, dưới 2.0cm.",
                    {"is_public": True, "doc_type": "guideline", "title": "Quy định định dạng & cấu trúc báo cáo"}
                ),
                (
                    "guideline_rubric",
                    "Tiêu chí và Barem chấm điểm đồ án tốt nghiệp:\n"
                    "- Điểm Giảng viên hướng dẫn (chiếm 40%): Đánh giá thái độ học tập, mức độ hoàn thành nhiệm vụ theo đề cương, khả năng tự nghiên cứu, tính kỷ luật nộp báo cáo đúng tiến độ.\n"
                    "- Điểm Giảng viên phản biện (chiếm 30%): Đánh giá chất lượng tài liệu thuyết minh, độ sâu kỹ thuật, tính logic khoa học và mức độ hoàn thiện sản phẩm đồ án.\n"
                    "- Điểm Hội đồng bảo vệ tốt nghiệp (chiếm 30%): Đánh giá kỹ năng thuyết trình, mức độ làm chủ công nghệ, câu trả lời phản biện trước các câu hỏi của Hội đồng.\n"
                    "- Quy định về liêm chính học thuật: Báo cáo phải kiểm tra độ trùng lắp nội dung; tỷ lệ tương đồng vượt quá mức cho phép sẽ phải chỉnh sửa và báo cáo lại.",
                    {"is_public": True, "doc_type": "guideline", "title": "Tiêu chí và barem chấm điểm đồ án"}
                ),
                (
                    "guideline_workflow",
                    "Quy trình đăng ký và thực hiện đề tài tốt nghiệp:\n"
                    "- Bước 1: Sinh viên tra cứu danh mục đề tài mở trên hệ thống hoặc gửi đề xuất đề tài mới đến Giảng viên mong muốn.\n"
                    "- Bước 2: Sinh viên đăng ký 1 đề tài duy nhất; hệ thống chuyển sang trạng thái 'Chờ duyệt'.\n"
                    "- Bước 3: Giảng viên hướng dẫn xem xét hồ sơ và bấm 'Duyệt' hoặc 'Từ chối'. Sau khi duyệt, sinh viên chính thức thuộc đề tài.\n"
                    "- Bước 4: Sinh viên thực hiện đồ án, nộp các báo cáo tiến độ định kỳ (DOCX/PDF) lên hệ thống để AI tóm tắt và Giảng viên theo dõi.\n"
                    "- Bước 5: Giảng viên hướng dẫn đánh giá, chấm điểm quá trình và xuất báo cáo điểm ra file Excel.",
                    {"is_public": True, "doc_type": "guideline", "title": "Quy trình đăng ký và nộp báo cáo"}
                )
            ]

            for doc_id, text, meta in guidelines:
                self.index_document(doc_id=doc_id, text=text, metadata=meta)

            # 2. Danh mục đề tài đã duyệt (công khai cho sinh viên tra cứu)
            try:
                topics = db.fetch_all("SELECT id, title, description, teacher_id, semester, department, type FROM topics")
                for t in topics:
                    t_id = str(t.get("id"))
                    t_title = t.get("title") or ""
                    t_desc = t.get("description") or ""
                    full_text = f"Đề tài tốt nghiệp: {t_title}\nChuyên ngành: {t.get('department') or 'Chung'} | Học kỳ: {t.get('semester') or 'Mặc định'} | Loại: {t.get('type') or 'Đồ án'}\nMô tả đề tài: {t_desc}"
                    self.index_document(
                        doc_id=f"topic_{t_id}",
                        text=full_text,
                        metadata={
                            "topic_id": t_id,
                            "teacher_id": str(t.get("teacher_id") or ""),
                            "is_public": True,
                            "doc_type": "topic_info",
                            "title": t_title
                        }
                    )
            except Exception as e:
                logger.warning(f"[RAG] Sync topics note: {e}")

            # 3. Tất cả báo cáo của sinh viên (phân quyền tuyệt đối theo student_id & teacher_id)
            try:
                query_reports = """
                    SELECT r.id, r.topic_id, r.student_id, r.file_name, r.extracted_text, r.summary,
                           t.teacher_id, t.title AS topic_title
                    FROM topic_reports r
                    LEFT JOIN topics t ON r.topic_id = t.id
                    WHERE r.extracted_text IS NOT NULL AND length(r.extracted_text) > 30
                """
                reports = db.fetch_all(query_reports)
                indexed_count = 0
                for r in reports:
                    rep_id = r.get("id")
                    st_id = str(r.get("student_id") or "")
                    tc_id = str(r.get("teacher_id") or "")
                    top_id = str(r.get("topic_id") or "")
                    f_name = r.get("file_name") or f"report_{rep_id}.docx"
                    text = r.get("extracted_text") or ""

                    # Bổ sung bản tóm tắt vào đầu văn bản nếu có để AI tra cứu nhanh
                    if r.get("summary"):
                        text = f"TÓM TẮT ĐỒ ÁN:\n{r.get('summary')}\n\nNOI DUNG BAO CAO:\n{text}"

                    res = self.index_document(
                        doc_id=f"report_{rep_id}",
                        text=text,
                        metadata={
                            "report_id": rep_id,
                            "topic_id": top_id,
                            "student_id": st_id,
                            "teacher_id": tc_id,
                            "file_name": f_name,
                            "title": r.get("topic_title") or f_name,
                            "doc_type": "student_report",
                            "is_public": False,
                            "is_confidential_teacher": False
                        }
                    )
                    if res.get("ok"):
                        indexed_count += 1
                logger.info(f"[RAG] Đã đồng bộ thành công {indexed_count} báo cáo sinh viên vào Qdrant.")
            except Exception as e:
                logger.warning(f"[RAG] Sync reports note: {e}")

        except Exception as e:
            logger.error(f"[RAG] Error during sync_corpus_into_qdrant: {e}")


rag_service = RAGService()
