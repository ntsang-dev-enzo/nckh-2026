import sys
import re
import os
from pathlib import Path
from backend import config

def migrate_mysql():
    import pymysql

    db_name = config.MYSQL_DATABASE
    print(f"=======================================================")
    print(f"  DANG MIGRATION CSDL MYSQL: {db_name}")
    print(f"  Host: {config.MYSQL_HOST}:{config.MYSQL_PORT} | User: {config.MYSQL_USER}")
    print(f"=======================================================")

    # 1. Connect without selecting database to ensure DB exists
    try:
        conn = pymysql.connect(
            host=config.MYSQL_HOST,
            port=config.MYSQL_PORT,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            charset="utf8mb4",
            autocommit=True
        )
    except Exception as e:
        print(f"❌ Khong the ket noi toi MySQL: {e}")
        return False

    with conn.cursor() as cur:
        print(f"[*] Tao Database '{db_name}' neu chua co...")
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        cur.execute(f"USE `{db_name}`;")

    # 2. Read schema file TTTN_mysql.sql
    sql_file = config.SQL_MYSQL_SCHEMA_FILE
    if not sql_file.exists():
        print(f"❌ Khong tim thay file {sql_file}")
        return False

    with open(sql_file, "r", encoding="utf-8") as f:
        sql_content = f.read()

    # Dynamically replace 'USE tttn;' with 'USE `<db_name>`;' if database name differs
    sql_content = re.sub(r"CREATE DATABASE IF NOT EXISTS \w+.*?;", "", sql_content, flags=re.IGNORECASE)
    sql_content = re.sub(r"USE \w+;", f"USE `{db_name}`;", sql_content, flags=re.IGNORECASE)

    # 3. Split statements and execute
    statements = [s.strip() for s in sql_content.split(";") if s.strip()]
    success_count = 0
    with conn.cursor() as cur:
        for stmt in statements:
            # Skip comments-only
            lines = [l for l in stmt.split("\n") if not l.strip().startswith("--")]
            clean_stmt = "\n".join(lines).strip()
            if not clean_stmt:
                continue
            try:
                cur.execute(clean_stmt)
                success_count += 1
            except Exception as e:
                # Print warning for individual failures if any
                print(f"[Warning] Cau lenh bi bo qua hoac loi: {e}")

    # 4. Check tables
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES;")
        tables = [t[0] for t in cur.fetchall()]
        cur.execute("SELECT COUNT(*) FROM users;")
        user_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM topics;")
        topic_count = cur.fetchone()[0]

    conn.close()

    print(f"\n[OK] MIGRATION THANH CONG!")
    print(f"   - Database: `{db_name}`")
    print(f"   - So luong bang da tao: {len(tables)} ({', '.join(tables[:6])}...)")
    print(f"   - Tai khoan mau da nap: {user_count} users (admin, gv001, B2113333,...)")
    print(f"   - De tai mau da nap: {topic_count} topics")
    print(f"=======================================================\n")
    return True

def migrate_postgres():
    import psycopg2
    print(f"[*] Dang migration vao PostgreSQL: {config.DB_NAME}...")
    try:
        conn = psycopg2.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            with open(config.SQL_SCHEMA_FILE, "r", encoding="utf-8") as f:
                cur.execute(f.read())
        conn.close()
        print("[OK] Migration PostgreSQL thanh cong!")
        return True
    except Exception as e:
        print(f"[FAIL] Loi PostgreSQL: {e}")
        return False

def migrate_sqlite():
    print(f"[*] Dang khoi tao file SQLite {config.SQLITE_DB_PATH}...")
    from backend.database import db
    db._init_sqlite()
    print("[OK] Khoi tao SQLite thanh cong!")
    return True

if __name__ == "__main__":
    mode = "mysql"
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower().strip("-")
    elif config.DB_TYPE.lower() in ["mysql", "postgres", "sqlite"]:
        mode = config.DB_TYPE.lower()

    if mode == "mysql":
        migrate_mysql()
    elif mode == "postgres":
        migrate_postgres()
    elif mode == "sqlite":
        migrate_sqlite()
    else:
        # Default try mysql first, then sqlite
        if not migrate_mysql():
            migrate_sqlite()
