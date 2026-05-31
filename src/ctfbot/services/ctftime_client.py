from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from ctfbot.models.event import CTFtimeEvent
from ctfbot.utils.time_utils import parse_ctftime_timestamp


class CTFtimeClient:
    def __init__(self, base_url: str = "https://ctftime.org") -> None:
        self.base_url = base_url.rstrip("/")

    async def get_event(self, event_id: int) -> CTFtimeEvent:
        import aiohttp

        url = f"{self.base_url}/api/v1/events/{event_id}/"
        headers = {"User-Agent": "ctf-discord-bot/0.1"}
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url, timeout=20) as response:
                response.raise_for_status()
                payload = await response.json()
        return normalize_ctftime_event(payload, event_id)

    async def get_events(self, start_ts: int, finish_ts: int, limit: int = 100) -> list[CTFtimeEvent]:
        import aiohttp

        query = urlencode({"limit": limit, "start": start_ts, "finish": finish_ts})
        url = f"{self.base_url}/api/v1/events/?{query}"
        headers = {"User-Agent": "ctf-discord-bot/0.1"}
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(url, timeout=20) as response:
                response.raise_for_status()
                payload = await response.json()
        return normalize_ctftime_events(payload)


def normalize_ctftime_event(payload: dict[str, Any], event_id: int | None = None) -> CTFtimeEvent:
    resolved_id = int(payload.get("id") or event_id or payload.get("ctf_id"))
    return CTFtimeEvent(
        event_id=resolved_id,
        title=str(payload.get("title") or f"CTF {resolved_id}").strip(),
        url=payload.get("url"),
        description=payload.get("description"),
        start_ts=parse_ctftime_timestamp(payload.get("start")),
        finish_ts=parse_ctftime_timestamp(payload.get("finish")),
        format=payload.get("format"),
        weight=float(payload["weight"]) if payload.get("weight") is not None else None,
        ctftime_url=payload.get("ctftime_url") or f"https://ctftime.org/event/{resolved_id}",
    )


def normalize_ctftime_events(payload: Any) -> list[CTFtimeEvent]:
    if isinstance(payload, dict):
        data = payload.get("data") or payload.get("events") or []
    else:
        data = payload
    return [normalize_ctftime_event(item) for item in data]
