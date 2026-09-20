"""Add a nullable JSON-as-text cache to topics; safe to run repeatedly.

Run: python -B -m backend.migrations.topic_embeddings
No seed data, new table, vector extension, or model download is required.
"""


def ensure_topic_embedding_column(database):
    if database.engine_type == "sqlite":
        columns = {row["name"] for row in database.fetch_all("PRAGMA table_info(topics)")}
    elif database.engine_type == "mysql":
        columns = {row["Field"] for row in database.fetch_all("SHOW COLUMNS FROM topics")}
    else:
        columns = {row["column_name"] for row in database.fetch_all(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = 'topics'"
        )}
    if not columns:
        raise RuntimeError("Bảng topics chưa tồn tại; cần khởi tạo database hiện có trước.")
    if "topic_embedding" not in columns:
        storage_type = "LONGTEXT" if database.engine_type == "mysql" else "TEXT"
        try:
            database.execute(f"ALTER TABLE topics ADD COLUMN topic_embedding {storage_type} NULL")
        except Exception:
            # Another startup worker may have added the column concurrently.
            database.fetch_all("SELECT topic_embedding FROM topics WHERE 1 = 0")


if __name__ == "__main__":
    from backend.database import db

    ensure_topic_embedding_column(db)
    print(f"[{db.engine_type}] topics.topic_embedding is ready.")
