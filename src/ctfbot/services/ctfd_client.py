from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any
from urllib.parse import urljoin, urlparse

from ctfbot.models.challenge import CTFdChallengeDetail, CTFdChallengeSummary, CTFdFile
from ctfbot.models.notification import CTFdNotification
from ctfbot.models.scoreboard import ScoreboardEntry, ScoreboardMember, ScoreboardSolve
from ctfbot.utils.time_utils import parse_ctftime_timestamp


class CTFdAPIError(RuntimeError):
    pass


class CTFdClient:
    def __init__(self, base_url: str, token: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.token = token

    async def get_challenges(self) -> list[CTFdChallengeSummary]:
        payload = await self._get("/api/v1/challenges")
        data = _unwrap_data(payload)
        if isinstance(data, dict):
            data = data.get("challenges") or data.get("data") or []
        return [normalize_challenge_summary(item) for item in data]

    async def get_challenge_detail(self, challenge_id: str) -> CTFdChallengeDetail:
        payload = await self._get(f"/api/v1/challenges/{challenge_id}")
        return normalize_challenge_detail(_unwrap_data(payload), base_url=self.base_url)

    async def get_challenge_files(self, challenge_id: str) -> list[CTFdFile]:
        payload = await self._get(f"/api/v1/challenges/{challenge_id}/files")
        data = _unwrap_data(payload)
        if isinstance(data, dict):
            data = data.get("files") or data.get("data") or []
        return [_normalize_file(item, self.base_url) for item in data]

    async def get_scoreboard_top(self, count: int = 50) -> list[ScoreboardEntry]:
        payload = await self._get(f"/api/v1/scoreboard/top/{count}")
        return _normalize_scoreboard_payload(payload)

    async def get_scoreboard_all(self) -> list[ScoreboardEntry]:
        payload = await self._get("/api/v1/scoreboard")
        return _normalize_scoreboard_payload(payload)

    async def get_notifications(self, since_id: int) -> list[CTFdNotification]:
        payload = await self._get(f"/api/v1/notifications?since_id={since_id}")
        data = _unwrap_data(payload)
        if isinstance(data, dict):
            data = data.get("notifications") or data.get("data") or []
        return [normalize_notification(item) for item in data]

    async def get_challenge_solves(self, challenge_id: str) -> list[dict[str, Any]]:
        payload = await self._get(f"/api/v1/challenges/{challenge_id}/solves")
        data = _unwrap_data(payload)
        if isinstance(data, dict):
            data = data.get("solves") or data.get("data") or []
        return [dict(item) for item in data]

    async def _get(self, path: str) -> dict[str, Any]:
        import aiohttp

        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Token {self.token}"

        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(urljoin(f"{self.base_url}/", path.lstrip("/")), timeout=20) as response:
                if response.status >= 400:
                    text = await response.text()
                    raise CTFdAPIError(f"GET {path} failed with HTTP {response.status}: {text[:200]}")
                payload = await response.json(content_type=None)
        if isinstance(payload, dict) and payload.get("success") is False:
            raise CTFdAPIError(f"GET {path} returned success=false: {payload}")
        if not isinstance(payload, dict):
            raise CTFdAPIError(f"GET {path} returned non-object JSON")
        return payload


def _unwrap_data(payload: Any) -> Any:
    if isinstance(payload, dict) and "data" in payload:
        return payload["data"]
    return payload


def normalize_challenge_summary(payload: dict[str, Any]) -> CTFdChallengeSummary:
    return CTFdChallengeSummary(
        challenge_id=str(payload.get("id")),
        name=str(payload.get("name") or "Unnamed challenge"),
        category=str(payload.get("category") or "misc"),
        points=_optional_int(payload.get("value", payload.get("points"))),
        solves=_optional_int(payload.get("solves", payload.get("solve_count"))),
        solved_by_me=bool(payload.get("solved_by_me") or payload.get("solved")),
        raw=dict(payload),
    )


def normalize_challenge_detail(
    payload: dict[str, Any],
    base_url: str | None = None,
) -> CTFdChallengeDetail:
    files = payload.get("files") or []
    return CTFdChallengeDetail(
        challenge_id=str(payload.get("id")),
        name=str(payload.get("name") or "Unnamed challenge"),
        category=str(payload.get("category") or "misc"),
        points=_optional_int(payload.get("value", payload.get("points"))),
        solves=_optional_int(payload.get("solves", payload.get("solve_count"))),
        description=payload.get("description"),
        connection_info=payload.get("connection_info"),
        files=[_normalize_file(item, base_url) for item in files],
        solved_by_me=bool(payload.get("solved_by_me") or payload.get("solved")),
        raw=dict(payload),
    )


def normalize_scoreboard_entry(payload: dict[str, Any], rank: int | None = None) -> ScoreboardEntry:
    resolved_rank = rank if rank is not None else payload.get("pos", payload.get("rank", payload.get("place", 0)))
    name = (
        payload.get("account")
        or payload.get("name")
        or payload.get("team")
        or payload.get("team_name")
        or "unknown"
    )
    score = payload.get("score", payload.get("points", 0))
    return ScoreboardEntry(
        rank=int(resolved_rank),
        name=str(name),
        score=float(score) if isinstance(score, str) and "." in score else int(float(score)),
        account_id=_optional_str(payload.get("account_id", payload.get("id"))),
        account_url=payload.get("account_url"),
        solves=[_normalize_scoreboard_solve(item) for item in payload.get("solves") or []],
        members=[_normalize_scoreboard_member(item) for item in payload.get("members") or []],
    )


def normalize_notification(payload: dict[str, Any]) -> CTFdNotification:
    return CTFdNotification(
        notification_id=str(payload.get("id")),
        title=str(payload.get("title") or "Notification"),
        content=str(payload.get("content") or payload.get("html") or ""),
        created_ts=parse_ctftime_timestamp(payload.get("date") or payload.get("created")),
        raw=dict(payload),
    )


def normalize_scoreboard_payload(payload: dict[str, Any]) -> list[ScoreboardEntry]:
    data = _unwrap_data(payload)
    if isinstance(data, dict):
        nested = data.get("scores") or data.get("standings") or data.get("data")
        if nested is not None:
            data = nested
        else:
            entries = []
            for rank_key, item in sorted(data.items(), key=lambda pair: int(pair[0]) if str(pair[0]).isdigit() else 0):
                if isinstance(item, dict):
                    rank = int(rank_key) if str(rank_key).isdigit() else None
                    entries.append(normalize_scoreboard_entry(item, rank=rank))
            return entries
    return [normalize_scoreboard_entry(item) for item in data]


def _normalize_scoreboard_payload(payload: dict[str, Any]) -> list[ScoreboardEntry]:
    return normalize_scoreboard_payload(payload)


def _normalize_scoreboard_solve(payload: dict[str, Any]) -> ScoreboardSolve:
    return ScoreboardSolve(
        challenge_id=str(payload.get("challenge_id")),
        user_id=_optional_str(payload.get("user_id")),
        value=_optional_int(payload.get("value")),
        solved_ts=parse_ctftime_timestamp(payload.get("date") or payload.get("created")),
    )


def _normalize_scoreboard_member(payload: dict[str, Any]) -> ScoreboardMember:
    return ScoreboardMember(
        member_id=str(payload.get("id")),
        name=str(payload.get("name") or "unknown"),
        score=_optional_number(payload.get("score")),
    )


def _normalize_file(payload: Any, base_url: str | None = None) -> CTFdFile:
    if isinstance(payload, str):
        url = _absolute_url(payload, base_url)
        name = _file_name_from_url(url)
        return CTFdFile(name=name, url=url)
    url_value = payload.get("url") or payload.get("path") or payload.get("location") or payload.get("href")
    url = _absolute_url(str(url_value), base_url)
    name = str(payload.get("name") or _file_name_from_url(url))
    return CTFdFile(name=name, url=url)


def _file_name_from_url(url: str) -> str:
    path = urlparse(url).path
    name = PurePosixPath(path).name
    return name or "file"


def _absolute_url(url: str, base_url: str | None) -> str:
    if not base_url or url.startswith(("http://", "https://")):
        return url
    return urljoin(f"{base_url.rstrip('/')}/", url.lstrip("/"))


def _optional_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _optional_number(value: Any) -> int | float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number.is_integer() else number


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)
