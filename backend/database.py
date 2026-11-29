"""
Database module
Manages SQLite storage for summary history.
"""

import sqlite3
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class Database:
    """Thin wrapper around SQLite for persisting summary history."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    # ─────────────────────────── setup ──────────────────────────────────────

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Create tables if they don't exist."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS summaries (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_type     TEXT    NOT NULL,
                    filename        TEXT,
                    original_text   TEXT    NOT NULL,
                    summary         TEXT    NOT NULL,
                    original_words  INTEGER NOT NULL,
                    summary_words   INTEGER NOT NULL,
                    reduction_percent REAL  NOT NULL,
                    length_option   TEXT    NOT NULL,
                    created_at      TEXT    NOT NULL
                )
            """)
            conn.commit()
        logger.info(f"Database ready at {self.db_path}")

    # ─────────────────────────── writes ─────────────────────────────────────

    def save_summary(
        self,
        source_type: str,
        original_text: str,
        summary: str,
        original_words: int,
        summary_words: int,
        reduction_percent: float,
        length_option: str,
        filename: str = None,
    ) -> int:
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO summaries
                    (source_type, filename, original_text, summary,
                     original_words, summary_words, reduction_percent,
                     length_option, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source_type,
                    filename,
                    original_text[:5000],   # cap stored original to 5 k chars
                    summary,
                    original_words,
                    summary_words,
                    reduction_percent,
                    length_option,
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                ),
            )
            conn.commit()
            return cursor.lastrowid

    # ─────────────────────────── reads ──────────────────────────────────────

    def get_all_summaries(self, page: int = 1, per_page: int = 10) -> list:
        offset = (page - 1) * per_page
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, source_type, filename, summary, original_words,
                       summary_words, reduction_percent, length_option, created_at,
                       substr(original_text, 1, 300) AS original_preview
                FROM summaries
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (per_page, offset),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_summary_count(self) -> int:
        with self._get_connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM summaries").fetchone()
        return row['cnt']

    # ─────────────────────────── deletes ────────────────────────────────────

    def delete_summary(self, summary_id: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM summaries WHERE id = ?", (summary_id,))
            conn.commit()
        return cursor.rowcount > 0

    def clear_all_summaries(self):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM summaries")
            conn.commit()
