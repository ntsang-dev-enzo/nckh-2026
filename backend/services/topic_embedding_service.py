"""Real multilingual sentence embeddings on CPU, loaded once per worker on demand."""
import json
from threading import RLock
import unicodedata

import numpy as np

from backend import config


class EmbeddingUnavailableError(RuntimeError):
    pass


def normalize_topic_text(title, description):
    """Preserve Vietnamese accents; normalize Unicode and whitespace in both fields."""
    def clean(value):
        return " ".join(unicodedata.normalize("NFC", value or "").split())
    return "\n".join(part for part in (clean(title), clean(description)) if part)


def unit_vector(value, dimension=None):
    vector = np.asarray(value, dtype=np.float64)
    if vector.ndim != 1 or not vector.size or (dimension is not None and vector.size != dimension):
        raise ValueError("Invalid embedding dimension")
    norm = np.linalg.norm(vector)
    if not np.isfinite(vector).all() or not np.isfinite(norm) or norm <= 0:
        raise ValueError("Invalid embedding values")
    return vector / norm


class TopicEmbeddingService:
    def __init__(self):
        self.model_name = config.TOPIC_EMBEDDING_MODEL
        self.revision = config.TOPIC_EMBEDDING_REVISION
        self._model = None
        self._lock = RLock()

    @property
    def cache_key(self):
        # Bump the preprocessing version if normalization/chunk pooling changes.
        return json.dumps([self.model_name, self.revision, "nfc-token-chunks-mean-v1"])

    def _load_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(
                self.model_name, revision=self.revision, device="cpu",
                cache_folder=config.TOPIC_EMBEDDING_CACHE,
                local_files_only=config.TOPIC_EMBEDDING_LOCAL_ONLY,
                trust_remote_code=False,
            )
        return self._model

    def encode(self, texts):
        """Chunk long text by the model's token budget, then pool all chunks.

        This avoids silently discarding the end of a student's description at the
        model's (usually 128-token) limit. Each document produces one unit vector.
        """
        if not texts:
            return []
        try:
            with self._lock:
                model = self._load_model()
                tokenizer = model.tokenizer
                budget = model.max_seq_length - tokenizer.num_special_tokens_to_add(pair=False)
                if budget <= 0 or config.TOPIC_EMBEDDING_BATCH_SIZE < 1:
                    raise ValueError("Invalid embedding configuration")
                vectors = []
                for text in texts:
                    ids = tokenizer.encode(text, add_special_tokens=False, truncation=False)
                    if not ids:
                        raise ValueError("Empty embedding input")
                    if len(ids) <= budget:
                        chunks, weights = [text], [len(ids)]
                    else:
                        token_chunks = [ids[i:i + budget] for i in range(0, len(ids), budget)]
                        chunks = [tokenizer.decode(chunk, clean_up_tokenization_spaces=False) for chunk in token_chunks]
                        weights = [len(chunk) for chunk in token_chunks]
                    encoded = model.encode(
                        chunks, batch_size=config.TOPIC_EMBEDDING_BATCH_SIZE,
                        convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False,
                    )
                    vectors.append(unit_vector(np.average(encoded, axis=0, weights=weights)).tolist())
                return vectors
        except Exception as exc:
            raise EmbeddingUnavailableError(
                "Chức năng kiểm tra tương đồng tạm thời chưa sẵn sàng. "
                "Vui lòng thử lại sau; bạn vẫn có thể gửi đề xuất."
            ) from exc


topic_embedding_service = TopicEmbeddingService()
