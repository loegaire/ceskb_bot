from __future__ import annotations

from typing import Any


def simple_embed(title: str, description: str, color: int = 0x2F81F7) -> Any:
    try:
        import discord
    except ImportError as exc:
        raise RuntimeError("discord.py is required to create embeds") from exc
    return discord.Embed(title=title, description=description, color=color)
