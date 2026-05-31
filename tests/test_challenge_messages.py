from ctfbot.discord_ui.messages import render_challenge_message
from ctfbot.models.challenge import CTFdChallengeDetail, CTFdFile
from ctfbot.models.event import CTFtimeEvent


def test_render_challenge_message_links_author_resources_without_attachments():
    event = CTFtimeEvent(
        event_id=1,
        title="Demo",
        url="https://ctfd.example",
        description=None,
        start_ts=0,
        finish_ts=4_000_000_000,
        format=None,
        weight=None,
    )
    challenge = CTFdChallengeDetail(
        challenge_id="42",
        name="baby bof",
        category="pwn",
        points=500,
        solves=12,
        description="Overflow it.",
        connection_info="nc host 31337",
        files=[CTFdFile(name="dist.zip", url="https://ctfd.example/files/dist.zip")],
        solved_by_me=False,
    )

    rendered = render_challenge_message(event, challenge)

    assert "- [dist.zip](https://ctfd.example/files/dist.zip)" in rendered
    assert "attachment://" not in rendered
