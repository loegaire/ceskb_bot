from __future__ import annotations

from dataclasses import dataclass
from sqlite3 import Row


@dataclass(frozen=True)
class CTFtimeEvent:
    event_id: int
    title: str
    url: str | None
    description: str | None
    start_ts: int | None
    finish_ts: int | None
    format: str | None
    weight: float | None
    ctftime_url: str | None = None


@dataclass(frozen=True)
class TrackedEvent:
    guild_id: str
    ctftime_id: int
    title: str
    ctfd_url: str
    team_name: str | None
    ctfd_token: str | None
    start_ts: int | None
    finish_ts: int | None
    discord_category_id: str | None
    info_channel_id: str | None
    scoreboard_channel_id: str | None
    notifications_channel_id: str | None
    info_message_id: str | None
    timer_message_id: str | None
    scoreboard_top_message_id: str | None
    scoreboard_team_message_id: str | None
    last_notification_id: int
    last_ctftime_fetch_ts: int
    last_ctfd_fetch_ts: int
    last_scoreboard_fetch_ts: int
    last_sync_ts: int
    last_error: str | None
    enabled: bool
    description: str | None = None
    format: str | None = None
    weight: float | None = None
    ctftime_url: str | None = None

    @classmethod
    def from_row(cls, row: Row) -> "TrackedEvent":
        keys = set(row.keys())
        return cls(
            guild_id=row["guild_id"],
            ctftime_id=row["ctftime_id"],
            title=row["title"],
            ctfd_url=row["ctfd_url"],
            team_name=row["team_name"],
            ctfd_token=row["ctfd_token"] if "ctfd_token" in keys else None,
            start_ts=row["start_ts"],
            finish_ts=row["finish_ts"],
            discord_category_id=row["discord_category_id"],
            info_channel_id=row["info_channel_id"],
            scoreboard_channel_id=row["scoreboard_channel_id"],
            notifications_channel_id=row["notifications_channel_id"],
            info_message_id=row["info_message_id"],
            timer_message_id=row["timer_message_id"],
            scoreboard_top_message_id=row["scoreboard_top_message_id"],
            scoreboard_team_message_id=row["scoreboard_team_message_id"],
            last_notification_id=row["last_notification_id"],
            last_ctftime_fetch_ts=row["last_ctftime_fetch_ts"],
            last_ctfd_fetch_ts=row["last_ctfd_fetch_ts"],
            last_scoreboard_fetch_ts=row["last_scoreboard_fetch_ts"],
            last_sync_ts=row["last_sync_ts"],
            last_error=row["last_error"],
            enabled=bool(row["enabled"]),
            description=row["description"] if "description" in keys else None,
            format=row["format"] if "format" in keys else None,
            weight=row["weight"] if "weight" in keys else None,
            ctftime_url=row["ctftime_url"] if "ctftime_url" in keys else None,
        )

    def to_ctftime_event(self) -> CTFtimeEvent:
        return CTFtimeEvent(
            event_id=self.ctftime_id,
            title=self.title,
            url=self.ctfd_url,
            description=self.description,
            start_ts=self.start_ts,
            finish_ts=self.finish_ts,
            format=self.format,
            weight=self.weight,
            ctftime_url=self.ctftime_url,
        )
