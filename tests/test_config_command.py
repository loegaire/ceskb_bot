import asyncio
from pathlib import Path

from ctfbot.db.database import Database
from ctfbot.db.repositories import Repository
from ctfbot.models.event import CTFtimeEvent


def test_update_event_config_stores_team_name_and_token(tmp_path):
    async def run():
        database = Database(str(Path(tmp_path) / "ctfbot.sqlite3"))
        await database.connect()
        repo = Repository(database)
        event = CTFtimeEvent(
            event_id=77,
            title="Demo",
            url="https://demo.ctfd.io",
            description=None,
            start_ts=0,
            finish_ts=4_000_000_000,
            format=None,
            weight=None,
        )
        await repo.upsert_tracked_event("123", event, "https://demo.ctfd.io", "oldTeam")

        await repo.update_event_config("123", 77, team_name="newTeam", ctfd_token="secret-token")
        tracked = await repo.get_tracked_event("123", 77)

        assert tracked.team_name == "newTeam"
        assert tracked.ctfd_token == "secret-token"
        await database.close()

    asyncio.run(run())
