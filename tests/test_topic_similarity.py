"""Similarity unit/API tests use an isolated SQLite database and synthetic vectors.

Real Vietnamese semantic quality is tested separately in test_topic_embedding_model.py.
"""
import importlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
import numpy as np

from backend import config
from backend.migrations.topic_embeddings import ensure_topic_embedding_column
from backend.repositories.topic_repository import TopicRepository
from backend.schemas.topic_similarity import TopicSimilarityRequest
from backend.services.topic_embedding_service import (
    EmbeddingUnavailableError, TopicEmbeddingService, normalize_topic_text, unit_vector, topic_embedding_service,
)
from backend.services.topic_similarity_service import TopicSimilarityService
from frontend import api_client


class TopicSimilarityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # DatabaseManager connects at import time. Redirect it before importing
        # any router; never initialize, migrate or write the user's database.
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        path = Path(cls.temp.name) / "test.db"
        with sqlite3.connect(path) as conn:
            conn.execute("CREATE TABLE test_marker (id INTEGER)")
        conn.close()
        with patch.object(config, "DB_TYPE", "sqlite"), patch.object(config, "SQLITE_DB_PATH", path):
            cls.database_module = importlib.import_module("backend.database")
            cls.routes = importlib.import_module("backend.routers.topics")
            cls.proposals = importlib.import_module("backend.routers.proposals")
        cls.db = cls.database_module.db
        if getattr(cls.db, "sqlite_conn", None):
            cls.db.sqlite_conn.close()
        cls.addClassCleanup(lambda: getattr(cls.db, "sqlite_conn", None) and cls.db.sqlite_conn.close())

    def setUp(self):
        self.orig_engine = self.db.engine_type
        self.db.engine_type = "sqlite"
        self.db.sqlite_conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.sqlite_conn.row_factory = sqlite3.Row
        def _restore():
            if getattr(self.db, "sqlite_conn", None):
                self.db.sqlite_conn.close()
            self.db.engine_type = self.orig_engine
        self.addCleanup(_restore)
        self.db.sqlite_conn.executescript("""
            CREATE TABLE topics (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT,
                teacher_id TEXT, status TEXT, semester_id TEXT, semester TEXT,
                max_students INTEGER, department TEXT, date TEXT, type TEXT,
                tasks TEXT, file_content TEXT, similarity_score REAL, student_id TEXT
            );
            CREATE TABLE users (id TEXT, name TEXT, email TEXT, username TEXT, class_id TEXT, role TEXT);
            CREATE TABLE topic_students (topic_id TEXT, student_id TEXT, status TEXT DEFAULT 'approved');
            CREATE TABLE system_config (max_topics_per_student INTEGER, register_deadline TEXT);
            CREATE TABLE proposals (id TEXT, student_id TEXT, teacher_id TEXT, topic_title TEXT, description TEXT, status TEXT, type TEXT);
            CREATE TABLE notifications (user_id TEXT, title TEXT, message TEXT, type TEXT);
        """)
        ensure_topic_embedding_column(self.db)
        self.repo = TopicRepository(self.db)
        self.embedder = Mock(cache_key="test-model-v1")
        self.embedder.encode.return_value = [[1.0, 0.0]]
        self.service = TopicSimilarityService(self.repo, self.embedder, threshold=0.5, top_k=2)
        self.route_patch = patch.object(self.routes, "topic_similarity_service", self.service)
        self.route_patch.start()
        self.addCleanup(self.route_patch.stop)
        app = FastAPI()
        app.include_router(self.routes.router)
        app.include_router(self.proposals.router)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.payload = {"title": "Đề tài thử nghiệm", "description": "Mô tả mục tiêu và phương pháp nghiên cứu của đề tài."}

    def add_topic(self, topic_id="a", title="Đề tài A", description="Mô tả đã có", cache=None):
        self.db.execute(
            "INSERT INTO topics (id, title, description, topic_embedding, max_students) VALUES (%s, %s, %s, %s, 2)",
            (topic_id, title, description, cache),
        )

    def test_migration_is_additive_and_idempotent(self):
        self.add_topic()
        ensure_topic_embedding_column(self.db)
        ensure_topic_embedding_column(self.db)
        self.assertEqual(self.repo.list_for_similarity()[0]["title"], "Đề tài A")
        names = [r["name"] for r in self.db.fetch_all("PRAGMA table_info(topics)")]
        self.assertEqual(names.count("topic_embedding"), 1)

    def test_empty_database_does_not_load_model(self):
        response = self.client.post("/api/topics/similar", json=self.payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"results": [], "status": "empty_database"})
        self.embedder.encode.assert_not_called()

    def test_request_validation_before_model_or_database_work(self):
        for change in ({"title": "   "}, {"description": ""}, {"description": "ngắn"},
                       {"description": "a" + " " * 30}, {"description": "a" * 10001},
                       {"title": "a" * 501}, {"description": None}):
            with self.subTest(change=list(change)):
                response = self.client.post("/api/topics/similar", json={**self.payload, **change})
                self.assertEqual(response.status_code, 422)
        self.embedder.encode.assert_not_called()

    def test_backfill_reuse_and_title_description_changes(self):
        self.add_topic()
        self.assertEqual(self.service.find_similar(**self.payload)["results"][0]["topic_id"], "a")
        self.assertEqual(self.embedder.encode.call_count, 2)  # query + missing topic
        self.embedder.reset_mock()
        self.service.find_similar(**self.payload)
        self.assertEqual(self.embedder.encode.call_count, 1)  # cached topic reused
        for field in ("title", "description"):
            self.embedder.reset_mock()
            response = self.client.patch("/api/topics/a", json={field: "Nội dung được thay đổi"})
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("topic_embedding", response.json())
            self.service.find_similar(**self.payload)
            self.assertEqual(self.embedder.encode.call_count, 2)
        self.embedder.cache_key = "new-model-v2"
        self.embedder.reset_mock()
        self.service.find_similar(**self.payload)
        self.assertEqual(self.embedder.encode.call_count, 2)

    def test_corrupt_vectors_are_repaired(self):
        self.add_topic()
        text = normalize_topic_text("Đề tài A", "Mô tả đã có")
        invalid = ["broken json", "null", "[]", *[
            json.dumps({"model": self.embedder.cache_key, "text": text, "vector": vec})
            for vec in ([0, 0], [1, 2, 3], [float("nan"), 1], [float("inf"), 1], [[1, 2]], None)
        ]]
        for value in invalid:
            with self.subTest(value=value):
                self.db.execute("UPDATE topics SET topic_embedding = %s", (value,))
                self.embedder.reset_mock()
                self.service.find_similar(**self.payload)
                self.assertEqual(self.embedder.encode.call_count, 2)
                cache = json.loads(self.repo.list_for_similarity()[0]["topic_embedding"])
                self.assertEqual(cache["vector"], [1, 0])

    def test_cosine_ranking_top_k_and_threshold(self):
        for topic_id in ("a", "b", "c", "d"):
            self.add_topic(topic_id)
        # Deliberately non-unit inputs verify division by both norms.
        self.embedder.encode.side_effect = [
            [[10, 0]], [[3, 4]], [[8, 1]], [[5, 0]], [[0, 7]],
        ]
        data = self.service.find_similar(**self.payload)
        self.assertEqual([r["topic_id"] for r in data["results"]], ["c", "b"])
        self.assertEqual(data["results"][0]["similarity_score"], 1)
        self.assertAlmostEqual(data["results"][1]["similarity_score"], 8 / np.sqrt(65), places=6)
        self.embedder.encode.side_effect = None
        self.embedder.encode.return_value = [[-1, 0]]
        self.assertEqual(self.service.find_similar(**self.payload), {"results": [], "status": "no_matches"})

    def test_legacy_null_description_and_concurrent_cache_write(self):
        self.add_topic(description=None)
        self.service.find_similar(**self.payload)
        stale_topic = self.repo.list_for_similarity()[0]
        self.db.execute("UPDATE topics SET title = %s WHERE id = %s", ("Changed", "a"))
        self.assertEqual(self.repo.save_embedding(stale_topic, {"vector": [0, 1]}), 0)

    def test_create_and_approved_proposal_are_lazily_indexed(self):
        created = self.client.post("/api/topics", json={"id": "created", **self.payload})
        self.assertEqual(created.status_code, 201)
        self.embedder.encode.assert_not_called()
        self.db.execute(
            "INSERT INTO proposals (id, topic_title, description, status) VALUES (%s, %s, %s, %s)",
            ("p", "Đề xuất được duyệt", "Mô tả của đề xuất được duyệt", "Chờ duyệt"),
        )
        self.assertEqual(self.client.patch("/api/proposals/p", json={"status": "Đã duyệt"}).status_code, 200)
        self.assertEqual(len(self.repo.list_for_similarity()), 2)
        self.service.find_similar(**self.payload)
        self.assertTrue(all(r["topic_embedding"] for r in self.repo.list_for_similarity()))
        self.assertEqual(self.embedder.encode.call_count, 3)

    def test_model_and_database_failures_return_503(self):
        self.add_topic()
        self.embedder.encode.side_effect = EmbeddingUnavailableError("Model tạm thời chưa sẵn sàng.")
        with self.assertLogs("backend.routers.topics", level="ERROR"):
            response = self.client.post("/api/topics/similar", json=self.payload)
        self.assertEqual(response.status_code, 503)
        self.assertIn("chưa sẵn sàng", response.json()["detail"])
        with patch.object(self.repo, "list_for_similarity", side_effect=RuntimeError("private db details")):
            with self.assertLogs("backend.routers.topics", level="ERROR"):
                response = self.client.post("/api/topics/similar", json=self.payload)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private db details", response.text)

    def test_registration_still_works_after_similarity_check(self):
        self.add_topic()
        self.db.execute("INSERT INTO users (id, name, username, role) VALUES ('s', 'Student', 's', 'student')")
        self.service.find_similar(**self.payload)
        response = self.client.post("/api/topics/a/register", json={"studentId": "s"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["topic"]["studentIds"], ["s"])

    @unittest.skipUnless(os.getenv("RUN_EMBEDDING_MODEL_TESTS") == "1", "Opt-in real-model API test")
    def test_real_model_api_and_persistent_cache(self):
        self.add_topic("face", "Hệ thống điểm danh sinh viên bằng nhận dạng khuôn mặt",
                       "Nhận dạng khuôn mặt sinh viên từ camera lớp học để tự động lưu kết quả điểm danh.")
        self.add_topic("shop", "Website quản lý bán hàng trực tuyến",
                       "Website cung cấp giỏ hàng, thanh toán, quản lý sản phẩm và các đơn đặt hàng.")
        self.service.embedder = topic_embedding_service
        self.service.threshold = 0.60
        payload = {"title": "Ứng dụng AI nhận diện khuôn mặt để điểm danh sinh viên",
                   "description": "Sử dụng camera và trí tuệ nhân tạo để nhận diện sinh viên, tự động điểm danh buổi học."}
        with patch.object(topic_embedding_service, "encode", wraps=topic_embedding_service.encode) as encode:
            first = self.client.post("/api/topics/similar", json=payload)
            self.assertEqual(first.status_code, 200)
            self.assertEqual([r["topic_id"] for r in first.json()["results"]], ["face"])
            self.assertGreater(first.json()["results"][0]["similarity_score"], 0.70)
            self.assertEqual(encode.call_count, 3)
            encode.reset_mock()
            second = self.client.post("/api/topics/similar", json=payload)
            self.assertEqual(first.json(), second.json())
            self.assertEqual(encode.call_count, 1)
        self.assertTrue(all(row["topic_embedding"] for row in self.repo.list_for_similarity()))


class EmbeddingUtilityTests(unittest.TestCase):
    def test_vietnamese_normalization_and_cosine(self):
        self.assertEqual(normalize_topic_text("  Đề   tài ", " mô tả\n mới "), "Đề tài\nmô tả mới")
        self.assertAlmostEqual(float(np.dot(unit_vector([3, 4]), unit_vector([0, 10]))), 0.8)
        for vector in ([0, 0], [float("nan"), 1], []):
            with self.assertRaises(ValueError):
                unit_vector(vector)

    def test_lazy_load_once_and_chunk_all_long_text(self):
        service = TopicEmbeddingService()
        self.assertIsNone(service._model)
        tokenizer = Mock()
        tokenizer.num_special_tokens_to_add.return_value = 2
        tokenizer.encode.return_value = list(range(10))
        tokenizer.decode.side_effect = lambda ids, **kwargs: " ".join(map(str, ids))
        model = Mock(tokenizer=tokenizer, max_seq_length=6)
        model.encode.return_value = np.array([[1, 0], [1, 0], [0, 1]])
        module = Mock()
        module.SentenceTransformer.return_value = model
        with patch.dict("sys.modules", {"sentence_transformers": module}):
            result = service.encode(["Long description"])[0]
            service.encode(["Another description"])
        module.SentenceTransformer.assert_called_once()
        self.assertEqual(model.encode.call_args.args[0], ["0 1 2 3", "4 5 6 7", "8 9"])
        np.testing.assert_allclose(result, unit_vector([8, 2]))

    def test_load_failure_has_no_hash_fallback(self):
        service = TopicEmbeddingService()
        with patch.object(service, "_load_model", side_effect=RuntimeError("download error")):
            with self.assertRaises(EmbeddingUnavailableError):
                service.encode(["Đề tài tiếng Việt"])


class SimilarityClientTests(unittest.TestCase):
    def test_errors_are_not_treated_as_no_matches(self):
        import requests
        for exc in (requests.Timeout(), requests.ConnectionError()):
            with patch.object(api_client.requests, "post", side_effect=exc):
                ok, message = api_client.find_similar_topics("Tên", "Mô tả")
            self.assertFalse(ok)
            self.assertIsInstance(message, str)
        for status_code, body in (
            (500, {"detail": "internal details"}),
            (503, {"detail": "Chưa sẵn sàng"}),
            (422, {"detail": [{"msg": "Value error, Mô tả quá ngắn"}]}),
            (200, {"unexpected": []}),
            (200, {"status": "ok", "results": [{"title": "Bad score", "similarity_score": "oops"}]}),
        ):
            response = Mock(status_code=status_code, text="server error")
            response.json.return_value = body
            with patch.object(api_client.requests, "post", return_value=response):
                ok, message = api_client.find_similar_topics("Tên", "Mô tả")
            self.assertFalse(ok)
            self.assertNotIn("internal details", message)


if __name__ == "__main__":
    unittest.main()
