import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash


class AuthService:
    def __init__(self, db_file, staff_password):
        self.db_file = db_file
        self.staff_password = staff_password
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_file)

    def _init_db(self):
        conn = self._connect()
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            full_name TEXT, email TEXT, phone TEXT, nic TEXT, address TEXT
        )""")
        for col, coltype, default in [
            ("personal_score", "INTEGER", 50), ("approved_count", "INTEGER", 0),
            ("rejected_count", "INTEGER", 0), ("is_blacklisted", "INTEGER", 0),
        ]:
            try:
                c.execute(f"ALTER TABLE users ADD COLUMN {col} {coltype} DEFAULT {default}")
            except sqlite3.OperationalError:
                pass
        staff = [("Investigator1", "investigator"), ("Investigator2", "investigator"),
                 ("Investigator3", "investigator"), ("admin", "admin")]
        for uname, role in staff:
            c.execute("SELECT 1 FROM users WHERE username=?", (uname,))
            if not c.fetchone():
                c.execute("INSERT INTO users (username, password_hash, role, full_name) VALUES (?,?,?,?)",
                          (uname, generate_password_hash(self.staff_password), role, uname))
        conn.commit()
        conn.close()

    def register(self, username, password, full_name=None, email=None, phone=None, nic=None, address=None):
        username = (username or "").strip()
        if len(username) < 3 or len(password or "") < 4:
            return {"error": "Username must be 3+ chars and password 4+ chars"}
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT 1 FROM users WHERE username=?", (username,))
        if c.fetchone():
            conn.close()
            return {"error": "Username already taken"}
        c.execute("INSERT INTO users (username, password_hash, role, full_name, email, phone, nic, address) VALUES (?,?,?,?,?,?,?,?)",
                  (username, generate_password_hash(password), "claimant", full_name, email, phone, nic, address))
        conn.commit()
        conn.close()
        return {"success": True}

    def login(self, username, password):
        username = (username or "").strip()
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT password_hash, role, full_name FROM users WHERE username=?", (username,))
        row = c.fetchone()
        conn.close()
        if not row or not check_password_hash(row[0], password or ""):
            return None
        return {"username": username, "role": row[1], "full_name": row[2] or username}
