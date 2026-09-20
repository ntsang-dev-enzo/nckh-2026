"""Opt-in acceptance test using the actual configured model, never mock scores.

PowerShell: $env:RUN_EMBEDDING_MODEL_TESTS='1'; python -B -m unittest discover -s tests -p test_topic_embedding_model.py -v
"""
import os
import unittest

import numpy as np

from backend.services.topic_embedding_service import topic_embedding_service, normalize_topic_text


@unittest.skipUnless(os.getenv("RUN_EMBEDDING_MODEL_TESTS") == "1", "Set RUN_EMBEDDING_MODEL_TESTS=1 to run the local model")
class VietnameseEmbeddingAcceptanceTests(unittest.TestCase):
    def test_paraphrase_scores_higher_than_unrelated_topic(self):
        titles = [
            "Ứng dụng AI nhận diện khuôn mặt để điểm danh sinh viên",
            "Hệ thống điểm danh sinh viên bằng nhận dạng khuôn mặt",
            "Website quản lý bán hàng trực tuyến",
        ]
        descriptions = [
            "Sử dụng camera và trí tuệ nhân tạo để nhận diện sinh viên, tự động ghi nhận việc tham gia buổi học.",
            "Nhận dạng khuôn mặt sinh viên từ camera lớp học nhằm tự động hóa việc điểm danh và lưu kết quả tham dự.",
            "Xây dựng cửa hàng trên mạng với giỏ hàng, thanh toán trực tuyến, quản lý sản phẩm và đơn đặt hàng.",
        ]
        for label, texts in (
            ("title", titles),
            ("title + description", [normalize_topic_text(t, d) for t, d in zip(titles, descriptions)]),
        ):
            with self.subTest(input=label):
                a, b, unrelated = np.asarray(topic_embedding_service.encode(texts))
                similar_score = float(a @ b)
                unrelated_score = float(a @ unrelated)
                print(f"\n{label}: related={similar_score:.4f}, unrelated={unrelated_score:.4f}, gap={similar_score - unrelated_score:.4f}")
                self.assertGreaterEqual(similar_score, 0.70)
                self.assertGreaterEqual(similar_score - unrelated_score, 0.25)


if __name__ == "__main__":
    unittest.main()
