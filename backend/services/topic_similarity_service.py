"""Cache topic vectors in SQL and rank by cosine similarity, independently of RAG."""
import json
from threading import Lock

import numpy as np

from backend import config
from backend.services.topic_embedding_service import normalize_topic_text, unit_vector


class TopicSimilarityService:
    def __init__(self, repository, embedder, *, top_k=None, threshold=None):
        self.repository = repository
        self.embedder = embedder
        self.top_k = config.TOPIC_SIMILARITY_TOP_K if top_k is None else top_k
        self.threshold = config.TOPIC_SIMILARITY_THRESHOLD if threshold is None else threshold
        self._lock = Lock()

    def _cached_vector(self, topic, text, dimension):
        try:
            cache = json.loads(topic.get("topic_embedding") or "null")
            if (not isinstance(cache, dict) or cache.get("model") != self.embedder.cache_key
                    or cache.get("text") != text):
                return None
            return unit_vector(cache["vector"], dimension)
        except (ValueError, TypeError, KeyError, OverflowError):
            return None

    def find_similar(self, title, description):
        if self.top_k < 1 or not 0 <= self.threshold <= 1:
            raise ValueError("Invalid topic similarity configuration")
        # Serialize this feature's backfill requests to avoid duplicate work per worker.
        with self._lock:
            topics = self.repository.list_for_similarity()
            if not topics:
                return {"results": [], "status": "empty_database"}
            query = unit_vector(self.embedder.encode([normalize_topic_text(title, description)])[0])
            ranked = []
            for topic in topics:
                text = normalize_topic_text(topic.get("title"), topic.get("description"))
                if not text:
                    continue
                vector = self._cached_vector(topic, text, query.size)
                if vector is None:
                    vector = unit_vector(self.embedder.encode([text])[0], query.size)
                    self.repository.save_embedding(topic, {
                        "model": self.embedder.cache_key, "text": text, "vector": vector.tolist(),
                    })
                # Both operands are normalized: dot(A, B) == cosine(A, B).
                score = float(np.clip(np.dot(query, vector), -1.0, 1.0))
                if score >= self.threshold:
                    description_text = " ".join((topic.get("description") or "").split())
                    limit = config.TOPIC_SIMILARITY_EXCERPT_CHARS
                    ranked.append({
                        "topic_id": str(topic["id"]), "title": topic["title"],
                        "description": description_text[:limit] + ("…" if len(description_text) > limit else ""),
                        "similarity_score": score,
                    })
            ranked.sort(key=lambda result: (-result["similarity_score"], result["topic_id"]))
            results = ranked[:self.top_k]
            for result in results:
                result["similarity_score"] = round(result["similarity_score"], 6)
            return {"results": results, "status": "ok" if results else "no_matches"}
