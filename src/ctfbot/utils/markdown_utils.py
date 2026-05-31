from __future__ import annotations

from ctfbot.utils.text_utils import truncate


def trim_discord_message(content: str, limit: int = 2000) -> str:
    return truncate(content.strip(), limit)


def code_block(content: str, language: str = "text") -> str:
    escaped = content.replace("```", "`\u200b``")
    return f"```{language}\n{escaped}\n```"
