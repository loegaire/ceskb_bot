from __future__ import annotations

import re


_WHITESPACE_RE = re.compile(r"\s+")


def collapse_whitespace(value: str) -> str:
    return _WHITESPACE_RE.sub(" ", value).strip()


def truncate(value: str, max_len: int, suffix: str = "...") -> str:
    if len(value) <= max_len:
        return value
    if max_len <= len(suffix):
        return suffix[:max_len]
    return f"{value[: max_len - len(suffix)]}{suffix}"
