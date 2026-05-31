from __future__ import annotations

import discord
from discord import app_commands


def setup_config_command(bot) -> None:
    @bot.tree.command(name="config", description="Set per-CTF team tracking configuration")
    @app_commands.describe(
        ctftime_id="Tracked CTFtime event ID",
        team_name="Exact team name to track on the CTFd scoreboard",
        team_token="CTFd API token for this team/event",
        ctfd_url="Optional CTFd URL override",
    )
    @app_commands.checks.has_permissions(manage_channels=True)
    async def config(
        interaction: discord.Interaction,
        ctftime_id: int,
        team_name: str | None = None,
        team_token: str | None = None,
        ctfd_url: str | None = None,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message("Run this command inside a Discord server.", ephemeral=True)
            return

        event = await bot.repo.get_tracked_event(str(interaction.guild.id), ctftime_id)
        if event is None:
            await interaction.response.send_message(
                f"`{ctftime_id}` is not tracked in this server yet. Run `/ctf` first.",
                ephemeral=True,
            )
            return

        cleaned_team_name = team_name.strip() if team_name else None
        cleaned_team_token = team_token.strip() if team_token else None
        cleaned_ctfd_url = ctfd_url.strip().rstrip("/") if ctfd_url else None

        if not any([cleaned_team_name, cleaned_team_token, cleaned_ctfd_url]):
            await interaction.response.send_message(
                "Provide at least one of `team_name`, `team_token`, or `ctfd_url`.",
                ephemeral=True,
            )
            return

        await bot.repo.update_event_config(
            str(interaction.guild.id),
            ctftime_id,
            team_name=cleaned_team_name,
            ctfd_token=cleaned_team_token,
            ctfd_url=cleaned_ctfd_url,
        )

        display_name = getattr(interaction.user, "display_name", str(interaction.user))
        await interaction.response.send_message(
            f"{display_name} used `/config`. Configuration updated for `{ctftime_id}`; secrets hidden.",
            allowed_mentions=discord.AllowedMentions.none(),
        )
