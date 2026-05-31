from ctfbot.discord_ui.channel_names import (
    bracket_label,
    category_label,
    make_challenge_channel_name,
    sanitize_discord_name,
)
from ctfbot.discord_ui.layout import scoreboard_channel_name


def test_sanitize_discord_name_handles_discord_safe_text():
    assert sanitize_discord_name("[rev] Crack Me") == "rev-crack-me"
    assert sanitize_discord_name("[web] Login 2") == "web-login-2"
    assert sanitize_discord_name("crypto RSA???") == "crypto-rsa"


def test_sanitize_discord_name_falls_back_for_empty_text():
    assert sanitize_discord_name("???") == "channel"


def test_make_challenge_channel_name_prefixes_category():
    assert make_challenge_channel_name("pwn", "baby bof") == "〔pwn〕-baby-bof"
    assert make_challenge_channel_name("misc", "Sanity Check") == "〔misc〕-sanity-check"


def test_make_challenge_channel_name_avoids_duplicate_category_prefix():
    assert make_challenge_channel_name("pwn", "[pwn] baby bof") == "〔pwn〕-baby-bof"


def test_make_challenge_channel_name_adds_solved_prefix():
    assert make_challenge_channel_name("web", "Login 2", solved=True) == "〔solved〕-〔web〕-login-2"


def test_category_label_normalizes_common_aliases():
    assert category_label("rev") == "rev"
    assert category_label("reverse") == "rev"
    assert category_label("Forensics") == "for"


def test_bracket_label_uses_unicode_brackets():
    assert bracket_label("solved") == "〔solved〕"


def test_scoreboard_channel_name_includes_rank_suffix():
    assert scoreboard_channel_name(133) == "🏆-𝗦𝗖𝗢𝗥𝗘𝗕𝗢𝗔𝗥𝗗-〔№133〕"
    assert scoreboard_channel_name(None) == "🏆-𝗦𝗖𝗢𝗥𝗘𝗕𝗢𝗔𝗥𝗗-〔unranked〕"
