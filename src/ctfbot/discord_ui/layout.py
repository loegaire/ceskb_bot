from __future__ import annotations

import logging
from typing import Any

from ctfbot.db.repositories import Repository
from ctfbot.discord_ui.channel_names import (
    bracket_label,
    make_challenge_channel_name,
    sanitize_category_name,
    unique_channel_name,
)
from ctfbot.models.challenge import CTFdChallengeDetail
from ctfbot.models.event import TrackedEvent

LOGGER = logging.getLogger(__name__)

INFO_CHANNEL_NAME = "ℹ-𝗜𝗡𝗙𝗢"
SCOREBOARD_CHANNEL_BASE_NAME = "🏆-𝗦𝗖𝗢𝗥𝗘𝗕𝗢𝗔𝗥𝗗"
NOTIFICATIONS_CHANNEL_NAME = "📢-𝗡𝗢𝗧𝗜𝗙𝗜𝗖𝗔𝗧𝗜𝗢𝗡𝗦"


def scoreboard_channel_name(rank: int | None) -> str:
    suffix = f"〔№{rank}〕" if rank is not None else bracket_label("unranked")
    return f"{SCOREBOARD_CHANNEL_BASE_NAME}-{suffix}"


class LayoutManager:
    def __init__(self, repo: Repository):
        self.repo = repo

    async def ensure_event_category(self, guild: Any, event: TrackedEvent) -> Any:
        if event.discord_category_id:
            channel = guild.get_channel(int(event.discord_category_id))
            if channel is not None:
                return channel

        desired_name = sanitize_category_name(event.title)
        existing = next((channel for channel in guild.categories if channel.name == desired_name), None)
        category = existing or await guild.create_category(desired_name)
        await self.repo.update_event_channel_ids(
            event.guild_id,
            event.ctftime_id,
            discord_category_id=str(category.id),
        )
        return category

    async def ensure_info_channel(self, guild: Any, event: TrackedEvent, category: Any) -> Any:
        return await self._ensure_fixed_channel(guild, event, category, INFO_CHANNEL_NAME, "info_channel_id")

    async def ensure_scoreboard_channel(self, guild: Any, event: TrackedEvent, category: Any) -> Any:
        return await self._ensure_fixed_channel(
            guild,
            event,
            category,
            scoreboard_channel_name(None),
            "scoreboard_channel_id",
            rename_existing=False,
        )

    async def rename_scoreboard_channel_for_rank(self, guild: Any, channel: Any, rank: int | None) -> None:
        name = scoreboard_channel_name(rank)
        if channel.name != name:
            await channel.edit(name=name, reason="ctfbot team rank scoreboard naming sync")
        await self._lock_fixed_channel(guild, channel)

    async def ensure_notifications_channel(self, guild: Any, event: TrackedEvent, category: Any) -> Any:
        return await self._ensure_fixed_channel(
            guild,
            event,
            category,
            NOTIFICATIONS_CHANNEL_NAME,
            "notifications_channel_id",
        )

    async def ensure_challenge_channel(
        self,
        guild: Any,
        event: TrackedEvent,
        category: Any,
        challenge: CTFdChallengeDetail,
    ) -> Any:
        record = await self.repo.get_challenge_record(event.guild_id, event.ctftime_id, challenge.challenge_id)
        base = make_challenge_channel_name(challenge.category, challenge.name, solved=challenge.solved_by_me)
        if record and record.discord_channel_id:
            channel = guild.get_channel(int(record.discord_channel_id))
            if channel is not None:
                existing_names = {item.name for item in category.text_channels if item.id != channel.id}
                desired_name = unique_channel_name(base, existing_names)
                if channel.name != desired_name:
                    await channel.edit(name=desired_name, reason="ctfbot challenge solve/name sync")
                    await self.repo.upsert_challenge_record(
                        guild_id=event.guild_id,
                        ctftime_id=event.ctftime_id,
                        challenge=challenge,
                        channel_name=desired_name,
                        discord_channel_id=str(channel.id),
                    )
                return channel

        if record and record.channel_name:
            existing_names = {channel.name for channel in category.text_channels if channel.name != record.channel_name}
            channel_name = unique_channel_name(base, existing_names)
        else:
            existing_names = {channel.name for channel in category.text_channels}
            channel_name = unique_channel_name(base, existing_names)

        existing = next((channel for channel in category.text_channels if channel.name == channel_name), None)
        channel = existing or await guild.create_text_channel(channel_name, category=category)
        await self.repo.upsert_challenge_record(
            guild_id=event.guild_id,
            ctftime_id=event.ctftime_id,
            challenge=challenge,
            channel_name=channel_name,
            discord_channel_id=str(channel.id),
        )
        return channel

    async def ensure_or_edit_message(
        self,
        channel: Any,
        message_id: str | None,
        content: str | None = None,
        embed: Any | None = None,
    ) -> Any:
        if message_id:
            try:
                message = await channel.fetch_message(int(message_id))
                await message.edit(content=content, embed=embed)
                return message
            except Exception:
                LOGGER.info("Persistent message %s was not editable; sending a replacement", message_id)
        return await channel.send(content=content, embed=embed)

    async def _ensure_fixed_channel(
        self,
        guild: Any,
        event: TrackedEvent,
        category: Any,
        name: str,
        field_name: str,
        rename_existing: bool = True,
    ) -> Any:
        stored_id = getattr(event, field_name)
        if stored_id:
            channel = guild.get_channel(int(stored_id))
            if channel is not None:
                if rename_existing and channel.name != name:
                    await channel.edit(name=name, reason="ctfbot fixed channel naming sync")
                await self._lock_fixed_channel(guild, channel)
                return channel

        legacy_names = {
            "info_channel_id": {"-info", "info"},
            "scoreboard_channel_id": {"-scoreboard", "scoreboard"},
            "notifications_channel_id": {"-notifications", "notifications"},
        }.get(field_name, set())
        existing = next(
            (
                channel
                for channel in category.text_channels
                if channel.name == name
                or channel.name in legacy_names
                or (field_name == "scoreboard_channel_id" and channel.name.startswith(SCOREBOARD_CHANNEL_BASE_NAME))
            ),
            None,
        )
        if existing is not None and rename_existing and existing.name != name:
            await existing.edit(name=name, reason="ctfbot fixed channel naming sync")
        channel = existing or await guild.create_text_channel(name, category=category)
        await self._lock_fixed_channel(guild, channel)
        await self.repo.update_event_channel_ids(
            event.guild_id,
            event.ctftime_id,
            **{field_name: str(channel.id)},
        )
        return channel

    async def _lock_fixed_channel(self, guild: Any, channel: Any) -> None:
        try:
            default_role = getattr(guild, "default_role", None)
            if default_role is not None:
                overwrite = channel.overwrites_for(default_role) if hasattr(channel, "overwrites_for") else None
                if overwrite is None or overwrite.send_messages is not False:
                    await channel.set_permissions(
                        default_role,
                        send_messages=False,
                        reason="ctfbot fixed channel read-only sync",
                    )
            bot_member = getattr(guild, "me", None)
            if bot_member is not None:
                overwrite = channel.overwrites_for(bot_member) if hasattr(channel, "overwrites_for") else None
                needs_bot_update = (
                    overwrite is None
                    or overwrite.view_channel is not True
                    or overwrite.send_messages is not True
                    or overwrite.embed_links is not True
                    or overwrite.read_message_history is not True
                )
                if needs_bot_update:
                    await channel.set_permissions(
                        bot_member,
                        view_channel=True,
                        send_messages=True,
                        embed_links=True,
                        read_message_history=True,
                        reason="ctfbot fixed channel bot access sync",
                    )
        except Exception:
            LOGGER.exception("Could not lock fixed channel %s", getattr(channel, "id", "unknown"))
