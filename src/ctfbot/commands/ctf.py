from __future__ import annotations

import discord
from discord import app_commands

from ctfbot.discord_ui.layout import INFO_CHANNEL_NAME, NOTIFICATIONS_CHANNEL_NAME, scoreboard_channel_name
from ctfbot.services.ctftime_client import CTFtimeClient


def setup_ctf_command(bot) -> None:
    @bot.tree.command(name="ctf", description="Track and sync a CTFtime event into Discord channels")
    @app_commands.describe(
        ctftime_id="CTFtime event ID",
        ctfd_url="Optional CTFd URL override when CTFtime links a landing page",
        team_name="Optional exact team name for rank highlighting",
    )
    async def ctf(
        interaction: discord.Interaction,
        ctftime_id: int,
        ctfd_url: str | None = None,
        team_name: str | None = None,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message("Run this command inside a Discord server.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True, thinking=True)

        ctftime_client = CTFtimeClient()
        event = await ctftime_client.get_event(ctftime_id)
        resolved_ctfd_url = (ctfd_url or event.url or "").strip()
        resolved_team_name = (team_name or bot.settings.default_team_name or "").strip() or None

        await bot.repo.upsert_tracked_event(
            guild_id=str(interaction.guild.id),
            event=event,
            ctfd_url=resolved_ctfd_url,
            team_name=resolved_team_name,
        )
        result = await bot.sync_service.sync_event_once(interaction.guild, ctftime_id)

        lines = [
            f"Synced {result.title}.",
            f"Status: {result.status}.",
            "Created/updated:",
            f"- {INFO_CHANNEL_NAME}",
            f"- {scoreboard_channel_name(None)}",
            f"- {NOTIFICATIONS_CHANNEL_NAME}",
        ]
        if result.challenge_channels_created_or_updated:
            lines.append(f"- {result.challenge_channels_created_or_updated} challenge channel(s)")
        else:
            lines.append("Challenge channels will be created when the CTFd challenge API is available.")
        if result.last_error:
            lines.extend(["", f"Last sync warning: {result.last_error}"])

        await interaction.followup.send("\n".join(lines), ephemeral=True)
