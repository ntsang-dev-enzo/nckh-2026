import os
import re
import json
import sqlite3
import threading
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
try:
    import pymysql
    import pymysql.cursors
except ImportError:
    pymysql = None

from backend import config

class DatabaseManager:
    def __init__(self):
        self.engine_type = "sqlite" # "postgres", "mysql", "sqlite"
        self._lock = threading.Lock()
        self.pg_pool = None
        self.mysql_conn = None
        self.sqlite_conn = None
        self.init_connection()

    @property
    def is_postgres(self):
        return self.engine_type == "postgres"

    @property
    def is_mysql(self):
        return self.engine_type == "mysql"

    def init_connection(self):
        """Initializes DB connection according to config.DB_TYPE (auto, postgres, mysql, sqlite)."""
        db_mode = config.DB_TYPE.lower()

        if db_mode == "postgres":
            if self._try_postgres(): return
            self._init_sqlite()
        elif db_mode == "mysql":
            if self._try_mysql(): return
            self._init_sqlite()
        elif db_mode == "sqlite":
            self._init_sqlite()
        else:
            # Auto mode: try PostgreSQL -> try MySQL -> fallback to SQLite
            if self._try_postgres():
                return
            if self._try_mysql():
                return
            self._init_sqlite()

    def _try_postgres(self) -> bool:
        try:
            self.pg_pool = psycopg2.pool.SimpleConnectionPool(
                minconn=1,
                maxconn=20,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                host=config.DB_HOST,
                port=config.DB_PORT,
                database=config.DB_NAME,
                connect_timeout=2
            )
            conn = self.pg_pool.getconn()
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
            self.pg_pool.putconn(conn)
            self.engine_type = "postgres"
            print("[Database] Successfully connected to PostgreSQL!")
            self._ensure_pg_tables()
            return True
        except Exception as e:
            # PostgreSQL unavailable
            return False

    def _try_mysql(self) -> bool:
        if pymysql is None:
            return False
        try:
            self.mysql_conn = pymysql.connect(
                host=config.MYSQL_HOST,
                port=config.MYSQL_PORT,
                user=config.MYSQL_USER,
                password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE,
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=2,
                autocommit=True
            )
            self.engine_type = "mysql"
            print(f"[Database] Successfully connected to MySQL at {config.MYSQL_HOST}:{config.MYSQL_PORT}/{config.MYSQL_DATABASE}!")
            try:
                with self.mysql_conn.cursor() as cur:
                    cur.execute("SET SESSION max_allowed_packet = 67108864;")
            except Exception:
                pass
            self._ensure_mysql_tables()
            return True
        except Exception as e:
            # MySQL unavailable
            return False

    def _ensure_mysql_connection(self):
        try:
            if not self.mysql_conn:
                self._try_mysql()
            else:
                self.mysql_conn.ping(reconnect=True)
        except Exception:
            self._try_mysql()

    def _ensure_mysql_tables(self):
        try:
            with self.mysql_conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS topic_reports (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        topic_id VARCHAR(50) NOT NULL,
                        student_id VARCHAR(50),
                        file_name VARCHAR(255),
                        file_type VARCHAR(100),
                        file_content LONGTEXT,
                        extracted_text LONGTEXT,
                        summary LONGTEXT,
                        grade DECIMAL(5,2),
                        comments TEXT,
                        status VARCHAR(50) DEFAULT 'uploaded',
                        attachments JSON,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
                        FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                cur.execute("""
                    SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'topic_reports' AND COLUMN_NAME = 'summary';
                """, (config.MYSQL_DATABASE,))
                if not cur.fetchone():
                    try:
                        cur.execute("ALTER TABLE topic_reports ADD COLUMN summary LONGTEXT AFTER extracted_text;")
                        print("[Database] Added summary column to topic_reports in MySQL.")
                    except Exception as ex:
                        print(f"[Database] MySQL alter summary note: {ex}")
                cur.execute("""
                    SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'topic_students' AND COLUMN_NAME = 'status';
                """, (config.MYSQL_DATABASE,))
                if not cur.fetchone():
                    try:
                        cur.execute("ALTER TABLE topic_students ADD COLUMN status VARCHAR(20) DEFAULT 'approved';")
                        print("[Database] Added status column to topic_students in MySQL.")
                    except Exception as ex:
                        print(f"[Database] MySQL alter topic_students status note: {ex}")
        except Exception as err:
            print(f"[Database] MySQL ensure tables note: {err}")

    def _ensure_pg_tables(self):
        conn = self.pg_pool.getconn()
        try:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS faculty VARCHAR(100);")
                cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS faculty_id VARCHAR(50);")
                cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS academic_rank VARCHAR(100);")
                cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_attempts INT DEFAULT 0;")
                cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS lockout_until TIMESTAMP;")
                cur.execute("ALTER TABLE majors ADD COLUMN IF NOT EXISTS description TEXT;")
                cur.execute("ALTER TABLE classes ADD COLUMN IF NOT EXISTS faculty_id VARCHAR(50);")
                cur.execute("ALTER TABLE classes ADD COLUMN IF NOT EXISTS major_id VARCHAR(50);")
                cur.execute("ALTER TABLE classes ADD COLUMN IF NOT EXISTS academic_year VARCHAR(20);")
                cur.execute("ALTER TABLE topics ADD COLUMN IF NOT EXISTS semester_id VARCHAR(50);")
                cur.execute("ALTER TABLE topics ADD COLUMN IF NOT EXISTS semester VARCHAR(100);")
                cur.execute("ALTER TABLE topics ADD COLUMN IF NOT EXISTS type VARCHAR(50);")
                cur.execute("ALTER TABLE topics ADD COLUMN IF NOT EXISTS tasks JSONB DEFAULT '[]';")
                cur.execute("ALTER TABLE topic_students ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'approved';")
                cur.execute("ALTER TABLE topic_students ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS notifications (
                        id SERIAL PRIMARY KEY,
                        user_id VARCHAR(50) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        title TEXT NOT NULL,
                        message TEXT NOT NULL,
                        type VARCHAR(50) DEFAULT 'info',
                        is_read BOOLEAN DEFAULT false,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)
                cur.execute("ALTER TABLE grades ADD COLUMN IF NOT EXISTS comments TEXT;")
                cur.execute("ALTER TABLE grades ADD COLUMN IF NOT EXISTS advisor_comment TEXT;")
                cur.execute("ALTER TABLE grades ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();")
                cur.execute("ALTER TABLE topic_reports ADD COLUMN IF NOT EXISTS summary TEXT;")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS topic_reports (
                        id SERIAL PRIMARY KEY,
                        topic_id VARCHAR(50) NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
                        student_id VARCHAR(50) REFERENCES users(id) ON DELETE CASCADE,
                        file_name VARCHAR(255),
                        file_type VARCHAR(100),
                        file_content TEXT,
                        extracted_text TEXT,
                        summary TEXT,
                        grade NUMERIC(5,2),
                        comments TEXT,
                        status VARCHAR(50) DEFAULT 'uploaded',
                        attachments JSONB DEFAULT '[]',
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)
        except Exception as err:
            pass
        finally:
            self.pg_pool.putconn(conn)

    def _init_sqlite(self):
        self.engine_type = "sqlite"
        db_exists = config.SQLITE_DB_PATH.exists()
        self.sqlite_conn = sqlite3.connect(str(config.SQLITE_DB_PATH), check_same_thread=False)
        self.sqlite_conn.row_factory = sqlite3.Row
        
        if not db_exists or os.path.getsize(config.SQLITE_DB_PATH) == 0:
            print("[Database] Initializing tables and seed data from TTTN.sql into SQLite...")
            self._apply_sql_to_sqlite()

        cur = self.sqlite_conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id VARCHAR(50),
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                type VARCHAR(50) DEFAULT 'info',
                is_read BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS topic_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id VARCHAR(50),
                student_id VARCHAR(50),
                file_name VARCHAR(255),
                file_type VARCHAR(100),
                file_content TEXT,
                extracted_text TEXT,
                summary TEXT,
                grade NUMERIC,
                comments TEXT,
                status VARCHAR(50) DEFAULT 'uploaded',
                attachments TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        # Migration check for existing SQLite databases
        cols = [r[1] for r in cur.execute("PRAGMA table_info(topic_reports)").fetchall()]
        if "summary" not in cols:
            try:
                cur.execute("ALTER TABLE topic_reports ADD COLUMN summary TEXT")
            except Exception:
                pass
        cols_ts = [r[1] for r in cur.execute("PRAGMA table_info(topic_students)").fetchall()]
        if "status" not in cols_ts:
            try:
                cur.execute("ALTER TABLE topic_students ADD COLUMN status VARCHAR(20) DEFAULT 'approved'")
            except Exception:
                pass
        if "created_at" not in cols_ts:
            try:
                cur.execute("ALTER TABLE topic_students ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            except Exception:
                pass
        self.sqlite_conn.commit()

    def _apply_sql_to_sqlite(self):
        if not config.SQL_SCHEMA_FILE.exists():
            return
        with open(config.SQL_SCHEMA_FILE, "r", encoding="utf-8") as f:
            raw_sql = f.read()

        adapted_sql = raw_sql.replace("JSONB DEFAULT '[]'", "TEXT DEFAULT '[]'")
        adapted_sql = adapted_sql.replace("JSONB", "TEXT")
        adapted_sql = adapted_sql.replace("NUMERIC", "REAL")
        adapted_sql = re.sub(r"SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT", adapted_sql)

        cur = self.sqlite_conn.cursor()
        for stmt in adapted_sql.split(";"):
            stmt = stmt.strip()
            if stmt:
                try:
                    cur.execute(stmt)
                except Exception:
                    pass
        
        try: cur.execute("ALTER TABLE users ADD COLUMN failed_attempts INT DEFAULT 0")
        except: pass
        try: cur.execute("ALTER TABLE users ADD COLUMN lockout_until TIMESTAMP")
        except: pass
        try: cur.execute("ALTER TABLE topic_students ADD COLUMN status VARCHAR(20) DEFAULT 'approved'")
        except: pass
        try: cur.execute("ALTER TABLE topic_students ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        except: pass

        cur.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id VARCHAR(50),
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                type VARCHAR(50) DEFAULT 'info',
                is_read BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS topic_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id VARCHAR(50),
                student_id VARCHAR(50),
                file_name VARCHAR(255),
                file_type VARCHAR(100),
                file_content TEXT,
                extracted_text TEXT,
                summary TEXT,
                grade NUMERIC,
                comments TEXT,
                status VARCHAR(50) DEFAULT 'uploaded',
                attachments TEXT DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cols = [r[1] for r in cur.execute("PRAGMA table_info(topic_reports)").fetchall()]
        if "summary" not in cols:
            try:
                cur.execute("ALTER TABLE topic_reports ADD COLUMN summary TEXT")
            except Exception:
                pass
        self.sqlite_conn.commit()
        print("[Database] SQLite is ready with tables and initial seed data!")

    def _format_query_for_sqlite(self, query: str, params: tuple):
        sqlite_query = query.replace("%s", "?")
        sqlite_query = re.sub(r"\bILIKE\b", "LIKE", sqlite_query, flags=re.IGNORECASE)
        sqlite_query = re.sub(r"\bNOW\(\)", "CURRENT_TIMESTAMP", sqlite_query, flags=re.IGNORECASE)
        return sqlite_query, params

    def _format_query(self, query: str, params: tuple):
        if self.engine_type in ["postgres", "mysql"]:
            return query, params
        else:
            return self._format_query_for_sqlite(query, params)

    def fetch_all(self, query: str, params: tuple = ()):
        formatted_query, formatted_params = self._format_query(query, params)
        if self.engine_type == "postgres":
            conn = self.pg_pool.getconn()
            try:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(formatted_query, formatted_params)
                    return [dict(r) for r in cur.fetchall()]
            finally:
                self.pg_pool.putconn(conn)
        elif self.engine_type == "mysql":
            with self._lock:
                self._ensure_mysql_connection()
                try:
                    with self.mysql_conn.cursor() as cur:
                        cur.execute(formatted_query, formatted_params)
                        return [dict(r) for r in cur.fetchall()]
                except (pymysql.OperationalError, pymysql.InternalError):
                    self._try_mysql()
                    with self.mysql_conn.cursor() as cur:
                        cur.execute(formatted_query, formatted_params)
                        return [dict(r) for r in cur.fetchall()]
        else:
            with self._lock:
                cur = self.sqlite_conn.cursor()
                cur.execute(formatted_query, formatted_params)
                return [dict(r) for r in cur.fetchall()]

    def fetch_one(self, query: str, params: tuple = ()):
        rows = self.fetch_all(query, params)
        return rows[0] if rows else None

    def execute(self, query: str, params: tuple = ()):
        formatted_query, formatted_params = self._format_query(query, params)
        if self.engine_type == "postgres":
            conn = self.pg_pool.getconn()
            try:
                conn.autocommit = True
                with conn.cursor() as cur:
                    cur.execute(formatted_query, formatted_params)
                    return cur.rowcount
            finally:
                self.pg_pool.putconn(conn)
        elif self.engine_type == "mysql":
            with self._lock:
                self._ensure_mysql_connection()
                try:
                    with self.mysql_conn.cursor() as cur:
                        return cur.execute(formatted_query, formatted_params)
                except (pymysql.OperationalError, pymysql.InternalError):
                    self._try_mysql()
                    with self.mysql_conn.cursor() as cur:
                        return cur.execute(formatted_query, formatted_params)
        else:
            with self._lock:
                cur = self.sqlite_conn.cursor()
                cur.execute(formatted_query, formatted_params)
                self.sqlite_conn.commit()
                return cur.rowcount

    def execute_returning_id(self, query: str, params: tuple = (), id_column: str = "id"):
        formatted_query, formatted_params = self._format_query(query, params)
        if self.engine_type == "postgres":
            if "RETURNING" not in formatted_query.upper():
                formatted_query += f" RETURNING {id_column}"
            conn = self.pg_pool.getconn()
            try:
                conn.autocommit = True
                with conn.cursor() as cur:
                    cur.execute(formatted_query, formatted_params)
                    res = cur.fetchone()
                    return res[0] if res else None
            finally:
                self.pg_pool.putconn(conn)
        elif self.engine_type == "mysql":
            with self._lock:
                self._ensure_mysql_connection()
                clean_query = re.sub(r"\s+RETURNING\s+.*$", "", formatted_query, flags=re.IGNORECASE)
                try:
                    with self.mysql_conn.cursor() as cur:
                        cur.execute(clean_query, formatted_params)
                        return cur.lastrowid
                except Exception as err:
                    print(f"[Database] MySQL execute_returning_id retry: {err}")
                    self._try_mysql()
                    try:
                        with self.mysql_conn.cursor() as cur:
                            cur.execute(clean_query, formatted_params)
                            return cur.lastrowid
                    except Exception as err2:
                        print(f"[Database] MySQL execute_returning_id failed, fallback sqlite: {err2}")
                        if not self.sqlite_conn:
                            self._init_sqlite()
                        cur = self.sqlite_conn.cursor()
                        sq_query, sq_params = self._format_query_for_sqlite(clean_query, formatted_params)
                        cur.execute(sq_query, sq_params)
                        self.sqlite_conn.commit()
                        return cur.lastrowid
        else:
            with self._lock:
                if not self.sqlite_conn:
                    self._init_sqlite()
                cur = self.sqlite_conn.cursor()
                clean_query = re.sub(r"\s+RETURNING\s+.*$", "", formatted_query, flags=re.IGNORECASE)
                cur.execute(clean_query, formatted_params)
                self.sqlite_conn.commit()
                return cur.lastrowid

    def _ensure_mysql_connection(self):
        try:
            if not self.mysql_conn or not getattr(self.mysql_conn, "open", True):
                self._try_mysql()
            else:
                self.mysql_conn.ping()
        except Exception:
            self._try_mysql()

db = DatabaseManager()
