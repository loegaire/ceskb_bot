from __future__ import annotations

from dataclasses import dataclass, field
from sqlite3 import Row


@dataclass(frozen=True)
class CTFdFile:
    name: str
    url: str


@dataclass(frozen=True)
class CTFdChallengeSummary:
    challenge_id: str
    name: str
    category: str
    points: int | None
    solves: int | None
    solved_by_me: bool = False
    raw: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CTFdChallengeDetail:
    challenge_id: str
    name: str
    category: str
    points: int | None
    solves: int | None
    description: str | None
    connection_info: str | None
    files: list[CTFdFile]
    solved_by_me: bool = False
    raw: dict = field(default_factory=dict)


@dataclass(frozen=True)
class ChallengeChannelRecord:
    guild_id: str
    ctftime_id: int
    challenge_id: str
    challenge_name: str
    category_name: str
    channel_name: str
    discord_channel_id: str | None
    first_message_id: str | None
    points: int | None
    solves: int | None
    solved_by_me: bool
    last_payload_hash: str | None
    last_seen_ts: int | None

    @classmethod
    def from_row(cls, row: Row) -> "ChallengeChannelRecord":
        return cls(
            guild_id=row["guild_id"],
            ctftime_id=row["ctftime_id"],
            challenge_id=row["challenge_id"],
            challenge_name=row["challenge_name"],
            category_name=row["category_name"],
            channel_name=row["channel_name"],
            discord_channel_id=row["discord_channel_id"],
            first_message_id=row["first_message_id"],
            points=row["points"],
            solves=row["solves"],
            solved_by_me=bool(row["solved_by_me"]),
            last_payload_hash=row["last_payload_hash"],
            last_seen_ts=row["last_seen_ts"],
        )
