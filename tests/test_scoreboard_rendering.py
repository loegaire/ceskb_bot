from ctfbot.discord_ui.messages import render_team_rank, render_top50_scoreboard
from ctfbot.models.scoreboard import ScoreboardEntry


def test_render_top50_scoreboard_highlights_team_and_limits_entries():
    entries = [
        ScoreboardEntry(rank=i, name=f"team{i}", score=1000 - i)
        for i in range(1, 55)
    ]
    entries[2] = ScoreboardEntry(rank=3, name="ourTeam", score=900)

    rendered = render_top50_scoreboard(entries, team_name="ourTeam", now_ts=1780230896)

    assert rendered.startswith("🏆 **Top 50 scoreboard**")
    assert "3. **⭐ ourTeam — 900**" in rendered
    assert "50. team50" in rendered
    assert "51. team51" not in rendered
    assert "Last updated: <t:1780230896:T>" in rendered


def test_render_team_rank_shows_matching_team():
    entries = [
        ScoreboardEntry(rank=1, name="other", score=1000),
        ScoreboardEntry(rank=2, name="ourTeam", score=900),
    ]

    rendered = render_team_rank(entries, team_name="ourTeam", now_ts=1780230896)

    assert "Rank: #2" in rendered
    assert "Team: ourTeam" in rendered
    assert "Score: 900" in rendered


def test_render_team_rank_reports_missing_team():
    rendered = render_team_rank([], team_name="ourTeam", now_ts=1780230896)

    assert "Team `ourTeam` was not found" in rendered
