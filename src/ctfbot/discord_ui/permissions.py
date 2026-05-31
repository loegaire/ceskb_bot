from __future__ import annotations

from typing import Any


REQUIRED_PERMISSION_NAMES = (
    "manage_channels",
    "view_channel",
    "send_messages",
    "embed_links",
    "read_message_history",
)


def missing_required_permissions(channel_or_guild: Any, member: Any) -> list[str]:
    permissions = channel_or_guild.permissions_for(member)
    return [name for name in REQUIRED_PERMISSION_NAMES if not getattr(permissions, name, False)]
