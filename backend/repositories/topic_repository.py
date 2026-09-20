"""Use the existing database and parameter conventions; no vector database needed."""
import json


class TopicRepository:
    def __init__(self, database):
        self.db = database

    def list_for_similarity(self):
        return self.db.fetch_all(
            "SELECT id, title, description, topic_embedding FROM topics ORDER BY id"
        )

    def save_embedding(self, topic, cache):
        # Do not overwrite the cache for a title/description edited during encoding.
        return self.db.execute(
            "UPDATE topics SET topic_embedding = %s WHERE id = %s "
            "AND title = %s AND COALESCE(description, '') = %s",
            (json.dumps(cache, ensure_ascii=False, allow_nan=False), topic["id"],
             topic["title"], topic.get("description") or ""),
        )
