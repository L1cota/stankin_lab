"""Persistent per-user defaults backed by a small SQLite database."""

import sqlite3
from pathlib import Path


class UserSettings:
    def __init__(self, path: Path):
        self.path = path

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS user_settings (
                    user_id INTEGER PRIMARY KEY,
                    default_currency TEXT NOT NULL DEFAULT 'USD'
                )"""
            )

    def get_default_currency(self, user_id: int) -> str:
        with sqlite3.connect(self.path) as connection:
            row = connection.execute(
                "SELECT default_currency FROM user_settings WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return row[0] if row else "USD"

    def set_default_currency(self, user_id: int, code: str) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """INSERT INTO user_settings (user_id, default_currency)
                   VALUES (?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET default_currency = excluded.default_currency""",
                (user_id, code.upper()),
            )

