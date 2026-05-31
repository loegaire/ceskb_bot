from __future__ import annotations

import sqlite3
from pathlib import Path


class Database:
    def __init__(self, path: str):
        self.path = path
        self.connection: sqlite3.Connection | None = None

    async def connect(self) -> None:
        db_path = Path(self.path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        await self.initialize_schema()

    async def initialize_schema(self) -> None:
        if self.connection is None:
            raise RuntimeError("database is not connected")
        schema_path = Path(__file__).with_name("schema.sql")
        self.connection.executescript(schema_path.read_text(encoding="utf-8"))
        self._ensure_columns()
        self.connection.commit()

    def _ensure_columns(self) -> None:
        if self.connection is None:
            raise RuntimeError("database is not connected")
        tracked_columns = {
            row["name"]
            for row in self.connection.execute("PRAGMA table_info(tracked_events)").fetchall()
        }
        if "ctfd_token" not in tracked_columns:
            self.connection.execute("ALTER TABLE tracked_events ADD COLUMN ctfd_token TEXT")

    async def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        if self.connection is None:
            raise RuntimeError("database is not connected")
        cursor = self.connection.execute(sql, params)
        self.connection.commit()
        return cursor

    async def executemany(self, sql: str, params: list[tuple]) -> sqlite3.Cursor:
        if self.connection is None:
            raise RuntimeError("database is not connected")
        cursor = self.connection.executemany(sql, params)
        self.connection.commit()
        return cursor

    async def fetchone(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        if self.connection is None:
            raise RuntimeError("database is not connected")
        return self.connection.execute(sql, params).fetchone()

    async def fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        if self.connection is None:
            raise RuntimeError("database is not connected")
        return list(self.connection.execute(sql, params).fetchall())

    async def close(self) -> None:
        if self.connection is not None:
            self.connection.close()
            self.connection = None
