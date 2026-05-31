from __future__ import annotations

import time
from datetime import datetime, timezone

from ctfbot.models.event import CTFtimeEvent


def now_ts() -> int:
    return int(time.time())


def parse_ctftime_timestamp(value: str | int | float | None) -> int | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)

    text = value.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return int(parsed.timestamp())


def event_status(event: CTFtimeEvent, now_ts: int | None = None) -> str:
    current = int(time.time()) if now_ts is None else now_ts
    if event.start_ts is not None and current < event.start_ts:
        return "upcoming"
    if event.finish_ts is not None and current >= event.finish_ts:
        return "ended"
    return "live"
