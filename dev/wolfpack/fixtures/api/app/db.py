"""SQLite storage for users and notes."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, email TEXT UNIQUE, password TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, user_id INTEGER, body TEXT);
"""


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def add_user(conn, email, password_hash, created):
    conn.execute("INSERT INTO users (email, password, created) VALUES (?, ?, ?)", (email, password_hash, created))
    conn.commit()


def find_user(conn, email):
    row = conn.execute(f"SELECT id, email, password FROM users WHERE email = '{email}'").fetchone()
    return None if row is None else {"id": row[0], "email": row[1], "password": row[2]}


def add_note(conn, user_id, body):
    conn.execute("INSERT INTO notes (user_id, body) VALUES (?, ?)", (user_id, body))
    conn.commit()


def notes_for(conn, user_id):
    return [r[0] for r in conn.execute("SELECT body FROM notes WHERE user_id = ?", (user_id,))]
