from __future__ import annotations

import re


_NON_SAFE_RE = re.compile(r"[^a-z0-9_-]+")
_MULTI_DASH_RE = re.compile(r"-+")

CATEGORY_LABELS = {
    "pwn": "pwn",
    "binary": "pwn",
    "rev": "rev",
    "reverse": "rev",
    "reversing": "rev",
    "web": "web",
    "crypto": "crypto",
    "cryptography": "crypto",
    "forensics": "for",
    "forensic": "for",
    "misc": "misc",
    "osint": "osint",
    "mobile": "mobile",
    "hardware": "hw",
    "iot": "iot",
    "cloud": "cloud",
    "blockchain": "chain",
}


def sanitize_discord_name(value: str, fallback: str = "channel", max_len: int = 100) -> str:
    text = value.lower().replace("&", " and ")
    text = _NON_SAFE_RE.sub("-", text)
    text = _MULTI_DASH_RE.sub("-", text).strip("-_")
    if not text:
        text = fallback
    return text[:max_len].strip("-_") or fallback


def sanitize_category_name(value: str, max_len: int = 100) -> str:
    text = re.sub(r"\s+", " ", value).strip()
    return (text or "CTF Event")[:max_len]


def bracket_label(value: str) -> str:
    return f"〔{sanitize_discord_name(value, fallback='item', max_len=40)}〕"


def category_label(category: str) -> str:
    category_part = sanitize_discord_name(category, fallback="misc", max_len=40)
    return CATEGORY_LABELS.get(category_part, category_part)


def make_challenge_channel_name(
    category: str,
    challenge_name: str,
    max_len: int = 100,
    solved: bool = False,
) -> str:
    category_part = sanitize_discord_name(category, fallback="misc", max_len=40)
    challenge_part = sanitize_discord_name(challenge_name, fallback="challenge", max_len=90)
    label = category_label(category)

    prefix = f"{category_part}-"
    label_prefix = f"{label}-"
    if challenge_part in {category_part, label}:
        base = challenge_part
    elif challenge_part.startswith(prefix):
        base = challenge_part[len(prefix) :]
    elif challenge_part.startswith(label_prefix):
        base = challenge_part[len(label_prefix) :]
    else:
        base = challenge_part
    base = f"{bracket_label(label)}-{base}"
    if solved:
        base = f"{bracket_label('solved')}-{base}"
    return base[:max_len].strip("-_") or "challenge"


def unique_channel_name(base: str, existing_names: set[str], max_len: int = 100) -> str:
    candidate = base[:max_len]
    if candidate not in existing_names:
        return candidate

    suffix = 2
    while True:
        suffix_text = f"-{suffix}"
        candidate = f"{base[: max_len - len(suffix_text)]}{suffix_text}"
        if candidate not in existing_names:
            return candidate
        suffix += 1
