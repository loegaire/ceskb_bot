from __future__ import annotations

import asyncio
import logging
from typing import Any

from ctfbot.config import Settings
from ctfbot.db.repositories import Repository

LOGGER = logging.getLogger(__name__)


class Scheduler:
    def __init__(self, bot: Any, settings: Settings, repo: Repository, sync_service: Any):
        self.bot = bot
        self.settings = settings
        self.repo = repo
        self.sync_service = sync_service
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run(), name="ctfbot-scheduler")

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass

    async def _run(self) -> None:
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            events = await self.repo.list_enabled_events()
            for event in events:
                guild = self.bot.get_guild(int(event.guild_id))
                if guild is None:
                    LOGGER.warning("Guild %s not found for CTFtime event %s", event.guild_id, event.ctftime_id)
                    continue
                try:
                    await self.sync_service.sync_event_once(guild, event.ctftime_id)
                except Exception:
                    LOGGER.exception("Unhandled scheduler error for %s:%s", event.guild_id, event.ctftime_id)
            await asyncio.sleep(self.settings.poll_interval_seconds)
