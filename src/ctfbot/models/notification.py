from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CTFdNotification:
    notification_id: str
    title: str
    content: str
    created_ts: int | None
    raw: dict
