from __future__ import annotations

import json
from typing import Any

from ctfbot.db.database import Database
from ctfbot.models.challenge import CTFdChallengeDetail, ChallengeChannelRecord
from ctfbot.models.event import CTFtimeEvent, TrackedEvent
from ctfbot.models.notification import CTFdNotification
from ctfbot.utils.time_utils import now_ts


class Repository:
    def __init__(self, database: Database):
        self.database = database

    async def upsert_tracked_event(
        self,
        guild_id: str,
        event: CTFtimeEvent,
        ctfd_url: str,
        team_name: str | None,
    ) -> None:
        await self.database.execute(
            """
            INSERT INTO tracked_events (
                guild_id, ctftime_id, title, ctfd_url, team_name, start_ts,
                finish_ts, description, format, weight, ctftime_url,
                last_ctftime_fetch_ts, enabled
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(guild_id, ctftime_id) DO UPDATE SET
                title = excluded.title,
                ctfd_url = excluded.ctfd_url,
                team_name = COALESCE(excluded.team_name, tracked_events.team_name),
                start_ts = excluded.start_ts,
                finish_ts = excluded.finish_ts,
                description = excluded.description,
                format = excluded.format,
                weight = excluded.weight,
                ctftime_url = excluded.ctftime_url,
                last_ctftime_fetch_ts = excluded.last_ctftime_fetch_ts,
                enabled = 1
            """,
            (
                guild_id,
                event.event_id,
                event.title,
                ctfd_url,
                team_name,
                event.start_ts,
                event.finish_ts,
                event.description,
                event.format,
                event.weight,
                event.ctftime_url,
                now_ts(),
            ),
        )

    async def update_event_config(
        self,
        guild_id: str,
        ctftime_id: int,
        team_name: str | None = None,
        ctfd_token: str | None = None,
        ctfd_url: str | None = None,
    ) -> None:
        updates: dict[str, str] = {}
        if team_name is not None:
            updates["team_name"] = team_name
        if ctfd_token is not None:
            updates["ctfd_token"] = ctfd_token
        if ctfd_url is not None:
            updates["ctfd_url"] = ctfd_url
        if not updates:
            return
        assignments = ", ".join(f"{key} = ?" for key in updates)
        params = tuple(updates.values()) + (guild_id, ctftime_id)
        await self.database.execute(
            f"UPDATE tracked_events SET {assignments} WHERE guild_id = ? AND ctftime_id = ?",
            params,
        )

    async def get_tracked_event(self, guild_id: str, ctftime_id: int) -> TrackedEvent | None:
        row = await self.database.fetchone(
            "SELECT * FROM tracked_events WHERE guild_id = ? AND ctftime_id = ?",
            (guild_id, ctftime_id),
        )
        return TrackedEvent.from_row(row) if row else None

    async def list_enabled_events(self) -> list[TrackedEvent]:
        rows = await self.database.fetchall("SELECT * FROM tracked_events WHERE enabled = 1")
        return [TrackedEvent.from_row(row) for row in rows]

    async def list_guild_events(self, guild_id: str) -> list[TrackedEvent]:
        rows = await self.database.fetchall(
            "SELECT * FROM tracked_events WHERE guild_id = ? ORDER BY start_ts DESC NULLS LAST",
            (guild_id,),
        )
        return [TrackedEvent.from_row(row) for row in rows]

    async def update_event_metadata(self, guild_id: str, event: CTFtimeEvent) -> None:
        await self.database.execute(
            """
            UPDATE tracked_events
            SET title = ?, start_ts = ?, finish_ts = ?, description = ?,
                format = ?, weight = ?, ctftime_url = ?, last_ctftime_fetch_ts = ?
            WHERE guild_id = ? AND ctftime_id = ?
            """,
            (
                event.title,
                event.start_ts,
                event.finish_ts,
                event.description,
                event.format,
                event.weight,
                event.ctftime_url,
                now_ts(),
                guild_id,
                event.event_id,
            ),
        )

    async def update_event_channel_ids(self, guild_id: str, ctftime_id: int, **ids: str | None) -> None:
        if not ids:
            return
        assignments = ", ".join(f"{key} = ?" for key in ids)
        params = tuple(ids.values()) + (guild_id, ctftime_id)
        await self.database.execute(
            f"UPDATE tracked_events SET {assignments} WHERE guild_id = ? AND ctftime_id = ?",
            params,
        )

    async def update_event_message_ids(self, guild_id: str, ctftime_id: int, **ids: str | None) -> None:
        await self.update_event_channel_ids(guild_id, ctftime_id, **ids)

    async def update_last_notification_id(self, guild_id: str, ctftime_id: int, notification_id: int) -> None:
        await self.database.execute(
            """
            UPDATE tracked_events
            SET last_notification_id = ?, last_ctfd_fetch_ts = ?
            WHERE guild_id = ? AND ctftime_id = ?
            """,
            (notification_id, now_ts(), guild_id, ctftime_id),
        )

    async def set_last_error(self, guild_id: str, ctftime_id: int, error: str | None) -> None:
        await self.database.execute(
            "UPDATE tracked_events SET last_error = ?, last_sync_ts = ? WHERE guild_id = ? AND ctftime_id = ?",
            (error, now_ts(), guild_id, ctftime_id),
        )

    async def mark_synced(self, guild_id: str, ctftime_id: int) -> None:
        await self.database.execute(
            "UPDATE tracked_events SET last_sync_ts = ?, last_error = NULL WHERE guild_id = ? AND ctftime_id = ?",
            (now_ts(), guild_id, ctftime_id),
        )

    async def mark_scoreboard_fetched(self, guild_id: str, ctftime_id: int) -> None:
        await self.database.execute(
            "UPDATE tracked_events SET last_scoreboard_fetch_ts = ? WHERE guild_id = ? AND ctftime_id = ?",
            (now_ts(), guild_id, ctftime_id),
        )

    async def disable_event(self, guild_id: str, ctftime_id: int) -> None:
        await self.database.execute(
            "UPDATE tracked_events SET enabled = 0 WHERE guild_id = ? AND ctftime_id = ?",
            (guild_id, ctftime_id),
        )

    async def get_challenge_record(
        self,
        guild_id: str,
        ctftime_id: int,
        challenge_id: str,
    ) -> ChallengeChannelRecord | None:
        row = await self.database.fetchone(
            """
            SELECT * FROM challenge_channels
            WHERE guild_id = ? AND ctftime_id = ? AND challenge_id = ?
            """,
            (guild_id, ctftime_id, challenge_id),
        )
        return ChallengeChannelRecord.from_row(row) if row else None

    async def list_challenge_records(self, guild_id: str, ctftime_id: int) -> list[ChallengeChannelRecord]:
        rows = await self.database.fetchall(
            """
            SELECT * FROM challenge_channels
            WHERE guild_id = ? AND ctftime_id = ?
            ORDER BY category_name, challenge_name
            """,
            (guild_id, ctftime_id),
        )
        return [ChallengeChannelRecord.from_row(row) for row in rows]

    async def upsert_challenge_record(
        self,
        guild_id: str,
        ctftime_id: int,
        challenge: CTFdChallengeDetail,
        channel_name: str,
        discord_channel_id: str | None = None,
        first_message_id: str | None = None,
        payload_hash: str | None = None,
    ) -> None:
        await self.database.execute(
            """
            INSERT INTO challenge_channels (
                guild_id, ctftime_id, challenge_id, challenge_name, category_name,
                channel_name, discord_channel_id, first_message_id, points, solves,
                solved_by_me, last_payload_hash, last_seen_ts
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(guild_id, ctftime_id, challenge_id) DO UPDATE SET
                challenge_name = excluded.challenge_name,
                category_name = excluded.category_name,
                channel_name = excluded.channel_name,
                discord_channel_id = COALESCE(excluded.discord_channel_id, challenge_channels.discord_channel_id),
                first_message_id = COALESCE(excluded.first_message_id, challenge_channels.first_message_id),
                points = excluded.points,
                solves = excluded.solves,
                solved_by_me = excluded.solved_by_me,
                last_payload_hash = COALESCE(excluded.last_payload_hash, challenge_channels.last_payload_hash),
                last_seen_ts = excluded.last_seen_ts
            """,
            (
                guild_id,
                ctftime_id,
                challenge.challenge_id,
                challenge.name,
                challenge.category,
                channel_name,
                discord_channel_id,
                first_message_id,
                challenge.points,
                challenge.solves,
                int(challenge.solved_by_me),
                payload_hash,
                now_ts(),
            ),
        )

    async def record_notification(
        self,
        guild_id: str,
        ctftime_id: int,
        notification: CTFdNotification,
        posted_message_id: str | None,
    ) -> None:
        await self.database.execute(
            """
            INSERT OR IGNORE INTO seen_notifications (
                guild_id, ctftime_id, notification_id, posted_message_id, created_ts
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                guild_id,
                ctftime_id,
                notification.notification_id,
                posted_message_id,
                notification.created_ts,
            ),
        )

    async def save_scoreboard_snapshot(
        self,
        guild_id: str,
        ctftime_id: int,
        payload: Any,
    ) -> None:
        await self.database.execute(
            """
            INSERT INTO scoreboard_snapshots (guild_id, ctftime_id, captured_ts, payload_json)
            VALUES (?, ?, ?, ?)
            """,
            (guild_id, ctftime_id, now_ts(), json.dumps(payload, default=str)),
        )
