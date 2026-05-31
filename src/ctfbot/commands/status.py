from __future__ import annotations

import discord
from discord import app_commands

from ctfbot.utils.time_utils import event_status, now_ts


def setup_status_command(bot) -> None:
    @bot.tree.command(name="ctf_status", description="Show tracked CTFs in this server")
    async def ctf_status(interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            await interaction.response.send_message("Run this command inside a Discord server.", ephemeral=True)
            return

        events = await bot.repo.list_guild_events(str(interaction.guild.id))
        if not events:
            await interaction.response.send_message("No CTFs are tracked in this server.", ephemeral=True)
            return

        current_ts = now_ts()
        lines = ["Tracked CTFs:", ""]
        for event in events:
            status = event_status(event.to_ctftime_event(), current_ts)
            enabled = "enabled" if event.enabled else "disabled"
            lines.extend(
                [
                    f"- `{event.ctftime_id}` {event.title} ({status}, {enabled})",
                    f"  Start: <t:{event.start_ts}:F>" if event.start_ts else "  Start: unknown",
                    f"  End: <t:{event.finish_ts}:F>" if event.finish_ts else "  End: unknown",
                    f"  CTFd: {event.ctfd_url or 'unknown'}",
                    f"  Last sync: <t:{event.last_sync_ts}:R>" if event.last_sync_ts else "  Last sync: never",
                    f"  Last error: {event.last_error}" if event.last_error else "  Last error: none",
                    "",
                ]
            )

        await interaction.response.send_message("\n".join(lines)[:2000], ephemeral=True)
