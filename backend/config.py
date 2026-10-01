import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

QDRANT_STORAGE_PATH = BASE_DIR / "qdrant_storage"
QDRANT_STORAGE_PATH.mkdir(parents=True, exist_ok=True)

# Database config (PostgreSQL)
DB_USER = os.getenv("DB_USER", "postgres")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "tttn")
DB_PASSWORD = os.getenv("DB_PASSWORD", "290404")

# Database config (MySQL / MariaDB / XAMPP)
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "nckh")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "mysql")

# Database mode: 'auto', 'mysql', 'postgres', 'sqlite'
DB_TYPE = os.getenv("DB_TYPE", "mysql")

# Fallback SQLite path if external DBs are offline
SQLITE_DB_PATH = BASE_DIR / "tttn_local.db"
SQL_SCHEMA_FILE = BASE_DIR / "TTTN.sql"
SQL_MYSQL_SCHEMA_FILE = BASE_DIR / "TTTN_mysql.sql"

# Qdrant config
QDRANT_URL = os.getenv("QDRANT_URL", "") # Empty means use embedded local storage
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "tttn_reports")

# Security & OAuth
SECRET_KEY = os.getenv("SECRET_KEY", "tttn-super-secure-secret-key-2026")
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "762943846201-2d2ag34l0svm39fugij5e3bl2g979v31.apps.googleusercontent.com")
ENABLE_CTU_EMAIL_DOMAIN_RESTRICTION = os.getenv("ENABLE_CTU_EMAIL_DOMAIN_RESTRICTION", "false").lower() == "true"

# AI keys & models
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
QWEN_MODEL_NAME = os.getenv("QWEN_MODEL_NAME", "qwen3.5:9b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")

# Local topic similarity; independent of the existing report RAG/Turnitin pipeline.
TOPIC_EMBEDDING_MODEL = os.getenv(
    "TOPIC_EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
TOPIC_EMBEDDING_REVISION = os.getenv("TOPIC_EMBEDDING_REVISION", "") or None
TOPIC_EMBEDDING_CACHE = os.getenv("TOPIC_EMBEDDING_CACHE", str(BASE_DIR / ".cache" / "topic-models"))
TOPIC_EMBEDDING_LOCAL_ONLY = os.getenv("TOPIC_EMBEDDING_LOCAL_ONLY", "false").lower() == "true"
TOPIC_EMBEDDING_BATCH_SIZE = int(os.getenv("TOPIC_EMBEDDING_BATCH_SIZE", "16"))
TOPIC_SIMILARITY_TOP_K = int(os.getenv("TOPIC_SIMILARITY_TOP_K", "5"))
TOPIC_SIMILARITY_THRESHOLD = float(os.getenv("TOPIC_SIMILARITY_THRESHOLD", "0.60"))
TOPIC_TITLE_MAX_CHARS = 500
TOPIC_DESCRIPTION_MIN_CHARS = 20
TOPIC_DESCRIPTION_MAX_CHARS = 10000
TOPIC_SIMILARITY_EXCERPT_CHARS = 300
