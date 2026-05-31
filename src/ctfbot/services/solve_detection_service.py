from __future__ import annotations

from dataclasses import dataclass

from ctfbot.models.scoreboard import ScoreboardEntry


def became_solved(previous_solved: bool | None, current_solved: bool) -> bool:
    return not bool(previous_solved) and current_solved


@dataclass(frozen=True)
class TeamSolve:
    challenge_id: str
    solver_name: str | None = None
    solved_ts: int | None = None


def build_team_solve_index(entries: list[ScoreboardEntry], team_name: str | None) -> dict[str, TeamSolve]:
    if not team_name:
        return {}

    target = team_name.casefold()
    team_entry = next((entry for entry in entries if entry.name.casefold() == target), None)
    if team_entry is None:
        return {}

    member_names = {member.member_id: member.name for member in team_entry.members}
    solves: dict[str, TeamSolve] = {}
    for solve in team_entry.solves:
        solves[solve.challenge_id] = TeamSolve(
            challenge_id=solve.challenge_id,
            solver_name=member_names.get(solve.user_id or ""),
            solved_ts=solve.solved_ts,
        )
    return solves


def merge_team_members(target_entries: list[ScoreboardEntry], member_entries: list[ScoreboardEntry]) -> list[ScoreboardEntry]:
    members_by_account_id = {
        entry.account_id: entry.members
        for entry in member_entries
        if entry.account_id and entry.members
    }
    merged: list[ScoreboardEntry] = []
    for entry in target_entries:
        members = members_by_account_id.get(entry.account_id, entry.members)
        merged.append(
            ScoreboardEntry(
                rank=entry.rank,
                name=entry.name,
                score=entry.score,
                account_id=entry.account_id,
                account_url=entry.account_url,
                solves=entry.solves,
                members=members,
            )
        )
    return merged
