import sqlite3


class TrustService:
    def __init__(self, db_file):
        self.db_file = db_file

    def _connect(self):
        return sqlite3.connect(self.db_file)

    def get_status(self, username):
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT personal_score, approved_count, rejected_count, is_blacklisted FROM users WHERE username=?", (username,))
        row = c.fetchone()
        conn.close()
        if not row:
            return None
        return {"score": row[0], "approved_count": row[1], "rejected_count": row[2], "blacklisted": bool(row[3])}

    def update(self, username, approved: bool):
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT personal_score, approved_count, rejected_count FROM users WHERE username=?", (username,))
        row = c.fetchone()
        if not row:
            conn.close()
            return None
        score, ac, rc = row
        if approved:
            ac += 1
            score = min(100, score + 5)
        else:
            rc += 1
            score = max(0, score - 15)
        blacklisted = 1 if score < 20 else 0
        c.execute("UPDATE users SET personal_score=?, approved_count=?, rejected_count=?, is_blacklisted=? WHERE username=?",
                  (score, ac, rc, blacklisted, username))
        conn.commit()
        conn.close()
        return {"score": score, "approved_count": ac, "rejected_count": rc, "blacklisted": bool(blacklisted)}

    def get_blacklisted_clients(self):
        conn = self._connect()
        c = conn.cursor()
        c.execute("""SELECT username, full_name, nic, email, phone, personal_score, approved_count, rejected_count
                     FROM users WHERE is_blacklisted=1 AND role='claimant'""")
        rows = c.fetchall()
        conn.close()
        return [{"username": r[0], "full_name": r[1], "nic": r[2], "email": r[3], "phone": r[4],
                  "score": r[5], "approved_count": r[6], "rejected_count": r[7]} for r in rows]