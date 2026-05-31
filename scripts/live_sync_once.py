from __future__ import annotations

import asyncio
import os
import sys

import discord
from dotenv import load_dotenv

from ctfbot.config import Settings
from ctfbot.db.database import Database
from ctfbot.db.repositories import Repository
from ctfbot.services.ctftime_client import CTFtimeClient
from ctfbot.services.sync_service import SyncService


async def main() -> int:
    load_dotenv()

    if len(sys.argv) != 3:
        print("usage: live_sync_once.py <ctftime_id> <ctfd_url>")
        return 2

    ctftime_id = int(sys.argv[1])
    ctfd_url = sys.argv[2].strip()
    settings = Settings.from_env()
    guild_id = settings.discord_guild_id
    if guild_id is None:
        print("DISCORD_GUILD_ID is required for live sync")
        return 2

    database = Database(settings.database_path)
    await database.connect()
    repo = Repository(database)

    event = await CTFtimeClient().get_event(ctftime_id)
    await repo.upsert_tracked_event(
        guild_id=str(guild_id),
        event=event,
        ctfd_url=ctfd_url,
        team_name=settings.default_team_name,
    )

    intents = discord.Intents.default()
    client = discord.Client(intents=intents)

    async def run_sync() -> None:
        guild = client.get_guild(guild_id)
        if guild is None:
            guild = await client.fetch_guild(guild_id)
        service = SyncService(client, settings, repo)
        first = await service.sync_event_once(guild, ctftime_id)
        second = await service.sync_event_once(guild, ctftime_id)
        tracked = await repo.get_tracked_event(str(guild_id), ctftime_id)
        challenge_records = await repo.list_challenge_records(str(guild_id), ctftime_id)

        print(f"first_sync status={first.status} channels={','.join(first.channels)}")
        print(
            "first_sync "
            f"challenge_updates={first.challenge_channels_created_or_updated} "
            f"notifications_posted={first.notifications_posted} "
            f"warning={first.last_error or 'none'}"
        )
        print(
            "second_sync "
            f"challenge_updates={second.challenge_channels_created_or_updated} "
            f"notifications_posted={second.notifications_posted} "
            f"warning={second.last_error or 'none'}"
        )
        if tracked:
            print(
                "stored_ids "
                f"category={bool(tracked.discord_category_id)} "
                f"info={bool(tracked.info_channel_id)} "
                f"scoreboard={bool(tracked.scoreboard_channel_id)} "
                f"notifications={bool(tracked.notifications_channel_id)} "
                f"info_msg={bool(tracked.info_message_id)} "
                f"timer_msg={bool(tracked.timer_message_id)} "
                f"score_top_msg={bool(tracked.scoreboard_top_message_id)} "
                f"score_team_msg={bool(tracked.scoreboard_team_message_id)}"
            )
        print(f"challenge_records={len(challenge_records)}")

    @client.event
    async def on_ready() -> None:
        try:
            await run_sync()
        finally:
            await client.close()

    try:
        await client.start(os.environ["DISCORD_TOKEN"])
    finally:
        await database.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
