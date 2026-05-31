from __future__ import annotations

from ctfbot.db.database import Database


async def run_migrations(database: Database) -> None:
    await database.initialize_schema()
