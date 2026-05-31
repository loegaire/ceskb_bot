from __future__ import annotations

import discord
from discord import app_commands


def setup_admin_commands(bot) -> None:
    @bot.tree.command(name="ctf_remove", description="Disable polling for a tracked CTF")
    @app_commands.describe(
        ctftime_id="CTFtime event ID",
        delete_channels="Delete the Discord category/channels after disabling polling",
    )
    @app_commands.checks.has_permissions(manage_channels=True)
    async def ctf_remove(
        interaction: discord.Interaction,
        ctftime_id: int,
        delete_channels: bool = False,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message("Run this command inside a Discord server.", ephemeral=True)
            return

        event = await bot.repo.get_tracked_event(str(interaction.guild.id), ctftime_id)
        if event is None:
            await interaction.response.send_message("That CTF is not tracked in this server.", ephemeral=True)
            return

        await bot.repo.disable_event(str(interaction.guild.id), ctftime_id)
        deleted = 0

        if delete_channels:
            channel_ids = [
                event.info_channel_id,
                event.scoreboard_channel_id,
                event.notifications_channel_id,
            ]
            challenge_records = await bot.repo.list_challenge_records(str(interaction.guild.id), ctftime_id)
            channel_ids.extend(record.discord_channel_id for record in challenge_records)
            channel_ids.append(event.discord_category_id)
            for channel_id in filter(None, channel_ids):
                channel = interaction.guild.get_channel(int(channel_id))
                if channel is None:
                    continue
                await channel.delete(reason=f"/ctf_remove {ctftime_id}")
                deleted += 1

        suffix = f" Deleted {deleted} channel(s)." if delete_channels else ""
        await interaction.response.send_message(f"Disabled polling for {event.title}.{suffix}", ephemeral=True)
