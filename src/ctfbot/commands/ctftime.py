from __future__ import annotations

import discord

from ctfbot.models.event import CTFtimeEvent
from ctfbot.services.ctftime_client import CTFtimeClient
from ctfbot.utils.time_utils import event_status, now_ts


def setup_ctftime_commands(bot) -> None:
    @bot.tree.command(name="upcoming", description="Show upcoming CTFtime events")
    async def upcoming(interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True)
        current = now_ts()
        client = CTFtimeClient()
        events = await client.get_events(current, current + 180 * 24 * 60 * 60, limit=1000)
        filtered = [
            event
            for event in events
            if event.start_ts is not None and event.start_ts > current
        ]
        filtered.sort(key=lambda event: event.start_ts or 0)
        await interaction.followup.send(_render_ctftime_list("Upcoming CTFs", filtered[:10], current))

    @bot.tree.command(name="ongoing", description="Show ongoing CTFtime events")
    async def ongoing(interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True)
        current = now_ts()
        client = CTFtimeClient()
        events = await client.get_events(current - 30 * 24 * 60 * 60, current + 24 * 60 * 60, limit=1000)
        filtered = [
            event
            for event in events
            if event.start_ts is not None
            and event.finish_ts is not None
            and event.start_ts <= current < event.finish_ts
        ]
        filtered.sort(key=lambda event: event.finish_ts or 0)
        await interaction.followup.send(_render_ctftime_list("Ongoing CTFs", filtered[:10], current))


def _render_ctftime_list(title: str, events: list[CTFtimeEvent], current_ts: int) -> str:
    lines = [f"**{title}**", ""]
    if not events:
        lines.append("No matching CTFtime events found.")
        return "\n".join(lines)

    for event in events:
        status = event_status(event, current_ts)
        lines.extend(
            [
                f"**{event.title}**",
                f"ID: `{event.event_id}`",
                f"Status: {status}",
                f"Start: {_ts(event.start_ts, 'F')}",
                f"End: {_ts(event.finish_ts, 'F')}",
                f"Format: {event.format or 'unknown'}",
                f"Weight: {event.weight if event.weight is not None else 'unknown'}",
                f"URL: {event.url or 'unknown'}",
                f"CTFtime: {event.ctftime_url or f'https://ctftime.org/event/{event.event_id}'}",
                "",
            ]
        )
    return "\n".join(lines)[:2000]


def _ts(value: int | None, style: str) -> str:
    return f"<t:{value}:{style}>" if value else "unknown"
