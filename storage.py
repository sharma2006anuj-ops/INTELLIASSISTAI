
import sqlite3
from datetime import datetime

DATABASE = "intelliassist.db"


def connect():
    return sqlite3.connect(DATABASE)


def create_database():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE NOT NULL,
                content BLOB NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        """)


def save_document(filename, content):
    create_database()
    with connect() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO documents
            (filename, content, uploaded_at)
            VALUES (?, ?, ?)
        """, (
            filename,
            sqlite3.Binary(content),
            datetime.now().isoformat(timespec="seconds")
        ))


def load_documents():
    create_database()
    with connect() as conn:
        return conn.execute("""
            SELECT filename, content
            FROM documents
            ORDER BY id
        """).fetchall()


def delete_all_documents():
    create_database()
    with connect() as conn:
        conn.execute("DELETE FROM documents")


def get_document_count():
    create_database()
    with connect() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM documents"
        ).fetchone()[0]
