"""Idempotent migration to create chat_conversations and chat_messages tables.

Supports SQLite, MySQL, and PostgreSQL seamlessly.
Safe to run repeatedly.
"""
import logging

logger = logging.getLogger("chat_migration")


def ensure_chat_history_tables(database):
    """Creates chat_conversations and chat_messages tables if they do not exist."""
    is_mysql = database.engine_type == "mysql"
    is_sqlite = database.engine_type == "sqlite"

    text_type = "LONGTEXT" if is_mysql else "TEXT"
    time_default = "CURRENT_TIMESTAMP"

    if is_sqlite:
        database.execute(f"""
            CREATE TABLE IF NOT EXISTS chat_conversations (
                id TEXT PRIMARY KEY,
                owner_user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT {time_default},
                updated_at TIMESTAMP DEFAULT {time_default}
            )
        """)
        database.execute(f"""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                sender TEXT NOT NULL,
                content {text_type} NOT NULL,
                sources {text_type} NULL,
                internal_links {text_type} NULL,
                created_at TIMESTAMP DEFAULT {time_default}
            )
        """)
        # Tạo index cho SQLite
        try:
            database.execute("CREATE INDEX IF NOT EXISTS idx_chat_conv_owner ON chat_conversations(owner_user_id)")
            database.execute("CREATE INDEX IF NOT EXISTS idx_chat_msg_conv ON chat_messages(conversation_id)")
        except Exception:
            pass

    elif is_mysql:
        database.execute(f"""
            CREATE TABLE IF NOT EXISTS chat_conversations (
                id VARCHAR(50) PRIMARY KEY,
                owner_user_id VARCHAR(50) NOT NULL,
                role VARCHAR(20) NOT NULL,
                title VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT {time_default},
                updated_at TIMESTAMP DEFAULT {time_default} ON UPDATE {time_default},
                INDEX idx_chat_conv_owner (owner_user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        database.execute(f"""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id VARCHAR(50) PRIMARY KEY,
                conversation_id VARCHAR(50) NOT NULL,
                sender VARCHAR(20) NOT NULL,
                content {text_type} NOT NULL,
                sources {text_type} NULL,
                internal_links {text_type} NULL,
                created_at TIMESTAMP DEFAULT {time_default},
                INDEX idx_chat_msg_conv (conversation_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)

    else:
        # PostgreSQL
        database.execute(f"""
            CREATE TABLE IF NOT EXISTS chat_conversations (
                id VARCHAR(50) PRIMARY KEY,
                owner_user_id VARCHAR(50) NOT NULL,
                role VARCHAR(20) NOT NULL,
                title VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT {time_default},
                updated_at TIMESTAMP DEFAULT {time_default}
            )
        """)
        database.execute(f"""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id VARCHAR(50) PRIMARY KEY,
                conversation_id VARCHAR(50) NOT NULL,
                sender VARCHAR(20) NOT NULL,
                content TEXT NOT NULL,
                sources TEXT NULL,
                internal_links TEXT NULL,
                created_at TIMESTAMP DEFAULT {time_default}
            )
        """)
        try:
            database.execute("CREATE INDEX IF NOT EXISTS idx_chat_conv_owner ON chat_conversations(owner_user_id)")
            database.execute("CREATE INDEX IF NOT EXISTS idx_chat_msg_conv ON chat_messages(conversation_id)")
        except Exception:
            pass

    logger.info(f"[{database.engine_type}] chat_conversations and chat_messages verified/created.")


if __name__ == "__main__":
    from backend.database import db
    ensure_chat_history_tables(db)
    print(f"[{db.engine_type}] Chat tables created successfully.")

