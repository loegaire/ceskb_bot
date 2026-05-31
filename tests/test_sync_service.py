import asyncio
from pathlib import Path

from ctfbot.config import Settings
from ctfbot.db.database import Database
from ctfbot.db.repositories import Repository
from ctfbot.models.challenge import CTFdChallengeDetail, CTFdChallengeSummary
from ctfbot.models.event import CTFtimeEvent
from ctfbot.models.notification import CTFdNotification
from ctfbot.models.scoreboard import ScoreboardEntry
from ctfbot.services.sync_service import SyncService


class Ids:
    def __init__(self):
        self.next_id = 1000

    def take(self):
        self.next_id += 1
        return self.next_id


class FakeMessage:
    def __init__(self, message_id, content=None, embed=None):
        self.id = message_id
        self.content = content
        self.embed = embed
        self.edit_count = 0

    async def edit(self, content=None, embed=None):
        self.content = content
        self.embed = embed
        self.edit_count += 1


class FakeTextChannel:
    def __init__(self, ids, name, category):
        self._ids = ids
        self.id = ids.take()
        self.name = name
        self.category = category
        self.messages = {}
        self.deleted = False
        self.permission_sets = []
        self.name_edits = []

    async def send(self, content=None, embed=None):
        message = FakeMessage(self._ids.take(), content=content, embed=embed)
        self.messages[message.id] = message
        return message

    async def fetch_message(self, message_id):
        return self.messages[message_id]

    async def edit(self, name=None, category=None, reason=None):
        if name is not None:
            self.name_edits.append(name)
            self.name = name
        if category is not None:
            self.category = category

    async def set_permissions(self, target, **kwargs):
        self.permission_sets.append((target, kwargs))

    async def delete(self, reason=None):
        self.deleted = True


class FakeCategory:
    def __init__(self, ids, name):
        self._ids = ids
        self.id = ids.take()
        self.name = name
        self.text_channels = []

    async def delete(self, reason=None):
        self.deleted = True


class FakeGuild:
    def __init__(self):
        self.id = 123
        self.default_role = object()
        self.me = object()
        self._ids = Ids()
        self.categories = []
        self.channels = {}

    def get_channel(self, channel_id):
        return self.channels.get(channel_id)

    async def create_category(self, name):
        category = FakeCategory(self._ids, name)
        self.categories.append(category)
        self.channels[category.id] = category
        return category

    async def create_text_channel(self, name, category):
        channel = FakeTextChannel(self._ids, name, category)
        category.text_channels.append(channel)
        self.channels[channel.id] = channel
        return channel


class FakeCTFdClient:
    def __init__(self):
        self.solved = False

    async def get_scoreboard_top(self, count=50):
        return [ScoreboardEntry(rank=1, name="ourTeam", score=500)]

    async def get_scoreboard_all(self):
        return [ScoreboardEntry(rank=1, name="ourTeam", score=500)]

    async def get_notifications(self, since_id):
        if since_id >= 7:
            return []
        return [
            CTFdNotification(
                notification_id="7",
                title="Welcome",
                content="The CTF is live.",
                created_ts=100,
                raw={"id": 7},
            )
        ]

    async def get_challenges(self):
        return [
            CTFdChallengeSummary(
                challenge_id="42",
                name="baby bof",
                category="pwn",
                points=500,
                solves=1 if self.solved else 0,
                solved_by_me=self.solved,
            )
        ]

    async def get_challenge_detail(self, challenge_id):
        return CTFdChallengeDetail(
            challenge_id=challenge_id,
            name="baby bof",
            category="pwn",
            points=500,
            solves=1 if self.solved else 0,
            description="Overflow it.",
            connection_info="nc host 31337",
            files=[],
            solved_by_me=self.solved,
            raw={"id": challenge_id},
        )

    async def get_challenge_files(self, challenge_id):
        return []

    async def get_challenge_solves(self, challenge_id):
        return []


class NotificationFailingCTFdClient(FakeCTFdClient):
    async def get_notifications(self, since_id):
        raise RuntimeError("notifications closed")


class ChallengeSolvesCTFdClient(FakeCTFdClient):
    async def get_scoreboard_top(self, count=50):
        return [ScoreboardEntry(rank=1, name="otherTeam", score=500, account_id="8")]

    async def get_scoreboard_all(self):
        return [ScoreboardEntry(rank=133, name="ourTeam", score=100, account_id="9")]

    async def get_challenges(self):
        return [
            CTFdChallengeSummary(
                challenge_id="42",
                name="baby bof",
                category="pwn",
                points=500,
                solves=1 if self.solved else 0,
                solved_by_me=False,
            )
        ]

    async def get_challenge_detail(self, challenge_id):
        return CTFdChallengeDetail(
            challenge_id=challenge_id,
            name="baby bof",
            category="pwn",
            points=500,
            solves=1 if self.solved else 0,
            description="Overflow it.",
            connection_info="nc host 31337",
            files=[],
            solved_by_me=False,
            raw={"id": challenge_id},
        )

    async def get_challenge_solves(self, challenge_id):
        if challenge_id == "42" and self.solved:
            return [
                {
                    "account_id": 9,
                    "name": "ourTeam",
                    "date": "2026-05-31T11:41:16.899986Z",
                }
            ]
        return []


def test_sync_event_once_creates_layout_and_reuses_persistent_messages(tmp_path, monkeypatch):
    async def run():
        database = Database(str(Path(tmp_path) / "ctfbot.sqlite3"))
        await database.connect()
        repo = Repository(database)
        event = CTFtimeEvent(
            event_id=77,
            title="Demo CTF",
            url="https://demo.ctfd.io",
            description="Demo description",
            start_ts=0,
            finish_ts=4_000_000_000,
            format="jeopardy",
            weight=None,
        )
        await repo.upsert_tracked_event("123", event, "https://demo.ctfd.io", "ourTeam")

        fake_client = FakeCTFdClient()
        monkeypatch.setattr("ctfbot.services.sync_service.CTFdClient", lambda base_url, token: fake_client)

        guild = FakeGuild()
        settings = Settings(discord_token="test", poll_interval_seconds=10)
        service = SyncService(bot=object(), settings=settings, repo=repo)

        result = await service.sync_event_once(guild, 77)
        assert result.status == "live"
        assert result.notifications_posted == 1
        assert result.challenge_channels_created_or_updated == 1

        category = guild.categories[0]
        assert [channel.name for channel in category.text_channels] == [
            "ℹ-𝗜𝗡𝗙𝗢",
            "🏆-𝗦𝗖𝗢𝗥𝗘𝗕𝗢𝗔𝗥𝗗-〔№1〕",
            "📢-𝗡𝗢𝗧𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡𝗦",
            "〔pwn〕-baby-bof",
        ]
        info_channel = category.text_channels[0]
        scoreboard_channel = category.text_channels[1]
        notifications_channel = category.text_channels[2]
        challenge_channel = category.text_channels[3]
        assert len(info_channel.messages) == 2
        assert len(scoreboard_channel.messages) == 2
        assert len(notifications_channel.messages) == 1
        assert len(challenge_channel.messages) == 1
        assert info_channel.permission_sets
        assert scoreboard_channel.permission_sets
        assert notifications_channel.permission_sets
        assert any(
            target is guild.default_role and kwargs["send_messages"] is False
            for target, kwargs in info_channel.permission_sets
        )
        scoreboard_name_edit_count = len(scoreboard_channel.name_edits)

        await service.sync_event_once(guild, 77)
        assert len(guild.categories) == 1
        assert [channel.name for channel in category.text_channels] == [
            "ℹ-𝗜𝗡𝗙𝗢",
            "🏆-𝗦𝗖𝗢𝗥𝗘𝗕𝗢𝗔𝗥𝗗-〔№1〕",
            "📢-𝗡𝗢𝗧𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡𝗦",
            "〔pwn〕-baby-bof",
        ]
        assert len(info_channel.messages) == 2
        assert len(scoreboard_channel.messages) == 2
        assert len(notifications_channel.messages) == 1
        assert len(challenge_channel.messages) == 1
        assert len(scoreboard_channel.name_edits) == scoreboard_name_edit_count

        await database.close()

    asyncio.run(run())


def test_sync_event_detects_team_solve_from_challenge_solves_when_top_scoreboard_omits_team(
    tmp_path,
    monkeypatch,
):
    async def run():
        database = Database(str(Path(tmp_path) / "ctfbot.sqlite3"))
        await database.connect()
        repo = Repository(database)
        event = CTFtimeEvent(
            event_id=77,
            title="Demo CTF",
            url="https://demo.ctfd.io",
            description="Demo description",
            start_ts=0,
            finish_ts=4_000_000_000,
            format="jeopardy",
            weight=None,
        )
        await repo.upsert_tracked_event("123", event, "https://demo.ctfd.io", "ourTeam")

        fake_client = ChallengeSolvesCTFdClient()
        monkeypatch.setattr("ctfbot.services.sync_service.CTFdClient", lambda base_url, token: fake_client)

        guild = FakeGuild()
        service = SyncService(
            bot=object(),
            settings=Settings(discord_token="test", poll_interval_seconds=10),
            repo=repo,
        )

        await service.sync_event_once(guild, 77)
        fake_client.solved = True
        await service.sync_event_once(guild, 77)

        category = guild.categories[0]
        challenge_channel = category.text_channels[3]
        assert challenge_channel.name == "〔solved〕-〔pwn〕-baby-bof"
        solve_messages = [
            message.content
            for message in challenge_channel.messages.values()
            if "Solved" in (message.content or "")
        ]
        assert solve_messages == ["🎉 **Solved:** [pwn] baby bof"]

        await database.close()

    asyncio.run(run())


def test_sync_event_renames_solved_challenge_channel_and_mentions_solver(tmp_path, monkeypatch):
    async def run():
        database = Database(str(Path(tmp_path) / "ctfbot.sqlite3"))
        await database.connect()
        repo = Repository(database)
        event = CTFtimeEvent(
            event_id=77,
            title="Demo CTF",
            url="https://demo.ctfd.io",
            description="Demo description",
            start_ts=0,
            finish_ts=4_000_000_000,
            format="jeopardy",
            weight=None,
        )
        await repo.upsert_tracked_event("123", event, "https://demo.ctfd.io", "ourTeam")

        fake_client = FakeCTFdClient()
        monkeypatch.setattr("ctfbot.services.sync_service.CTFdClient", lambda base_url, token: fake_client)

        guild = FakeGuild()
        service = SyncService(
            bot=object(),
            settings=Settings(discord_token="test", poll_interval_seconds=10),
            repo=repo,
        )

        await service.sync_event_once(guild, 77)
        fake_client.solved = True
        fake_client.get_scoreboard_top = lambda count=50: _async_scoreboard_with_solver()
        fake_client.get_scoreboard_all = lambda: _async_scoreboard_with_members()
        await service.sync_event_once(guild, 77)

        category = guild.categories[0]
        challenge_channel = category.text_channels[3]
        assert challenge_channel.name == "〔solved〕-〔pwn〕-baby-bof"
        solve_messages = [
            message.content
            for message in challenge_channel.messages.values()
            if "Solved" in (message.content or "")
        ]
        assert solve_messages == ["🎉 **Solved by alice:** [pwn] baby bof"]

        await database.close()

    asyncio.run(run())


async def _async_scoreboard_with_solver():
    from ctfbot.models.scoreboard import ScoreboardMember, ScoreboardSolve

    return [
        ScoreboardEntry(
            rank=1,
            name="ourTeam",
            score=500,
            account_id="9",
            solves=[ScoreboardSolve(challenge_id="42", user_id="5")],
        )
    ]


async def _async_scoreboard_with_members():
    from ctfbot.models.scoreboard import ScoreboardMember

    return [
        ScoreboardEntry(
            rank=1,
            name="ourTeam",
            score=500,
            account_id="9",
            members=[ScoreboardMember(member_id="5", name="alice")],
        )
    ]


def test_sync_event_keeps_scoreboard_when_notifications_fail(tmp_path, monkeypatch):
    async def run():
        database = Database(str(Path(tmp_path) / "ctfbot.sqlite3"))
        await database.connect()
        repo = Repository(database)
        event = CTFtimeEvent(
            event_id=77,
            title="Demo CTF",
            url="https://demo.ctfd.io",
            description="Demo description",
            start_ts=0,
            finish_ts=4_000_000_000,
            format="jeopardy",
            weight=None,
        )
        await repo.upsert_tracked_event("123", event, "https://demo.ctfd.io", "ourTeam")

        fake_client = NotificationFailingCTFdClient()
        monkeypatch.setattr("ctfbot.services.sync_service.CTFdClient", lambda base_url, token: fake_client)

        guild = FakeGuild()
        service = SyncService(
            bot=object(),
            settings=Settings(discord_token="test", poll_interval_seconds=10),
            repo=repo,
        )

        result = await service.sync_event_once(guild, 77)

        category = guild.categories[0]
        scoreboard_channel = category.text_channels[1]
        scoreboard_text = "\n".join(message.content or "" for message in scoreboard_channel.messages.values())
        assert "ourTeam" in scoreboard_text
        assert "notifications: notifications closed" in result.last_error

        await database.close()

    asyncio.run(run())


def test_sync_event_once_posts_solve_announcement_once(tmp_path, monkeypatch):
    async def run():
        database = Database(str(Path(tmp_path) / "ctfbot.sqlite3"))
        await database.connect()
        repo = Repository(database)
        event = CTFtimeEvent(
            event_id=77,
            title="Demo CTF",
            url="https://demo.ctfd.io",
            description="Demo description",
            start_ts=0,
            finish_ts=4_000_000_000,
            format="jeopardy",
            weight=None,
        )
        await repo.upsert_tracked_event("123", event, "https://demo.ctfd.io", "ourTeam")

        fake_client = FakeCTFdClient()
        monkeypatch.setattr("ctfbot.services.sync_service.CTFdClient", lambda base_url, token: fake_client)

        guild = FakeGuild()
        service = SyncService(
            bot=object(),
            settings=Settings(discord_token="test", poll_interval_seconds=10),
            repo=repo,
        )

        await service.sync_event_once(guild, 77)
        fake_client.solved = True
        await service.sync_event_once(guild, 77)
        await service.sync_event_once(guild, 77)

        category = guild.categories[0]
        info_channel = category.text_channels[0]
        challenge_channel = category.text_channels[3]
        info_solves = [message for message in info_channel.messages.values() if "Solved" in (message.content or "")]
        challenge_solves = [
            message for message in challenge_channel.messages.values() if "Solved" in (message.content or "")
        ]
        assert len(info_solves) == 1
        assert len(challenge_solves) == 1

        await database.close()

    asyncio.run(run())
