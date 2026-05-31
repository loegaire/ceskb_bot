from __future__ import annotations

import html
from typing import Any

from ctfbot.discord_ui.channel_names import bracket_label, category_label
from ctfbot.models.challenge import CTFdChallengeDetail
from ctfbot.models.event import CTFtimeEvent
from ctfbot.models.notification import CTFdNotification
from ctfbot.models.scoreboard import ScoreboardEntry
from ctfbot.utils.markdown_utils import code_block, trim_discord_message
from ctfbot.utils.time_utils import event_status


def _timestamp(ts: int | None, style: str) -> str:
    return f"<t:{ts}:{style}>" if ts else "unknown"


def render_event_info(event: CTFtimeEvent, ctfd_url: str | None = None, now_ts: int | None = None) -> str:
    status = event_status(event, now_ts)
    description = event.description or "No description available."
    url = ctfd_url or event.url or "unknown"
    ctftime_url = event.ctftime_url or f"https://ctftime.org/event/{event.event_id}"

    content = "\n".join(
        [
            f"# {event.title}",
            "",
            f"**Status:** {status}",
            f"**Start:** {_timestamp(event.start_ts, 'F')}",
            f"**End:** {_timestamp(event.finish_ts, 'F')}",
            f"**CTFd:** {url}",
            f"**CTFtime:** {ctftime_url}",
            "",
            description.strip(),
        ]
    )
    return trim_discord_message(content)


def render_timer_message(event: CTFtimeEvent, now_ts: int) -> str:
    status = event_status(event, now_ts)
    if status == "upcoming":
        return "\n".join(
            [
                f"⏳ **Starts in:** {_timestamp(event.start_ts, 'R')}",
                f"🏁 **Ends:** {_timestamp(event.finish_ts, 'F')}",
            ]
        )
    if status == "live":
        return "\n".join(
            [
                "🟢 **Live now**",
                f"🏁 **Ends in:** {_timestamp(event.finish_ts, 'R')}",
            ]
        )
    return f"🔴 **Ended:** {_timestamp(event.finish_ts, 'R')}"


def render_top50_scoreboard(
    entries: list[ScoreboardEntry],
    team_name: str | None,
    now_ts: int,
) -> str:
    lines = ["🏆 **Top 50 scoreboard**", ""]
    if not entries:
        lines.append("Scoreboard is not available yet.")
    else:
        target = team_name.casefold() if team_name else None
        for entry in entries[:50]:
            row = f"{entry.rank}. {entry.name} — {entry.score:g}"
            if target and entry.name.casefold() == target:
                row = f"{entry.rank}. **⭐ {entry.name} — {entry.score:g}**"
            lines.append(row)
    lines.extend(["", f"Last updated: <t:{now_ts}:T>"])
    return trim_discord_message("\n".join(lines))


def render_team_rank(
    entries: list[ScoreboardEntry],
    team_name: str | None,
    now_ts: int,
) -> str:
    lines = ["⭐ **Our team ranking**", ""]
    if not team_name:
        lines.append("No team name is configured for this event.")
        return "\n".join(lines)

    target = team_name.casefold()
    match = next((entry for entry in entries if entry.name.casefold() == target), None)
    if match is None:
        lines.append(f"Team `{team_name}` was not found in the scoreboard yet.")
    else:
        lines.extend(
            [
                f"Rank: #{match.rank}",
                f"Team: {match.name}",
                f"Score: {match.score:g}",
                f"Last updated: <t:{now_ts}:T>",
            ]
        )
    return trim_discord_message("\n".join(lines))


def render_challenge_message(event: CTFtimeEvent, challenge: CTFdChallengeDetail) -> str:
    status = "solved" if challenge.solved_by_me else "unsolved"
    label = bracket_label(category_label(challenge.category))
    lines = [
        f"# {label} [{challenge.category}] {challenge.name}",
        "",
        f"**Category:** {label} {challenge.category}",
        f"**Points:** {challenge.points if challenge.points is not None else 'unknown'}",
        f"**Solves:** {challenge.solves if challenge.solves is not None else 'unknown'}",
        f"**Status:** {status}",
        "",
        "## Description",
        "",
        challenge.description or "No description available.",
    ]

    if challenge.connection_info:
        lines.extend(["", "## Connection", "", code_block(challenge.connection_info)])

    if challenge.files:
        lines.extend(["", "## Files"])
        for file in challenge.files:
            safe_name = file.name.replace("[", "\\[").replace("]", "\\]")
            lines.append(f"- [{safe_name}]({file.url})")

    return trim_discord_message("\n".join(lines))


def render_notification(notification: CTFdNotification) -> Any:
    try:
        import discord
    except ImportError as exc:
        raise RuntimeError("discord.py is required to render notification embeds") from exc

    embed = discord.Embed(
        title=f"📢 {notification.title}",
        description=html.unescape(notification.content or ""),
        color=discord.Color.blue(),
    )
    if notification.created_ts:
        embed.add_field(name="Time", value=f"<t:{notification.created_ts}:F>", inline=False)
    return embed
