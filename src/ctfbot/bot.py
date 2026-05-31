from __future__ import annotations

import logging

import discord
from discord.ext import commands

from ctfbot.commands.admin import setup_admin_commands
from ctfbot.commands.config_command import setup_config_command
from ctfbot.commands.ctf import setup_ctf_command
from ctfbot.commands.ctftime import setup_ctftime_commands
from ctfbot.commands.status import setup_status_command
from ctfbot.config import Settings
from ctfbot.db.database import Database
from ctfbot.db.repositories import Repository
from ctfbot.jobs.scheduler import Scheduler
from ctfbot.services.sync_service import SyncService

LOGGER = logging.getLogger(__name__)


class CTFBot(commands.Bot):
    def __init__(self, settings: Settings, database: Database):
        intents = discord.Intents.default()
        super().__init__(command_prefix=commands.when_mentioned, intents=intents)
        self.settings = settings
        self.database = database
        self.repo = Repository(database)
        self.sync_service = SyncService(self, settings, self.repo)
        self.scheduler = Scheduler(self, settings, self.repo, self.sync_service)

    async def setup_hook(self) -> None:
        setup_ctf_command(self)
        setup_status_command(self)
        setup_admin_commands(self)
        setup_config_command(self)
        setup_ctftime_commands(self)

        if self.settings.discord_guild_id:
            guild = discord.Object(id=self.settings.discord_guild_id)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
            LOGGER.info("Synced %d slash commands to guild %s", len(synced), self.settings.discord_guild_id)
        else:
            synced = await self.tree.sync()
            LOGGER.info("Synced %d global slash commands", len(synced))

        self.scheduler.start()

    async def on_ready(self) -> None:
        LOGGER.info("Logged in as %s (%s)", self.user, self.user.id if self.user else "unknown")

    async def close(self) -> None:
        await self.scheduler.stop()
        await self.database.close()
        await super().close()


def create_bot(settings: Settings, database: Database) -> CTFBot:
    return CTFBot(settings, database)
