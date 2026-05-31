from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from ctfbot.config import Settings
from ctfbot.db.repositories import Repository
from ctfbot.discord_ui.layout import LayoutManager
from ctfbot.discord_ui.layout import INFO_CHANNEL_NAME, NOTIFICATIONS_CHANNEL_NAME, scoreboard_channel_name
from ctfbot.discord_ui.messages import (
    render_challenge_message,
    render_event_info,
    render_notification,
    render_team_rank,
    render_timer_message,
    render_top50_scoreboard,
)
from ctfbot.discord_ui.channel_names import make_challenge_channel_name
from ctfbot.models.challenge import CTFdChallengeDetail
from ctfbot.models.event import TrackedEvent
from ctfbot.models.scoreboard import ScoreboardEntry
from ctfbot.services.challenge_service import challenge_payload_hash
from ctfbot.services.ctfd_client import CTFdClient
from ctfbot.services.ctftime_client import CTFtimeClient
from ctfbot.services.notification_service import notifications_to_post
from ctfbot.services.solve_detection_service import (
    TeamSolve,
    became_solved,
    build_team_solve_index,
    merge_team_members,
)
from ctfbot.utils.hash_utils import stable_payload_hash
from ctfbot.utils.time_utils import event_status, now_ts, parse_ctftime_timestamp

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class SyncResult:
    title: str
    status: str
    channels: list[str] = field(default_factory=list)
    challenge_channels_created_or_updated: int = 0
    notifications_posted: int = 0
    last_error: str | None = None


class SyncService:
    def __init__(self, bot: Any, settings: Settings, repo: Repository):
        self.bot = bot
        self.settings = settings
        self.repo = repo
        self.ctftime_client = CTFtimeClient()
        self.layout = LayoutManager(repo)
        self._locks: dict[str, asyncio.Lock] = {}

    async def sync_event_once(self, guild: Any, ctftime_id: int) -> SyncResult:
        key = f"{guild.id}:{ctftime_id}"
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            return await self._sync_event_locked(guild, ctftime_id)

    async def _sync_event_locked(self, guild: Any, ctftime_id: int) -> SyncResult:
        event = await self.repo.get_tracked_event(str(guild.id), ctftime_id)
        if event is None:
            raise RuntimeError(f"CTFtime event {ctftime_id} is not tracked for guild {guild.id}")

        channels: list[str] = []
        challenge_updates = 0
        notification_count = 0
        last_error: str | None = None
        current_ts = now_ts()

        try:
            event = await self._refresh_ctftime_if_needed(str(guild.id), event, current_ts)

            category = await self.layout.ensure_event_category(guild, event)
            info_channel = await self.layout.ensure_info_channel(guild, event, category)
            scoreboard_channel = await self.layout.ensure_scoreboard_channel(guild, event, category)
            notifications_channel = await self.layout.ensure_notifications_channel(guild, event, category)
            channels.extend([INFO_CHANNEL_NAME, scoreboard_channel_name(None), NOTIFICATIONS_CHANNEL_NAME])

            await self._sync_info_messages(event, info_channel, current_ts)

            scoreboard_entries: list[ScoreboardEntry] = []
            ctfd_errors: list[str] = []
            if event.ctfd_url:
                client = CTFdClient(event.ctfd_url, event.ctfd_token or self.settings.default_ctfd_token)
                try:
                    scoreboard_entries = await self._sync_scoreboard(event, scoreboard_channel, client, current_ts)
                    await self.repo.mark_scoreboard_fetched(event.guild_id, event.ctftime_id)
                except Exception as exc:
                    ctfd_errors.append(f"scoreboard: {exc}")
                    LOGGER.warning(
                        "CTFd scoreboard sync failed for %s:%s: %s",
                        event.guild_id,
                        event.ctftime_id,
                        exc,
                    )
                    await self._sync_scoreboard_placeholders(event, scoreboard_channel, current_ts)

                try:
                    notification_count = await self._sync_notifications(event, notifications_channel, client)
                except Exception as exc:
                    ctfd_errors.append(f"notifications: {exc}")
                    LOGGER.warning(
                        "CTFd notification sync failed for %s:%s: %s",
                        event.guild_id,
                        event.ctftime_id,
                        exc,
                    )

                try:
                    challenge_updates = await self._sync_challenges(
                        guild,
                        event,
                        category,
                        info_channel,
                        client,
                    )
                except Exception as exc:
                    ctfd_errors.append(f"challenges: {exc}")
                    LOGGER.warning(
                        "CTFd challenge sync failed for %s:%s: %s",
                        event.guild_id,
                        event.ctftime_id,
                        exc,
                    )
            else:
                ctfd_errors.append("No CTFd URL is configured for this event")
                await self._sync_scoreboard_placeholders(event, scoreboard_channel, current_ts)

            if ctfd_errors:
                last_error = "; ".join(ctfd_errors)

            if last_error:
                await self.repo.set_last_error(event.guild_id, event.ctftime_id, last_error)
            else:
                await self.repo.mark_synced(event.guild_id, event.ctftime_id)

            refreshed_event = await self.repo.get_tracked_event(event.guild_id, event.ctftime_id)
            result_event = refreshed_event or event
            return SyncResult(
                title=result_event.title,
                status=event_status(result_event.to_ctftime_event(), current_ts),
                channels=channels,
                challenge_channels_created_or_updated=challenge_updates,
                notifications_posted=notification_count,
                last_error=last_error,
            )
        except Exception as exc:
            LOGGER.exception("Sync failed for %s:%s", event.guild_id, event.ctftime_id)
            await self.repo.set_last_error(event.guild_id, event.ctftime_id, str(exc))
            raise

    async def _refresh_ctftime_if_needed(
        self,
        guild_id: str,
        event: TrackedEvent,
        current_ts: int,
    ) -> TrackedEvent:
        if current_ts - event.last_ctftime_fetch_ts < self.settings.ctftime_refresh_seconds:
            return event

        refreshed = await self.ctftime_client.get_event(event.ctftime_id)
        await self.repo.update_event_metadata(guild_id, refreshed)
        updated = await self.repo.get_tracked_event(guild_id, event.ctftime_id)
        return updated or event

    async def _sync_info_messages(self, event: TrackedEvent, info_channel: Any, current_ts: int) -> None:
        ctftime_event = event.to_ctftime_event()
        info_message = await self.layout.ensure_or_edit_message(
            info_channel,
            event.info_message_id,
            content=render_event_info(ctftime_event, ctfd_url=event.ctfd_url, now_ts=current_ts),
        )
        timer_message = await self.layout.ensure_or_edit_message(
            info_channel,
            event.timer_message_id,
            content=render_timer_message(ctftime_event, current_ts),
        )
        await self.repo.update_event_message_ids(
            event.guild_id,
            event.ctftime_id,
            info_message_id=str(info_message.id),
            timer_message_id=str(timer_message.id),
        )

    async def _sync_scoreboard(
        self,
        event: TrackedEvent,
        scoreboard_channel: Any,
        client: CTFdClient,
        current_ts: int,
    ) -> list[ScoreboardEntry]:
        top_entries = await client.get_scoreboard_top(50)
        rank_entries = top_entries
        if event.team_name:
            try:
                all_entries = await client.get_scoreboard_all()
                if not any(entry.name.casefold() == event.team_name.casefold() for entry in top_entries):
                    rank_entries = all_entries
                else:
                    rank_entries = merge_team_members(top_entries, all_entries)
            except Exception:
                rank_entries = top_entries
        team_rank = self._find_team_rank(rank_entries, event.team_name)
        await self.layout.rename_scoreboard_channel_for_rank(None, scoreboard_channel, team_rank)

        top_message = await self.layout.ensure_or_edit_message(
            scoreboard_channel,
            event.scoreboard_top_message_id,
            content=render_top50_scoreboard(top_entries, event.team_name, current_ts),
        )
        team_message = await self.layout.ensure_or_edit_message(
            scoreboard_channel,
            event.scoreboard_team_message_id,
            content=render_team_rank(rank_entries, event.team_name, current_ts),
        )
        await self.repo.update_event_message_ids(
            event.guild_id,
            event.ctftime_id,
            scoreboard_top_message_id=str(top_message.id),
            scoreboard_team_message_id=str(team_message.id),
        )
        return rank_entries

    def _find_team_rank(self, entries: list[ScoreboardEntry], team_name: str | None) -> int | None:
        if not team_name:
            return None
        target = team_name.casefold()
        match = next((entry for entry in entries if entry.name.casefold() == target), None)
        return match.rank if match else None

    async def _sync_scoreboard_placeholders(
        self,
        event: TrackedEvent,
        scoreboard_channel: Any,
        current_ts: int,
    ) -> None:
        top_message = await self.layout.ensure_or_edit_message(
            scoreboard_channel,
            event.scoreboard_top_message_id,
            content=render_top50_scoreboard([], event.team_name, current_ts),
        )
        team_message = await self.layout.ensure_or_edit_message(
            scoreboard_channel,
            event.scoreboard_team_message_id,
            content=render_team_rank([], event.team_name, current_ts),
        )
        await self.repo.update_event_message_ids(
            event.guild_id,
            event.ctftime_id,
            scoreboard_top_message_id=str(top_message.id),
            scoreboard_team_message_id=str(team_message.id),
        )

    async def _sync_notifications(
        self,
        event: TrackedEvent,
        notifications_channel: Any,
        client: CTFdClient,
    ) -> int:
        notifications = await client.get_notifications(event.last_notification_id)
        to_post = notifications_to_post(notifications, event.last_notification_id)
        max_seen = event.last_notification_id
        posted_count = 0

        for notification in to_post:
            message = await notifications_channel.send(embed=render_notification(notification))
            await self.repo.record_notification(
                event.guild_id,
                event.ctftime_id,
                notification,
                str(message.id),
            )
            max_seen = max(max_seen, int(notification.notification_id))
            posted_count += 1

        for notification in notifications:
            max_seen = max(max_seen, int(notification.notification_id))

        if max_seen != event.last_notification_id:
            await self.repo.update_last_notification_id(event.guild_id, event.ctftime_id, max_seen)
        return posted_count

    async def _sync_challenges(
        self,
        guild: Any,
        event: TrackedEvent,
        category: Any,
        info_channel: Any,
        client: CTFdClient,
    ) -> int:
        summaries = await client.get_challenges()
        status = event_status(event.to_ctftime_event())
        if status == "upcoming" and not summaries:
            return 0

        team_solve_index = await self._load_team_solve_index(client, event.team_name, summaries)
        updates = 0
        for summary in summaries:
            team_solve = team_solve_index.get(summary.challenge_id)
            solved_from_team = team_solve is not None
            solved_from_summary = summary.solved_by_me or solved_from_team
            summary_hash = stable_payload_hash(
                {
                    "id": summary.challenge_id,
                    "name": summary.name,
                    "category": summary.category,
                    "points": summary.points,
                    "solves": summary.solves,
                    "solved_by_me": solved_from_summary,
                }
            )
            record = await self.repo.get_challenge_record(
                event.guild_id,
                event.ctftime_id,
                summary.challenge_id,
            )
            expected_channel_name = make_challenge_channel_name(
                summary.category,
                summary.name,
                solved=solved_from_summary,
            )
            needs_name_refresh = bool(record and record.channel_name != expected_channel_name)
            needs_detail = (
                record is None
                or record.first_message_id is None
                or record.last_payload_hash != summary_hash
                or needs_name_refresh
            )
            if not needs_detail:
                continue

            detail = await client.get_challenge_detail(summary.challenge_id)
            if not detail.files:
                try:
                    files = await client.get_challenge_files(summary.challenge_id)
                    detail = CTFdChallengeDetail(
                        challenge_id=detail.challenge_id,
                        name=detail.name,
                        category=detail.category,
                        points=detail.points,
                        solves=detail.solves,
                        description=detail.description,
                        connection_info=detail.connection_info,
                        files=files,
                        solved_by_me=detail.solved_by_me,
                        raw=detail.raw,
                    )
                except Exception:
                    pass

            solved_now = detail.solved_by_me or summary.solved_by_me or solved_from_team
            detail = CTFdChallengeDetail(
                challenge_id=detail.challenge_id,
                name=detail.name,
                category=detail.category,
                points=detail.points,
                solves=detail.solves,
                description=detail.description,
                connection_info=detail.connection_info,
                files=detail.files,
                solved_by_me=solved_now,
                raw=detail.raw,
            )

            channel = await self.layout.ensure_challenge_channel(guild, event, category, detail)
            refreshed_record = await self.repo.get_challenge_record(
                event.guild_id,
                event.ctftime_id,
                detail.challenge_id,
            )
            first_message_id = refreshed_record.first_message_id if refreshed_record else None
            message = await self.layout.ensure_or_edit_message(
                channel,
                first_message_id,
                content=render_challenge_message(event.to_ctftime_event(), detail),
            )

            previous_solved = record.solved_by_me if record else False
            await self.repo.upsert_challenge_record(
                guild_id=event.guild_id,
                ctftime_id=event.ctftime_id,
                challenge=CTFdChallengeDetail(
                    challenge_id=detail.challenge_id,
                    name=detail.name,
                    category=detail.category,
                    points=detail.points,
                    solves=detail.solves,
                    description=detail.description,
                    connection_info=detail.connection_info,
                    files=detail.files,
                    solved_by_me=solved_now,
                    raw=detail.raw,
                ),
                channel_name=channel.name,
                discord_channel_id=str(channel.id),
                first_message_id=str(message.id),
                payload_hash=summary_hash or challenge_payload_hash(detail),
            )

            if became_solved(previous_solved, solved_now):
                if team_solve and team_solve.solver_name:
                    solved_text = f"🎉 **Solved by {team_solve.solver_name}:** [{detail.category}] {detail.name}"
                else:
                    solved_text = f"🎉 **Solved:** [{detail.category}] {detail.name}"
                await info_channel.send(solved_text)
                await channel.send(solved_text)

            updates += 1
        return updates

    async def _load_team_solve_index(
        self,
        client: CTFdClient,
        team_name: str | None,
        summaries: list[Any],
    ) -> dict[str, TeamSolve]:
        if not team_name:
            return {}
        team_entry: ScoreboardEntry | None = None
        all_entries: list[ScoreboardEntry] = []
        solve_index: dict[str, TeamSolve] = {}
        try:
            top_entries = await client.get_scoreboard_top(200)
            all_entries = await client.get_scoreboard_all()
            merged = merge_team_members(top_entries, all_entries)
            solve_index = build_team_solve_index(merged, team_name)
            team_entry = next((entry for entry in all_entries if entry.name.casefold() == team_name.casefold()), None)
        except Exception as exc:
            LOGGER.warning("Could not load team solve index for %s: %s", team_name, exc)
            try:
                all_entries = await client.get_scoreboard_all()
                team_entry = next((entry for entry in all_entries if entry.name.casefold() == team_name.casefold()), None)
            except Exception as inner_exc:
                LOGGER.warning("Could not load team account id for %s: %s", team_name, inner_exc)

        if team_entry is None or team_entry.account_id is None:
            return solve_index

        for summary in summaries:
            if summary.challenge_id in solve_index:
                continue
            try:
                solves = await client.get_challenge_solves(summary.challenge_id)
            except Exception as exc:
                LOGGER.debug("Could not load solves for challenge %s: %s", summary.challenge_id, exc)
                continue
            for solve in solves:
                if str(solve.get("account_id")) != str(team_entry.account_id):
                    continue
                solver_name = solve.get("user_name") or solve.get("user") or None
                solve_index[summary.challenge_id] = TeamSolve(
                    challenge_id=summary.challenge_id,
                    solver_name=str(solver_name) if solver_name else None,
                    solved_ts=parse_ctftime_timestamp(solve.get("date") or solve.get("created")),
                )
                break

        return solve_index
