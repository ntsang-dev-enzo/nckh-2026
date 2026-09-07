from datetime import datetime, timedelta
from passlib.hash import argon2
from backend.database import db

def hash_password(password: str) -> str:
    """Hashes a plain-text password using passlib[argon2] (Argon2id)."""
    return argon2.using(type="ID", memory_cost=65536, time_cost=3, parallelism=1).hash(password)

def verify_password(plain_password: str, stored_hash: str) -> bool:
    """
    Verifies a password against an Argon2 hash.
    Also handles legacy plaintext passwords.
    """
    if not stored_hash or not plain_password:
        return False
    try:
        if stored_hash.startswith("$argon2"):
            return argon2.verify(plain_password, stored_hash)
        else:
            # Plain text legacy comparison
            return plain_password == stored_hash
    except Exception as e:
        print(f"[Security] Error verifying password: {e}")
        return False

def check_and_handle_login(username: str, plain_password: str):
    """
    Checks username & password.
    Enforces lockout if failed attempts exceeded.
    Automatically migrates plaintext password to Argon2 upon success.
    Returns (user_dict, error_message, status_code).
    """
    # 1. Check system maintenance mode
    config_rows = db.fetch_all("SELECT is_maintenance FROM system_config")
    is_maintenance = any(bool(r.get("is_maintenance")) for r in config_rows)
    if is_maintenance:
        return None, "Hệ thống đang bảo trì", 503

    # 2. Query user
    user = db.fetch_one("""
        SELECT u.*, f.name AS faculty_name
        FROM users u
        LEFT JOIN faculties f ON u.faculty_id = f.id
        WHERE u.username = %s
    """, (username,))

    if not user:
        return None, "invalid username or password!", 401

    # 3. Check lockout
    lockout_until = user.get("lockout_until")
    if lockout_until:
        # Handle string or datetime
        if isinstance(lockout_until, str):
            try:
                lockout_dt = datetime.fromisoformat(lockout_until.replace("Z", "+00:00"))
            except:
                try:
                    lockout_dt = datetime.strptime(lockout_until, "%Y-%m-%d %H:%M:%S")
                except:
                    lockout_dt = None
        else:
            lockout_dt = lockout_until

        if lockout_dt and datetime.now() < lockout_dt:
            delta = lockout_dt - datetime.now()
            mins = int(delta.total_seconds() // 60)
            secs = int(delta.total_seconds() % 60)
            time_str = f"{mins} phút {secs} giây" if mins > 0 else f"{secs} giây"
            return None, f"Tài khoản đã bị khóa. Vui lòng thử lại sau {time_str}.", 403

    # 4. Verify password
    stored_pw = user.get("password") or ""
    is_valid = verify_password(plain_password, stored_pw)

    if not is_valid:
        current_failed = (user.get("failed_attempts") or 0) + 1
        new_lockout = None
        if current_failed % 5 == 0:
            if current_failed == 5:
                duration = timedelta(minutes=5)
                dur_str = "5 phút"
            elif current_failed == 10:
                duration = timedelta(minutes=30)
                dur_str = "30 phút"
            else:
                duration = timedelta(hours=24)
                dur_str = "24 giờ"
            new_lockout = (datetime.now() + duration).strftime("%Y-%m-%d %H:%M:%S")
            error_msg = f"Bạn đã nhập sai mật khẩu quá 5 lần. Tài khoản bị khóa trong {dur_str}."
        else:
            remaining = 5 - (current_failed % 5)
            error_msg = f"Sai mật khẩu! Bạn còn {remaining} lần thử trước khi tài khoản bị khóa."

        db.execute("UPDATE users SET failed_attempts = %s, lockout_until = %s WHERE id = %s",
                   (current_failed, new_lockout, user["id"]))
        return None, error_msg, 401

    # 5. Success -> reset lockout and migrate plaintext to Argon2 if needed
    updates = ["failed_attempts = 0", "lockout_until = NULL"]
    update_params = []
    if not stored_pw.startswith("$argon2"):
        new_hash = hash_password(plain_password)
        updates.append("password = %s")
        update_params.append(new_hash)
    
    update_sql = f"UPDATE users SET {', '.join(updates)} WHERE id = %s"
    update_params.append(user["id"])
    db.execute(update_sql, tuple(update_params))

    # Format user response (camelCase & snake_case compatibility)
    major_id = user.get("major_id")
    major_name = major_id
    if major_id:
        maj_row = db.fetch_one("SELECT name FROM majors WHERE id = %s", (major_id,))
        if maj_row:
            major_name = maj_row.get("name")

    formatted_user = dict(user)
    # Never return raw password
    formatted_user.pop("password", None)
    formatted_user["majorId"] = major_id
    formatted_user["majorName"] = major_name
    formatted_user["department"] = major_name
    formatted_user["classId"] = user.get("class_id")
    formatted_user["facultyId"] = user.get("faculty_id")
    faculty_display = user.get("faculty_name") or user.get("faculty")
    formatted_user["facultyName"] = faculty_display
    formatted_user["faculty"] = faculty_display
    formatted_user["academicRank"] = user.get("academic_rank")

    return formatted_user, None, 200
