from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ScoreboardSolve:
    challenge_id: str
    user_id: str | None = None
    value: int | None = None
    solved_ts: int | None = None


@dataclass(frozen=True)
class ScoreboardMember:
    member_id: str
    name: str
    score: int | float | None = None


@dataclass(frozen=True)
class ScoreboardEntry:
    rank: int
    name: str
    score: int | float
    account_id: str | None = None
    account_url: str | None = None
    solves: list[ScoreboardSolve] = field(default_factory=list)
    members: list[ScoreboardMember] = field(default_factory=list)
