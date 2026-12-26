import json
import sqlite3
import time
import uuid
from pathlib import Path


class Database:
    def __init__(self, path: Path | str, check_same_thread=True):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=check_same_thread)
        self.conn.execute("PRAGMA secure_delete=ON")
        with self.conn:
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, "
                "ts REAL NOT NULL, kind TEXT, title TEXT, detail TEXT)")
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")

    def add_event(self, kind, title, detail="", ts=None, event_id=None) -> bool:
        """Returns False if this event id was already stored."""
        with self.conn:
            cur = self.conn.execute(
                "INSERT OR IGNORE INTO events VALUES(?,?,?,?,?)",
                (event_id or uuid.uuid4().hex, time.time() if ts is None else ts,
                 kind, title, detail))
        return cur.rowcount == 1

    def events(self, kind=None, limit=200):
        sql = "SELECT ts, kind, title, detail FROM events"
        args: tuple = ()
        if kind:
            sql, args = sql + " WHERE kind=?", (kind,)
        return self.conn.execute(
            sql + " ORDER BY ts DESC LIMIT ?", (*args, limit)).fetchall()

    def get(self, key, default=None):
        row = self.conn.execute(
            "SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.conn:
            self.conn.execute("INSERT OR REPLACE INTO settings VALUES(?,?)",
                              (key, json.dumps(value)))

    def purge(self):
        cutoff = time.time() - self.get("retention_days", 30) * 86400
        with self.conn:
            self.conn.execute("DELETE FROM events WHERE ts < ?", (cutoff,))

    def clear_events(self):
        with self.conn:
            self.conn.execute("DELETE FROM events")
            self.conn.execute("DELETE FROM settings WHERE key='phone_state'")

    def close(self):
        self.conn.close()
