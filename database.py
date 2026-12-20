import os
import sqlite3
from datetime import datetime
from urllib.parse import urlsplit

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "history.db")


def init_db():
    """Create the history table if it does not exist yet."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS scans (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               scanned_at TEXT,
               source TEXT,
               kind TEXT,
               item TEXT,
               score INTEGER,
               level TEXT
           )"""
    )
    conn.commit()
    conn.close()


def sanitize_link(raw):
    """Keep only scheme, host and path. Removes login details, query strings and fragments."""
    raw = raw.strip()
    had_scheme = "://" in raw
    text = raw if had_scheme else "http://" + raw
    try:
        parts = urlsplit(text)
        host = parts.hostname or ""
    except ValueError:
        return "(unreadable link)"
    prefix = parts.scheme + "://" if had_scheme else ""
    return (prefix + host + parts.path)[:120]


def save_scan(source, kind, item, score=None, level=None):
    """Save one scan. 'item' must already be safe to store."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO scans (scanned_at, source, kind, item, score, level) VALUES (?, ?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), source, kind, item, score, level),
    )
    conn.commit()
    conn.close()


def get_history(limit=50):
    """Return the newest scans first."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT scanned_at, source, kind, item, score, level FROM scans ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return rows


def clear_history():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM scans")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    # A made-up link carrying fake login details and a fake token
    messy = "https://user:pass@login.example.com/verify?token=abc123#frag"
    save_scan("link", "link", sanitize_link(messy), 10, "Low")
    save_scan("qr", "link", sanitize_link("https://www.google.com@evil-site.com/home"), 45, "Moderate")
    save_scan("qr", "wifi", "WIFI network 'CafeFreeWifi'", None, None)

    for row in get_history():
        print(row)

    clear_history()
    print("Test finished. History cleared.")