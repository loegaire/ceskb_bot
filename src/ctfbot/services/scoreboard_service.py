from __future__ import annotations

from ctfbot.models.scoreboard import ScoreboardEntry


def find_team(entries: list[ScoreboardEntry], team_name: str | None) -> ScoreboardEntry | None:
    if not team_name:
        return None
    target = team_name.casefold()
    return next((entry for entry in entries if entry.name.casefold() == target), None)
