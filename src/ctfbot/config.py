from __future__ import annotations

import os
from dataclasses import dataclass


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def _optional_env(name: str) -> str | None:
    value = os.getenv(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def _validate_discord_token_shape(token: str) -> None:
    if token.startswith("Bot "):
        raise RuntimeError("DISCORD_TOKEN should be the raw Discord bot token, without a leading 'Bot ' prefix")
    if len(token) == 32 and "." not in token:
        raise RuntimeError(
            "DISCORD_TOKEN does not look like a Discord bot token. "
            "Copy the token from Developer Portal -> Bot -> Reset Token / Copy Token, not the OAuth2 client secret."
        )


@dataclass(frozen=True)
class Settings:
    discord_token: str
    database_path: str = "data/ctfbot.sqlite3"
    poll_interval_seconds: int = 10
    default_ctfd_token: str | None = None
    default_team_name: str | None = None
    log_level: str = "INFO"
    discord_guild_id: int | None = None
    ctftime_refresh_seconds: int = 300

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv()
        token = _optional_env("DISCORD_TOKEN")
        if not token:
            raise RuntimeError("DISCORD_TOKEN is required")
        _validate_discord_token_shape(token)

        poll_interval = int(os.getenv("POLL_INTERVAL_SECONDS", "10"))
        if poll_interval < 5:
            raise RuntimeError("POLL_INTERVAL_SECONDS must be at least 5")

        guild_id_value = _optional_env("DISCORD_GUILD_ID")
        guild_id = int(guild_id_value) if guild_id_value else None

        return cls(
            discord_token=token,
            database_path=os.getenv("DATABASE_PATH", "data/ctfbot.sqlite3"),
            poll_interval_seconds=poll_interval,
            default_ctfd_token=_optional_env("DEFAULT_CTFD_TOKEN"),
            default_team_name=_optional_env("DEFAULT_TEAM_NAME"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            discord_guild_id=guild_id,
            ctftime_refresh_seconds=int(os.getenv("CTFTIME_REFRESH_SECONDS", "300")),
        )
